"""
Ingestion, validation and profiling services for datasets.

Everything here is pure Python/pandas: Django views stay thin and the same
functions are reused by the tests.  Supported formats: ``.csv``, ``.tsv``,
``.txt``, ``.json``, ``.xlsx`` and ``.xls`` (legacy Excel requires ``xlrd``).

Design notes
------------
* Encoding and delimiter are sniffed instead of assumed, because French CSV
  exports are very often ``cp1252`` + semicolon separated.
* Nothing is ever written back to the original sample files: samples are copied
  into ``MEDIA_ROOT`` so a dataset can be deleted without touching
  ``sample_data/``.
* ``profile_dataframe`` is the profiling contract consumed by the EDA module
  (column kinds) and by preprocessing (numeric vs categorical split).
"""

from __future__ import annotations

import csv
import io
import ipaddress
import json
import math
import re
import socket
from datetime import datetime
from pathlib import Path
from typing import Any, BinaryIO, Iterable, Sequence
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

import pandas as pd
from django.conf import settings
from django.core.files import File
from django.db import transaction

from apps.datasets.cache import get_dataframe, invalidate
from apps.datasets.models import Dataset, human_size

MAX_UPLOAD_BYTES = getattr(settings, "DATA_UPLOAD_MAX_MEMORY_SIZE", 50 * 1024 * 1024)

# Structural guards: a tabular file that exceeds them is refused with a clear
# message instead of exhausting the worker's memory while profiling it.
MAX_ROWS = 1_000_000
MAX_COLUMNS = 500
MAX_MEMORY_BYTES = 1500 * 1024 * 1024  # 1.5 Go once loaded in pandas
MAX_PREVIEW_PAGE_SIZE = 100
DEFAULT_PREVIEW_PAGE_SIZE = 25
SAMPLE_DIR = Path(settings.BASE_DIR) / "sample_data"

SUPPORTED_EXTENSIONS = (".csv", ".tsv", ".txt", ".json", ".xlsx", ".xls")
_ENCODINGS = ("utf-8-sig", "utf-8", "cp1252", "latin-1")
_DELIMITERS = ",;\t|"
_MISSING_TOKENS = ["?", "NA", "N/A", "na", "null", "NULL", "None", "-", "--"]

_ID_NAME_PATTERN = re.compile(
    r"^(id|index|uuid|guid|unnamed:?\s*\d+)$|(_id|_uuid|_key|Id|ID)$"
)
_TARGET_NAMES = (
    "target",
    "survived",
    "medhouseval",
    "price",
    "label",
    "class",
    "outcome",
    "default",
    "churn",
)


class DatasetError(Exception):
    """Raised when a file cannot be ingested, with a user-facing message."""


# ---------------------------------------------------------------------------
# Sample datasets
# ---------------------------------------------------------------------------

SAMPLE_DATASETS: tuple[dict[str, Any], ...] = (
    {
        "slug": "iris",
        "filename": "iris.csv",
        "title": "Iris",
        "description": "150 fleurs, 4 mesures morphologiques, 3 espèces à séparer.",
        "task": "classification",
        "accent": "purple",
    },
    {
        "slug": "titanic",
        "filename": "titanic.csv",
        "title": "Titanic",
        "description": "891 passagers, survie à prédire, vraies valeurs manquantes et colonnes texte.",
        "task": "classification",
        "accent": "indigo",
    },
    {
        "slug": "wine",
        "filename": "wine.csv",
        "title": "Wine Quality",
        "description": "178 vins, 13 mesures chimiques, 3 cépages.",
        "task": "classification",
        "accent": "purple",
    },
    {
        "slug": "california_housing",
        "filename": "california_housing.csv",
        "title": "California Housing",
        "description": "20 640 districts, 8 variables explicatives, prix médian à estimer.",
        "task": "regression",
        "accent": "emerald",
    },
    {
        "slug": "mall_customers",
        "filename": "mall_customers.csv",
        "title": "Mall Customers",
        "description": "200 clients, revenu annuel et score de dépense, idéal pour K-Means.",
        "task": "clustering",
        "accent": "amber",
    },
)

_row_cache: dict[str, tuple[int, int, int]] = {}


