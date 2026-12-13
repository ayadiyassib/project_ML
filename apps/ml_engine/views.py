"""
Views for the ML Engine module (Step 4 of the ML Studio pipeline).
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional
from django.contrib import messages
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from apps.accounts.models import UserActivityLog
from apps.accounts.services import get_client_ip, log_user_activity
from apps.datasets.state import get_active_dataset, update_state
from apps.preprocessing.services import load_prepared
from apps.ml_engine.algorithms.registry import ModelRegistry
from apps.ml_engine.models import TrainedModel
from apps.ml_engine.services import (
    MLEngineError,
    get_available_algorithms,
    train_model_for_dataset,
    load_latest_result,
    load_leaderboard,
    clear_models,
)

logger = logging.getLogger(__name__)


def _build_context(
    request: HttpRequest,
    dataset,
    selected_key: Optional[str] = None,
    selected_cv_folds: int = 5,
) -> Dict[str, Any]:
    """Helper to assemble full rendering context for the ML training interface."""
    prepared = load_prepared(dataset) if dataset else None
    task_type = prepared.task_type if prepared else None

    available_algos = get_available_algorithms(task_type) if task_type else []
    
    # Determine which algorithm is currently active in the form
    valid_keys = [a.key for a in available_algos]
    if selected_key not in valid_keys:
        selected_key = ModelRegistry.get_default_key(task_type) if task_type else None

    selected_algo = None
    hyperparams = []
    if selected_key and selected_key in ModelRegistry.all_algorithms():
        selected_algo = ModelRegistry.get(selected_key)
        hyperparams = selected_algo.get_hyperparams(task_type or "classification")

    latest_result = load_latest_result(dataset) if dataset else None
    leaderboard = load_leaderboard(dataset) if dataset else []

    return {
        "title": "Entraînement des Modèles ML",
        "dataset": dataset,
        "prepared": prepared,
        "task_type": task_type,
        "available_algorithms": available_algos,
        "selected_algo_key": selected_key,
        "selected_algo": selected_algo,
        "hyperparams": hyperparams,
        "latest_result": latest_result,
        "leaderboard": leaderboard,
        "cv_folds_options": [3, 5, 10],
        "selected_cv_folds": selected_cv_folds,
    }


def index_view(request: HttpRequest) -> HttpResponse:
    """Main view of the ML Engine studio."""
    dataset = get_active_dataset(request)
    if dataset is None:
        return render(
            request,
            "ml_engine/index.html",
            {
                "title": "Entraînement des Modèles ML",
                "dataset": None,
                "prepared": None,
            },
        )

    prepared = load_prepared(dataset)
    if prepared is None:
        messages.warning(request, "Veuillez d'abord configurer et exécuter le prétraitement des données (Étape 3).")

    selected_key = request.GET.get("algo")
    context = _build_context(request, dataset, selected_key)
    return render(request, "ml_engine/index.html", context)


@require_GET
def params_view(request: HttpRequest) -> HttpResponse:
    """HTMX endpoint to return the dynamic hyperparameter controls for a selected algorithm."""
    dataset = get_active_dataset(request)
    algo_key = request.GET.get("algo_key") or request.GET.get("algo")

    prepared = load_prepared(dataset) if dataset else None
    task_type = prepared.task_type if prepared else "classification"

    try:
        algo = ModelRegistry.get(algo_key)
        hyperparams = algo.get_hyperparams(task_type)
    except Exception:
        return HttpResponse('<div class="text-xs text-destructive p-2">Algorithme introuvable.</div>')

    return render(
        request,
        "ml_engine/_params_form.html",
        {
            "algo": algo,
            "hyperparams": hyperparams,
            "task_type": task_type,
        },
    )


@require_POST
def train_view(request: HttpRequest) -> HttpResponse:
    """Execute model training, update session state, and return updated components."""
    is_htmx = request.headers.get("HX-Request") == "true"
    dataset = get_active_dataset(request)
    if dataset is None:
        messages.error(request, "Aucun jeu de données actif.")
        if is_htmx:
            resp = HttpResponse(status=204)
            resp["HX-Redirect"] = reverse("datasets:index")
            return resp
        return redirect("datasets:index")

    prepared = load_prepared(dataset)
    if prepared is None:
        messages.error(request, "Veuillez d'abord exécuter le prétraitement à l'Étape 3.")
        if is_htmx:
            resp = HttpResponse(status=204)
            resp["HX-Redirect"] = reverse("preprocessing:index")
            return resp
        return redirect("preprocessing:index")

    algo_key = request.POST.get("algo_key")

    # Validate cv_folds *before* the try block: a malformed value must never
    # surface as an unhandled ValueError/500.
    try:
        cv_folds = int(request.POST.get("cv_folds", 5))
    except (TypeError, ValueError):
        messages.error(request, "Le nombre de plis de validation croisée doit être un entier.")
        if is_htmx:
            context = _build_context(request, dataset, algo_key)
            return render(request, "ml_engine/_train_htmx.html", context)
        return redirect("ml_engine:index")

    try:
        algo = ModelRegistry.get(algo_key)
        fields = algo.get_hyperparams(prepared.task_type)
        params: Dict[str, Any] = {}
        for f in fields:
            raw_val = request.POST.get(f.name)
            params[f.name] = f.clean_value(raw_val)

        # Train model & record metrics
        result = train_model_for_dataset(
            dataset=dataset,
            algo_key=algo_key,
            params=params,
            cv_folds=cv_folds,
        )

        # Update global session workspace state
        update_state(
            request,
            model_trained=True,
            selected_model_name=result.algo_name,
            best_score=result.summary_score,
            active_step=4,
        )

        # 🗄️ Persistance en base de données (100% DB-Linked)
        if request.user.is_authenticated:
            TrainedModel.objects.create(
                user=request.user,
                dataset=dataset,
                name=result.algo_name,
                algorithm_key=algo_key,
                task_type=prepared.task_type,
                hyperparameters=params,
                metrics=result.test_metrics or result.train_metrics or {},
                joblib_path=result.artifact_path,
            )
            log_user_activity(
                request.user,
                UserActivityLog.ActionChoices.TRAIN_MODEL,
                ip=get_client_ip(request),
                details=f"Entraînement réussi : {result.algo_name}",
            )

        messages.success(
            request,
            f"Modèle '{result.algo_name}' entraîné avec succès en {round(result.training_time_ms, 1)} ms !"
        )
        if result.cv_error:
            messages.warning(
                request,
                f"Validation croisée non calculée : {result.cv_error[:180]}",
            )

    except MLEngineError as exc:
        messages.error(request, f"Erreur lors de l'entraînement : {exc}")
        if is_htmx:
            context = _build_context(request, dataset, algo_key, selected_cv_folds=cv_folds)
            return render(request, "ml_engine/_train_htmx.html", context)
        return redirect("ml_engine:index")
    except ValueError as exc:
        messages.error(request, f"Paramètres invalides : {exc}")
        if is_htmx:
            context = _build_context(request, dataset, algo_key, selected_cv_folds=cv_folds)
            return render(request, "ml_engine/_train_htmx.html", context)
        return redirect("ml_engine:index")
    except Exception:
        logger.exception(
            "Échec inattendu de l'entraînement (dataset=%s, algo=%s)",
            getattr(dataset, "pk", None),
            algo_key,
        )
        messages.error(
            request,
            "Une erreur inattendue est survenue pendant l'entraînement. "
            "Consultez les journaux du serveur pour le détail technique.",
        )
        if is_htmx:
            context = _build_context(request, dataset, algo_key, selected_cv_folds=cv_folds)
            return render(request, "ml_engine/_train_htmx.html", context)
        return redirect("ml_engine:index")

    # If HTMX request, render only the main deck partial + OOB toast (never base.html)
    if is_htmx:
        context = _build_context(request, dataset, algo_key, selected_cv_folds=cv_folds)
        return render(request, "ml_engine/_train_htmx.html", context)

    return redirect("ml_engine:index")


@require_GET
def leaderboard_view(request: HttpRequest) -> HttpResponse:
    """HTMX endpoint returning the refreshed leaderboard component."""
    dataset = get_active_dataset(request)
    board = load_leaderboard(dataset) if dataset else []
    return render(
        request,
        "ml_engine/_leaderboard.html",
        {"leaderboard": board},
    )


@require_POST
def reset_view(request: HttpRequest) -> HttpResponse:
    """Clear all trained models and leaderboard for the active dataset."""
    dataset = get_active_dataset(request)
    if dataset:
        clear_models(dataset, user=request.user if request.user.is_authenticated else None)
        update_state(
            request,
            model_trained=False,
            selected_model_name=None,
            best_score=None,
            active_step=4,
        )
        messages.success(request, "Historique des modèles et leaderboard réinitialisés.")

    return redirect("ml_engine:index")
