"""
PDF Report generation engine (100% Python via xhtml2pdf).
Compiles an executive audit report of data preprocessing, model performance, and leaderboard.
"""

from __future__ import annotations

import datetime
from io import BytesIO
from typing import Any, Dict
from django.http import HttpResponse
from django.template.loader import get_template
from django.utils.text import slugify
from xhtml2pdf import pisa

from apps.datasets.models import Dataset
from apps.preprocessing.services import load_prepared
from apps.ml_engine.services import load_latest_result, load_leaderboard, load_run_result
from apps.export_inference.exporter import ExportError


def _report_model(
    dataset: Dataset,
    champion: Dict[str, Any] | None,
    latest_result: Dict[str, Any] | None,
) -> tuple[Dict[str, Any] | None, str]:
    """Return the model the report must describe, plus an optional warning.

    The report is an audit of the *champion*, so its hyperparameters and
    metrics must come from the champion's own run file.  Only when that file
    is missing (leaderboards written by older versions, pruned artefacts) do
    we fall back to the leaderboard row, and the caller is told so.
    """
    if champion:
        stored = load_run_result(dataset, str(champion.get("run_id") or ""))
        if stored:
            stored.setdefault("run_id", champion.get("run_id"))
            stored.setdefault("artifact_path", champion.get("artifact_path"))
            stored["has_train_metrics"] = bool(stored.get("train_metrics"))
            return stored, ""

        rebuilt = {
            "algo_key": champion.get("algo_key", ""),
            "algo_name": champion.get("algo_name", ""),
            "task_type": champion.get("task_type", ""),
            "params": champion.get("params") or {},
            "training_time_ms": champion.get("training_time_ms"),
            "test_metrics": champion.get("test_metrics") or {},
            "cv_mean": champion.get("cv_mean"),
            "cv_std": champion.get("cv_std"),
            "cv_scores": [],
            "cv_error": None,
            "run_id": champion.get("run_id", ""),
            "artifact_path": champion.get("artifact_path", ""),
            "train_metrics": {},
            "has_train_metrics": False,
        }
        return rebuilt, (
            "Le fichier de résultats de l'exécution championne est introuvable "
            "(classement antérieur à la journalisation des exécutions ou artefact supprimé) : "
            "les hyperparamètres et les métriques de test proviennent du classement, "
            "les métriques d'entraînement et les scores par pli ne sont pas disponibles."
        )
    if latest_result:
        latest_result["has_train_metrics"] = bool(latest_result.get("train_metrics"))
    return latest_result, "Aucun classement disponible : le rapport décrit la dernière exécution."


def build_report_context(dataset: Dataset) -> Dict[str, Any]:
    """Collect all dataset, preprocessing, training, and leaderboard details for the audit report."""
    prepared = load_prepared(dataset)
    latest_result = load_latest_result(dataset)
    leaderboard = load_leaderboard(dataset)

    # Determine champion model from leaderboard
    champion = None
    if leaderboard:
        champion = next((b for b in leaderboard if b.get("is_best")), leaderboard[0])

    report_model, report_notice = _report_model(dataset, champion, latest_result)

    # Surface a mismatch instead of silently describing another model.
    last_run = None
    if latest_result and report_model and latest_result.get("run_id") != report_model.get("run_id"):
        last_run = latest_result

    prep_config = prepared.config if prepared else {}

    return {
        "dataset": dataset,
        "prepared": prepared,
        "prep_config": prep_config,
        "latest_result": latest_result,
        "report_model": report_model,
        "report_notice": report_notice,
        "last_run": last_run,
        "leaderboard": leaderboard,
        "champion": champion,
        "generated_at": datetime.datetime.now().strftime("%d/%m/%Y à %H:%M"),
    }


def generate_pdf_report_bytes(dataset: Dataset) -> bytes:
    """Render the HTML report template and compile it into raw PDF bytes."""
    context = build_report_context(dataset)
    template = get_template("export_inference/pdf_report_template.html")
    html_content = template.render(context)

    pdf_buffer = BytesIO()
    pisa_status = pisa.pisaDocument(
        src=BytesIO(html_content.encode("utf-8")),
        dest=pdf_buffer,
        encoding="utf-8",
    )

    if pisa_status.err:
        raise ExportError(f"Erreur lors de la compilation du PDF ({pisa_status.err})")

    return pdf_buffer.getvalue()


def generate_pdf_report_response(dataset: Dataset) -> HttpResponse:
    """Generate the HTTP FileResponse to download the compiled PDF."""
    pdf_bytes = generate_pdf_report_bytes(dataset)
    slug = slugify(dataset.name) or "rapport"
    filename = f"rapport_ml_studio_{slug}.pdf"

    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response