def available_samples() -> list[dict[str, Any]]:
    """Return the sample catalog enriched with row/column counts when available."""
    catalog: list[dict[str, Any]] = []
    for sample in SAMPLE_DATASETS:
        path = SAMPLE_DIR / sample["filename"]
        if not path.exists():
            continue
        entry = dict(sample)
        rows, cols = _fast_shape(path)
        entry.update(rows=rows, cols=cols, available=True)
        catalog.append(entry)
    return catalog


def _fast_shape(path: Path) -> tuple[int, int]:
    """Cheap shape estimate for CSV samples (shown on the catalog cards)."""
    cached = _row_cache.get(str(path))
    if cached and cached[0] == int(path.stat().st_mtime):
        return cached[1], cached[2]

    rows = cols = 0
    if path.suffix.lower() in (".csv", ".tsv", ".txt"):
        try:
            with path.open("r", encoding="utf-8", errors="replace", newline="") as handle:
                sample = handle.read(64 * 1024)
                handle.seek(0)
                reader = csv.reader(handle, delimiter=_sniff_delimiter(sample))
                header = next(reader, [])
                cols = len(header)
                rows = sum(1 for _ in reader)
        except (OSError, csv.Error, StopIteration):
            rows = cols = 0
    _row_cache[str(path)] = (int(path.stat().st_mtime), rows, cols)
    return rows, cols


# ---------------------------------------------------------------------------
# Low-level readers
# ---------------------------------------------------------------------------


def _sniff_delimiter(sample: str) -> str:
    """Guess the CSV delimiter from a text sample."""
    if not sample.strip():
        return ","

    first_line = sample.splitlines()[0]
    counts = {delimiter: first_line.count(delimiter) for delimiter in _DELIMITERS}
    by_count = max(counts, key=lambda key: counts[key]) if any(counts.values()) else ","

    try:
        sniffed = csv.Sniffer().sniff(sample[: 64 * 1024], delimiters=_DELIMITERS).delimiter
    except csv.Error:
        return by_count
    # Trust the sniffer only if the delimiter actually occurs on the header line.
    return sniffed if counts.get(sniffed, 0) > 0 else by_count


def _detect_encoding(raw: bytes) -> str:
    """Return the first encoding able to decode the sample."""
    for encoding in _ENCODINGS:
        try:
            raw.decode(encoding)
            return encoding
        except UnicodeDecodeError:
            continue
    return "latin-1"


def _read_delimited(path: Path) -> pd.DataFrame:
    raw = path.read_bytes()[: 512 * 1024]
    encoding = _detect_encoding(raw)
    text_sample = raw.decode(encoding, errors="replace")
    # Work on complete lines only: a sample cut in the middle of a quoted field
    # would make the quote-balance check below meaningless.
    if path.stat().st_size > len(raw) and "\n" in text_sample:
        text_sample = text_sample.rsplit("\n", 1)[0]
    separator = "\t" if path.suffix.lower() == ".tsv" else _sniff_delimiter(text_sample)

    # Cheap structural control: an odd number of double quotes almost always
    # means a truncated/corrupted export, which pandas would happily read as
    # one giant column.
    if text_sample.count('"') % 2:
        raise DatasetError(
            "Fichier CSV mal formé : guillemets non fermés. Vérifiez l'export source."
        )

    try:
        frame = pd.read_csv(
            path,
            sep=separator,
            encoding=encoding,
            na_values=_MISSING_TOKENS,
            keep_default_na=True,
            low_memory=False,
        )
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as exc:
        raise DatasetError(f"Fichier tabulaire illisible ({exc}).") from exc

    if frame.empty:
        raise DatasetError("Le fichier ne contient aucune ligne de données.")

    # A single-column result on a file that clearly uses a separator means the
    # delimiter detection failed: tell the user instead of importing nonsense.
    if frame.shape[1] == 1 and path.suffix.lower() != ".tsv":
        header = text_sample.splitlines()[0] if text_sample.strip() else ""
        present = [delimiter for delimiter in _DELIMITERS if delimiter in header]
        if present:
            raise DatasetError(
                "Séparateur de colonnes non détecté (candidats : "
                f"{', '.join(present)}). Réexportez le fichier en CSV standard."
            )
    return frame


