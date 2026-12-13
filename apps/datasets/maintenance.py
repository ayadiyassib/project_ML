"""Maintenance helpers for dataset files and project artefacts.

Two sources of disk growth are possible in ML Studio:

* a ``Dataset`` row is deleted but its project directory (``media/projects/<id>``)
  survives — normally handled by the ``post_delete`` signal, but a crash or a
  manual database cleanup can leave leftovers;
* a ``TrainedModel`` row points at a ``.joblib`` file that no longer exists
  (storage wiped, manual deletion), which breaks the export and inference hub.

``prune_orphan_artifacts`` detects and (optionally) removes both.
"""

from __future__ import annotations

import shutil
import uuid
from pathlib import Path
from typing import Any

from django.conf import settings

from apps.datasets.models import Dataset

PROJECTS_DIRNAME = "projects"


def _projects_root() -> Path:
    return Path(settings.MEDIA_ROOT) / PROJECTS_DIRNAME


def _is_dataset_id(name: str) -> bool:
    try:
        uuid.UUID(name)
    except (ValueError, TypeError, AttributeError):
        return False
    return True


def scan_orphans() -> dict[str, list[str]]:
    """Return orphan artefacts grouped by kind, without deleting anything."""
    root = _projects_root()
    existing_ids = {str(pk) for pk in Dataset.objects.values_list("id", flat=True)}

    orphan_directories: list[str] = []
    if root.exists():
        for entry in sorted(root.iterdir()):
            if not entry.is_dir():
                continue
            if not _is_dataset_id(entry.name) or entry.name not in existing_ids:
                orphan_directories.append(str(entry))

    # Imported lazily to avoid app-loading order issues.
    from apps.ml_engine.models import TrainedModel

    missing_models: list[str] = []
    for model in TrainedModel.objects.all():
        if not model.joblib_path:
            missing_models.append(str(model.pk))
            continue
        if not Path(model.joblib_path).exists():
            missing_models.append(str(model.pk))

    return {
        "directories": orphan_directories,
        "models": missing_models,
    }


def prune_orphan_artifacts(dry_run: bool = False) -> dict[str, Any]:
    """Remove orphan project directories and ``TrainedModel`` rows.

    Returns a report with what was found and what was removed.  ``dry_run``
    only reports, which is what the ``--dry-run`` command flag uses.
    """
    from apps.ml_engine.models import TrainedModel

    report = scan_orphans()
    removed_directories = 0
    removed_models = 0

    if not dry_run:
        for directory in report["directories"]:
            shutil.rmtree(directory, ignore_errors=True)
            removed_directories += 1

        for model_id in report["models"]:
            TrainedModel.objects.filter(pk=model_id).delete()
            removed_models += 1

    return {
        "dry_run": dry_run,
        "orphan_directories": report["directories"],
        "orphan_models": report["models"],
        "removed_directories": removed_directories,
        "removed_models": removed_models,
    }
