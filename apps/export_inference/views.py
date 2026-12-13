"""
Views for Model Export, Predictions Export, and Live Inference (Step 6 of ML Studio).
"""

from __future__ import annotations

import logging
from typing import Any, Dict
from django.contrib import messages
from django.http import FileResponse, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.utils.html import escape
from django.views.decorators.http import require_GET, require_POST

from apps.datasets.state import current_state, get_active_dataset, update_state
from apps.preprocessing.services import load_prepared
from apps.ml_engine.services import load_latest_model, load_latest_result, load_leaderboard
from apps.export_inference.exporter import (
    ExportError,
    export_model_joblib,
    generate_predictions_csv,
    generate_python_snippet,
)
from apps.export_inference.predictor import get_feature_input_schema, predict_from_inputs
from apps.export_inference.pdf_generator import generate_pdf_report_response

logger = logging.getLogger(__name__)


def _error_fragment(message: str) -> HttpResponse:
    """Return a safe HTMX error card (message is escaped)."""
    return HttpResponse(
        '<div class="p-4 text-xs text-destructive bg-destructive/10 rounded-xl border border-destructive/30">'
        f"{escape(message)}</div>"
    )


def _build_context(request: HttpRequest, dataset) -> Dict[str, Any]:
    """Assemble context for the export and inference hub."""
    prepared = load_prepared(dataset) if dataset else None
    latest_result = load_latest_result(dataset) if dataset else None
    leaderboard = load_leaderboard(dataset) if dataset else []
    model = load_latest_model(dataset) if dataset else None
    inference_schema = get_feature_input_schema(dataset) if dataset else []

    # Sample row for Python code snippet
    sample_row = {}
    if prepared and prepared.raw_features and prepared.df_clean is not None and not prepared.df_clean.empty:
        first_row = prepared.df_clean[prepared.raw_features].iloc[0].to_dict()
        # Ensure values are JSON serializable
        sample_row = {
            k: (float(v) if isinstance(v, (int, float)) else str(v))
            for k, v in first_row.items()
        }

    python_snippet = generate_python_snippet(dataset, sample_row) if dataset else ""

    return {
        "title": "Export de Pipeline & Inférence",
        "dataset": dataset,
        "prepared": prepared,
        "latest_result": latest_result,
        "leaderboard": leaderboard,
        "has_model": model is not None,
        "python_snippet": python_snippet,
        "sample_row": sample_row,
        "inference_schema": inference_schema,
    }


def index_view(request: HttpRequest) -> HttpResponse:
    """Main hub for exports, playground, and audit report."""
    dataset = get_active_dataset(request)
    context = _build_context(request, dataset)
    if context["has_model"] and (current_state(request).get("active_step") or 1) < 6:
        update_state(request, active_step=6)
    return render(request, "export_inference/index.html", context)


@require_GET
def download_model_view(request: HttpRequest) -> HttpResponse:
    """Download the production-ready Scikit-Learn Pipeline (.joblib)."""
    dataset = get_active_dataset(request)
    if dataset is None:
        messages.error(request, "Aucun jeu de données actif.")
        return redirect("datasets:index")

    try:
        file_path = export_model_joblib(dataset)
        response = FileResponse(open(file_path, "rb"), as_attachment=True, filename=file_path.name)
        return response
    except ExportError as exc:
        messages.error(request, f"Échec de l'export du modèle : {exc}")
        return redirect("export_inference:index")
    except Exception:
        logger.exception("Export .joblib impossible (dataset=%s)", getattr(dataset, "pk", None))
        messages.error(request, "Échec de l'export du modèle. Consultez les journaux du serveur.")
        return redirect("export_inference:index")


@require_GET
def download_predictions_view(request: HttpRequest) -> HttpResponse:
    """Download test set predictions (CSV)."""
    dataset = get_active_dataset(request)
    if dataset is None:
        messages.error(request, "Aucun jeu de données actif.")
        return redirect("datasets:index")

    try:
        csv_path = generate_predictions_csv(dataset)
        response = FileResponse(open(csv_path, "rb"), as_attachment=True, filename=csv_path.name)
        return response
    except ExportError as exc:
        messages.error(request, f"Échec de l'export des prédictions : {exc}")
        return redirect("export_inference:index")
    except Exception:
        logger.exception("Export CSV des prédictions impossible (dataset=%s)", getattr(dataset, "pk", None))
        messages.error(request, "Échec de l'export des prédictions. Consultez les journaux du serveur.")
        return redirect("export_inference:index")


@require_POST
def predict_view(request: HttpRequest) -> HttpResponse:
    """Execute live single-sample prediction and return HTMX partial card."""
    dataset = get_active_dataset(request)
    if dataset is None:
        return HttpResponse('<div class="p-4 text-xs text-destructive bg-destructive/10 rounded-xl border border-destructive/30">Aucun jeu de données actif.</div>')

    try:
        result = predict_from_inputs(dataset, request.POST)
        return render(
            request,
            "export_inference/_prediction_result.html",
            {"prediction_result": result},
        )
    except ExportError as exc:
        return _error_fragment(f"Erreur lors de la prédiction : {exc}")
    except Exception:
        logger.exception("Prédiction en direct impossible (dataset=%s)", getattr(dataset, "pk", None))
        return _error_fragment(
            "Erreur lors de la prédiction. Vérifiez les champs saisis ou réentraînez le modèle."
        )


@require_GET
def download_pdf_view(request: HttpRequest) -> HttpResponse:
    """Compile and download the executive audit PDF report."""
    dataset = get_active_dataset(request)
    if dataset is None:
        messages.error(request, "Aucun jeu de données actif.")
        return redirect("datasets:index")

    try:
        return generate_pdf_report_response(dataset)
    except ExportError as exc:
        messages.error(request, f"Échec de génération du rapport PDF : {exc}")
        return redirect("export_inference:index")
    except Exception:
        logger.exception("Génération PDF impossible (dataset=%s)", getattr(dataset, "pk", None))
        messages.error(request, "Échec de génération du rapport PDF. Consultez les journaux du serveur.")
        return redirect("export_inference:index")