def _read_json(path: Path) -> pd.DataFrame:
    raw = path.read_bytes()
    encoding = _detect_encoding(raw)
    payload: Any
    try:
        payload = json.loads(raw.decode(encoding))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise DatasetError(f"JSON invalide : {exc}") from exc

    if isinstance(payload, dict):
        for key in ("data", "records", "rows", "items", "results"):
            if isinstance(payload.get(key), list):
                payload = payload[key]
                break

    if isinstance(payload, list):
        if not payload:
            raise DatasetError("Le JSON ne contient aucun enregistrement.")
        if isinstance(payload[0], dict):
            try:
                frame = pd.json_normalize(payload)
            except (TypeError, ValueError) as exc:
                raise DatasetError(f"Structure JSON non tabulaire : {exc}") from exc
        else:
            frame = pd.DataFrame(payload)
    elif isinstance(payload, dict):
        try:
            frame = pd.DataFrame.from_dict(payload, orient="index").reset_index()
        except (TypeError, ValueError) as exc:
            raise DatasetError(f"Structure JSON non tabulaire : {exc}") from exc
    else:
        raise DatasetError("Le JSON doit être une liste d'objets ou un objet de listes.")

    if frame.empty:
        raise DatasetError("Le JSON ne contient aucune ligne exploitable.")
    return frame


def _read_excel(path: Path) -> pd.DataFrame:
    try:
        frame = pd.read_excel(path)
    except ImportError as exc:
        raise DatasetError(
            "Le format Excel nécessite le paquet 'openpyxl' (installé) ; "
            "les fichiers .xls anciens exigent 'xlrd'."
        ) from exc
    except (ValueError, OSError) as exc:
        raise DatasetError(f"Classeur Excel illisible : {exc}") from exc

    if frame.empty:
        raise DatasetError("Le classeur ne contient aucune ligne de données.")
    return frame


def _normalise_columns(frame: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Strip column names and drop the unnamed index columns pandas creates.

    Returns the cleaned frame and the list of columns that were dropped so the
    caller can mention it in a message.
    """
    frame = frame.copy()
    frame.columns = [str(column).strip() for column in frame.columns]

    anonymised = [
        column
        for column in frame.columns
        if not column
        or column == "nan"
        or column.startswith("Unnamed:")
    ]
    if anonymised:
        frame = frame.drop(columns=anonymised)

    duplicates = sorted({column for column in frame.columns if list(frame.columns).count(column) > 1})
    if duplicates:
        raise DatasetError(
            "Colonnes en double après nettoyage des en-têtes : "
            f"{', '.join(duplicates)}. Renommez-les dans le fichier source."
        )
    return frame, anonymised


def _validate_frame_shape(frame: pd.DataFrame) -> None:
    """Refuse files that are too wide, too long or too heavy to process."""
    rows, columns = frame.shape
    if columns < 1:
        raise DatasetError("Le fichier ne contient aucune colonne exploitable.")
    if columns > MAX_COLUMNS:
        raise DatasetError(
            f"Trop de colonnes ({columns}). Limite : {MAX_COLUMNS}."
        )
    if rows > MAX_ROWS:
        raise DatasetError(
            f"Trop de lignes ({rows:,}). Limite : {MAX_ROWS:,}."
        )
    estimated = int(frame.memory_usage(deep=False).sum())
    if estimated > MAX_MEMORY_BYTES:
        raise DatasetError(
            f"Le jeu de données est trop volumineux en mémoire ({human_size(estimated)}). "
            f"Limite : {human_size(MAX_MEMORY_BYTES)}."
        )


def read_tabular(path: str | Path) -> pd.DataFrame:
    """Dispatch to the right reader based on the file extension."""
    file_path = Path(path)
    if not file_path.exists():
        raise DatasetError("Le fichier est introuvable sur le disque.")
    if file_path.stat().st_size == 0:
        raise DatasetError("Le fichier est vide.")

    suffix = file_path.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise DatasetError(
            f"Format non supporté ({suffix or 'sans extension'}). "
            f"Formats acceptés : {', '.join(SUPPORTED_EXTENSIONS)}."
        )

    if suffix in (".xlsx", ".xls"):
        frame = _read_excel(file_path)
    elif suffix == ".json":
        frame = _read_json(file_path)
    else:
        frame = _read_delimited(file_path)

    frame, _ = _normalise_columns(frame)
    _validate_frame_shape(frame)
    return frame


_NAT64_WELL_KNOWN = ipaddress.ip_network("64:ff9b::/96")


def _embedded_ipv4(address: ipaddress.IPv6Address) -> ipaddress.IPv4Address | None:
    """Return the IPv4 address carried by an IPv6 wrapper, if any.

    Hosts behind a NAT64 gateway resolve public names to ``64:ff9b::/96``
    addresses.  Python's :mod:`ipaddress` reports that block as *reserved*, so
    a naive SSRF check rejects perfectly public hosts (``github.com`` on some
    Windows/ISP DNS setups).  Such addresses are IPv4 in disguise: the check
    must be applied to the embedded IPv4, not to the wrapper.
    """
    if address.ipv4_mapped is not None:
        return address.ipv4_mapped
    if address in _NAT64_WELL_KNOWN:
        return ipaddress.IPv4Address(int(address) & 0xFFFFFFFF)
    return None


def _is_public_ip(raw_ip: str) -> bool:
    """Return ``True`` for a globally routable address (SSRF guard)."""
    try:
        address = ipaddress.ip_address(raw_ip)
    except ValueError:
        return False

    if isinstance(address, ipaddress.IPv6Address):
        embedded = _embedded_ipv4(address)
        if embedded is not None:
            # A local-use NAT64 prefix (64:ff9b:1::/48) is not global: only the
            # embedded IPv4 decides, and the wrapper is otherwise refused.
            return _is_public_ip(str(embedded))

    return not (
        address.is_private
        or address.is_loopback
        or address.is_link_local
        or address.is_multicast
        or address.is_reserved
        or address.is_unspecified
    )


def _normalise_remote_url(url: str) -> str:
    """Rewrite a GitHub *page* URL to its raw file counterpart.

    Pasting the address bar of a GitHub file yields
    ``github.com/<owner>/<repo>/blob/<ref>/<path>``, an HTML page.  The raw
    domain serves the actual bytes, so the user does not have to click "Raw"
    and copy the link themselves.
    """
    parsed = urlparse(url)
    if parsed.hostname not in ("github.com", "www.github.com"):
        return url
    parts = [part for part in parsed.path.split("/") if part]
    if len(parts) < 5 or parts[2] not in ("blob", "raw", "blame"):
        return url
    owner, repo, _mode, ref, *rest = parts
    return f"https://raw.githubusercontent.com/{owner}/{repo}/{ref}/{'/'.join(rest)}"


def _ensure_public_url(url: str) -> str:
    """Validate scheme and host, refusing local/private destinations."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise DatasetError("L'URL doit commencer par http:// ou https://.")
    if parsed.username or parsed.password:
        raise DatasetError("Les URL contenant des identifiants ne sont pas autorisées.")
    hostname = parsed.hostname
    if not hostname:
        raise DatasetError("L'URL ne contient pas de nom d'hôte valide.")

    # Literal IP: check it directly, without any DNS lookup.
    try:
        ipaddress.ip_address(hostname)
    except ValueError:
        pass
    else:
        if not _is_public_ip(hostname):
            raise DatasetError("Les adresses locales ou privées ne sont pas autorisées.")
        return url

    try:
        addresses = {
            info[4][0]
            for info in socket.getaddrinfo(hostname, None, proto=socket.IPPROTO_TCP)
        }
    except (socket.gaierror, OSError) as exc:
        raise DatasetError("Hôte distant introuvable.") from exc
    if not addresses:
        raise DatasetError("Hôte distant introuvable.")
    if any(not _is_public_ip(address) for address in addresses):
        raise DatasetError("Les adresses locales ou privées ne sont pas autorisées.")
    return url


class _SafeRedirectHandler(HTTPRedirectHandler):
    """Revalidate every redirect target so a public URL cannot bounce to localhost."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: N802
        _ensure_public_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def read_from_url(url: str) -> tuple[bytes, str]:
    """Download a remote file. Returns ``(content, filename)``.

    Protections: http/https only, no credentials, no private/loopback target
    (including after redirects), 20 s timeout and a hard size limit.  A GitHub
    ``/blob/`` page URL is rewritten to the raw file first, and an HTML answer
    is refused with an explicit message instead of being parsed as CSV.
    """
    url = _normalise_remote_url(url)
    _ensure_public_url(url)
    parsed = urlparse(url)

    request = Request(url, headers={"User-Agent": "ML-Studio/1.0 (+Django)"})
    opener = build_opener(_SafeRedirectHandler())
    try:
        with opener.open(request, timeout=20) as response:  # noqa: S310 - scheme checked above
            declared = response.headers.get("Content-Length")
            if declared:
                try:
                    declared_bytes = int(declared)
                except (TypeError, ValueError):
                    declared_bytes = 0
                if declared_bytes > MAX_UPLOAD_BYTES:
                    raise DatasetError(
                        f"Fichier distant trop volumineux (max {human_size(MAX_UPLOAD_BYTES)})."
                    )
            is_html = response.headers.get_content_type() == "text/html"
            content = response.read(MAX_UPLOAD_BYTES + 1)
    except DatasetError:
        raise
    except (URLError, TimeoutError, OSError, ValueError) as exc:
        raise DatasetError(f"Téléchargement impossible : {exc}") from exc

    if len(content) > MAX_UPLOAD_BYTES:
        raise DatasetError(f"Fichier distant trop volumineux (max {human_size(MAX_UPLOAD_BYTES)}).")

    if is_html or content.lstrip()[:512].lower().startswith((b"<!doctype", b"<html")):
        raise DatasetError(
            "L'URL renvoie une page web (HTML), pas un fichier de données. "
            "Ouvrez le fichier puis utilisez le bouton « Raw » / « Télécharger le brut » "
            "et copiez cette adresse-là."
        )

    filename = Path(parsed.path).name or "jeu_de_donnees.csv"
    if Path(filename).suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise DatasetError("L'URL ne pointe pas vers un fichier CSV, JSON ou Excel.")
    return content, filename


# ---------------------------------------------------------------------------
# Import orchestration
# ---------------------------------------------------------------------------


def load_dataframe(dataset: Dataset) -> pd.DataFrame:
    """Return the parsed DataFrame for a dataset (cached, returned as a copy)."""
    if not dataset.file:
        raise DatasetError("Ce jeu de données n'a pas de fichier associé.")
    try:
        path = Path(dataset.file.path)
    except (ValueError, NotImplementedError) as exc:
        raise DatasetError("Le stockage du fichier n'est pas accessible.") from exc
    return get_dataframe(path, read_tabular)


def _finalize(dataset: Dataset) -> Dataset:
    """Read the file back, store row/column counts and column metadata."""
    frame = read_tabular(dataset.file.path)
    metadata = describe_columns(frame)
    if dataset.task_hint == "clustering":
        for column in metadata:
            column["suggested_target"] = False

    dataset.n_rows = int(frame.shape[0])
    dataset.n_cols = int(frame.shape[1])
    dataset.columns_meta = metadata
    dataset.size_bytes = dataset.size_bytes or Path(dataset.file.path).stat().st_size
    dataset.save(update_fields=["n_rows", "n_cols", "columns_meta", "size_bytes"])
    invalidate(dataset.file.path)
    return dataset


@transaction.atomic
def create_dataset_from_file(
    *,
    file_obj: BinaryIO,
    filename: str,
    source: str = Dataset.Source.UPLOAD,
    name: str | None = None,
    size_bytes: int | None = None,
    task_hint: str = "",
    user: Any = None,
) -> Dataset:
    """Persist an uploaded or downloaded file and profile it."""
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise DatasetError(
            f"Format non supporté ({suffix or 'sans extension'}). "
            f"Formats acceptés : {', '.join(SUPPORTED_EXTENSIONS)}."
        )

    dataset_user = user if (user and getattr(user, "is_authenticated", False)) else None
    dataset = Dataset(
        user=dataset_user,
        name=name or Path(filename).name,
        original_filename=Path(filename).name,
        source=source,
        task_hint=task_hint,
        size_bytes=size_bytes or 0,
    )
    dataset.save()
    dataset.file.save(Path(filename).name, File(file_obj), save=True)
    try:
        return _finalize(dataset)
    except DatasetError:
        dataset.delete()
        raise


def create_dataset_from_upload(uploaded_file, user: Any = None) -> Dataset:
    """Validate an ``UploadedFile`` and import it."""
    if uploaded_file is None:
        raise DatasetError("Aucun fichier reçu.")
    if uploaded_file.size > MAX_UPLOAD_BYTES:
        raise DatasetError(
            f"Fichier trop volumineux ({human_size(uploaded_file.size)}). "
            f"Limite : {human_size(MAX_UPLOAD_BYTES)}."
        )
    return create_dataset_from_file(
        file_obj=uploaded_file,
        filename=uploaded_file.name,
        source=Dataset.Source.UPLOAD,
        size_bytes=uploaded_file.size,
        user=user,
    )


def create_dataset_from_url(url: str, user: Any = None) -> Dataset:
    content, filename = read_from_url(url)
    return create_dataset_from_file(
        file_obj=io.BytesIO(content),
        filename=filename,
        source=Dataset.Source.URL,
        size_bytes=len(content),
        user=user,
    )


def create_dataset_from_sample(slug: str, user: Any = None) -> Dataset:
    """Copy a bundled sample into ``MEDIA_ROOT``.

    Each account receives its own copy (own row, own file, own artefact
    directory) so models, leaderboards and exports are never shared between
    users through the demonstration datasets.
    """
    sample = next((item for item in SAMPLE_DATASETS if item["slug"] == slug), None)
    if sample is None:
        raise DatasetError(f"Jeu de démonstration inconnu : {slug}.")

    path = SAMPLE_DIR / sample["filename"]
    if not path.exists():
        raise DatasetError(f"Le fichier de démonstration {sample['filename']} est absent.")

    existing = Dataset.objects.filter(
        source=Dataset.Source.SAMPLE,
        original_filename=sample["filename"],
        user=user,
    ).first()
    if existing is not None:
        if existing.task_hint != sample["task"]:
            existing.task_hint = sample["task"]
            existing.save(update_fields=["task_hint"])
            _finalize(existing)
        return existing

    with path.open("rb") as handle:
        return create_dataset_from_file(
            file_obj=handle,
            filename=sample["filename"],
            source=Dataset.Source.SAMPLE,
            name=sample["title"],
            size_bytes=path.stat().st_size,
            task_hint=sample["task"],
            user=user,
        )


# ---------------------------------------------------------------------------
# Profiling
# ---------------------------------------------------------------------------


def _is_datetime_like(series: pd.Series) -> bool:
    if (
        pd.api.types.is_numeric_dtype(series)
        or pd.api.types.is_bool_dtype(series)
        or pd.api.types.is_datetime64_any_dtype(series)
    ):
        return False
    sample = series.dropna().head(50)
    if sample.empty:
        return False
    try:
        parsed = pd.to_datetime(sample, errors="coerce", format="mixed")
    except (ValueError, TypeError):
        return False
    return bool(parsed.notna().mean() > 0.9)


def classify_column(series: pd.Series) -> str:
    """Return the functional kind of a column: numeric, boolean, datetime, categorical, text."""
    if pd.api.types.is_bool_dtype(series):
        return "boolean"
    if pd.api.types.is_numeric_dtype(series):
        return "numeric"
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"

    non_null = series.dropna()
    if non_null.empty:
        return "empty"

    if _is_datetime_like(series):
        return "datetime"

    cardinality = non_null.nunique() / max(len(non_null), 1)
    if cardinality > 0.5 and non_null.astype(str).str.len().mean() > 12:
        return "text"
    return "categorical"


def _suggested_target(frame: pd.DataFrame, kinds: dict[str, str]) -> str | None:
    """Guess the target column so the preprocessing form can pre-select it."""
    lowered = {column.lower(): column for column in frame.columns}

    for candidate in _TARGET_NAMES:
        if candidate in lowered:
            return lowered[candidate]

    if frame.shape[1] == 0:
        return None

    last = frame.columns[-1]
    last_series = frame[last].dropna()
    unique = last_series.nunique()
    if kinds.get(last) == "numeric":
        if 2 <= unique <= 10:
            return last
        return last
    if kinds.get(last) in ("categorical", "boolean") and 2 <= unique <= 50:
        return last
    return None


def describe_columns(frame: pd.DataFrame) -> list[dict[str, Any]]:
    """Per-column metadata stored on the ``Dataset`` row."""
    rows = max(len(frame), 1)
    kinds = {str(name): classify_column(frame[name]) for name in frame.columns}
    suggested = _suggested_target(frame, kinds)

    columns: list[dict[str, Any]] = []
    for name in frame.columns:
        series = frame[name]
        kind = kinds[str(name)]
        non_null = int(series.notna().sum())
        unique = int(series.nunique(dropna=True))
        missing = int(len(series) - non_null)
        lowered = str(name).strip().lower()
        name_looks_like_id = bool(_ID_NAME_PATTERN.search(str(name))) or lowered in {
            "id",
            "index",
            "uuid",
            "guid",
        }
        is_id_like = name_looks_like_id or (
            rows > 20
            and unique >= rows * 0.95
            and kind in ("categorical", "text")
        )
        columns.append(
            {
                "name": str(name),
                "dtype": str(series.dtype),
                "kind": kind,
                "missing": missing,
                "missing_pct": round(missing / rows * 100, 2),
                "unique": unique,
                "unique_pct": round(unique / rows * 100, 2),
                "is_id_like": is_id_like,
                "is_constant": unique <= 1,
                "suggested_target": str(name) == suggested,
                "sample_values": [
                    _format_cell(value) for value in series.dropna().head(3).tolist()
                ],
            }
        )
    return columns


def profile_dataframe(frame: pd.DataFrame) -> dict[str, Any]:
    """Global + per-column profile used by the ingestion page."""
    rows = int(frame.shape[0])
    cols = int(frame.shape[1])
    total_cells = max(rows * cols, 1)
    missing_cells = int(frame.isna().sum().sum())
    duplicates = int(frame.duplicated().sum())
    memory_bytes = int(frame.memory_usage(deep=True).sum())

    columns = describe_columns(frame)
    kind_counts: dict[str, int] = {}
    for column in columns:
        kind_counts[column["kind"]] = kind_counts.get(column["kind"], 0) + 1

    return {
        "rows": rows,
        "cols": cols,
        "rows_display": f"{rows:,}".replace(",", "\u202f"),
        "cols_display": str(cols),
        "memory_bytes": memory_bytes,
        "memory_human": human_size(memory_bytes),
        "duplicates": duplicates,
        "missing_cells": missing_cells,
        "missing_pct": round(missing_cells / total_cells * 100, 2),
        "completeness": round(100 - missing_cells / total_cells * 100, 2),
        "columns": columns,
        "numeric_columns": [c["name"] for c in columns if c["kind"] == "numeric"],
        "categorical_columns": [c["name"] for c in columns if c["kind"] in ("categorical", "boolean", "text")],
        "kind_counts": kind_counts,
        "numeric_count": kind_counts.get("numeric", 0),
        "categorical_count": sum(
            kind_counts.get(kind, 0) for kind in ("categorical", "text", "boolean")
        ),
        "datetime_count": kind_counts.get("datetime", 0),
        "empty_count": kind_counts.get("empty", 0),
        "high_missing_columns": [c for c in columns if c["missing_pct"] >= 40],
        "id_like_columns": [c["name"] for c in columns if c["is_id_like"]],
        "constant_columns": [c["name"] for c in columns if c["is_constant"]],
        "suggested_target": next(
            (c["name"] for c in columns if c["suggested_target"]), None
        ),
    }


# ---------------------------------------------------------------------------
# Preview pagination
# ---------------------------------------------------------------------------


def _format_cell(value: Any) -> str:
    """Render a cell as a compact string for the HTML table."""
    try:
        if value is None or pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass

    if isinstance(value, (pd.Timestamp, datetime)):
        return value.strftime("%Y-%m-%d") if value.hour == 0 and value.minute == 0 else value.strftime(
            "%Y-%m-%d %H:%M"
        )
    if isinstance(value, bool):
        return "Oui" if value else "Non"
    if isinstance(value, float):
        if math.isfinite(value) and value.is_integer():
            return str(int(value))
        return f"{value:.4g}"
    if isinstance(value, int):
        return str(value)
    text = str(value)
    return text if len(text) <= 80 else text[:77] + "…"


def preview_page(
    frame: pd.DataFrame,
    page: int = 1,
    page_size: int = DEFAULT_PREVIEW_PAGE_SIZE,
) -> dict[str, Any]:
    """Slice a paginated, display-ready preview of the dataframe."""
    page_size = max(1, min(int(page_size), MAX_PREVIEW_PAGE_SIZE))
    total_rows = int(frame.shape[0])
    total_pages = max(1, math.ceil(total_rows / page_size))
    page = max(1, min(int(page), total_pages))
    start = (page - 1) * page_size
    end = min(start + page_size, total_rows)
    chunk = frame.iloc[start:end]

    return {
        "columns": [
            {"name": str(name), "kind": classify_column(frame[name])} for name in frame.columns
        ],
        "rows": [[_format_cell(value) for value in record] for record in chunk.itertuples(index=False)],
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "total_rows": total_rows,
        "rows_display": f"{total_rows:,}".replace(",", "\u202f"),
        "start": start + 1 if total_rows else 0,
        "end": end,
        "has_prev": page > 1,
        "has_next": page < total_pages,
        "prev_page": page - 1,
        "next_page": page + 1,
        "page_sizes": (10, 25, 50, 100),
    }
