"""
Core Views for ML Studio Dashboard, Landing Page, and Workspace Management.
"""

from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST
from apps.accounts.decorators import studio_login_required
from apps.core.context_processors import DEFAULT_PROJECT_STATE, _completed_steps
from apps.datasets.services import available_samples


def root_view(request):
    """
    Public landing page for anonymous visitors,
    or redirect to dashboard for logged-in users.
    """
    if request.user.is_authenticated:
        return redirect("core:dashboard")
    return render(request, "core/landing.html")


def _next_step(state, completed):
    """The one action the dashboard should recommend."""
    if not state.get("dataset_name"):
        return {
            "num": 1,
            "label": "Charger un dataset",
            "description": "Importez un fichier CSV, Excel ou JSON, ou partez d'un jeu de démonstration.",
            "cta": "Charger un dataset",
            "url": "datasets:index",
        }
    if not state.get("preprocessing_done"):
        return {
            "num": 3,
            "label": "Prétraiter les données",
            "description": "Choisissez la cible, les variables et les transformations avant l'entraînement.",
            "cta": "Configurer le prétraitement",
            "url": "preprocessing:index",
        }
    if not state.get("model_trained"):
        return {
            "num": 4,
            "label": "Entraîner un modèle",
            "description": "Le prétraitement est prêt. Choisissez un algorithme et lancez la validation croisée.",
            "cta": "Entraîner un modèle",
            "url": "ml_engine:index",
        }
    if 5 not in completed:
        return {
            "num": 5,
            "label": "Explorer les diagnostics",
            "description": "Analysez les performances, les erreurs et les variables importantes du modèle.",
            "cta": "Voir les diagnostics",
            "url": "model_viz:index",
        }
    if 6 not in completed:
        return {
            "num": 6,
            "label": "Exporter le modèle",
            "description": "Téléchargez le pipeline .joblib, les prédictions ou le rapport PDF.",
            "cta": "Aller à l'export",
            "url": "export_inference:index",
        }
    return {
        "num": 6,
        "label": "Projet terminé",
        "description": "Le pipeline est complet. Téléchargez les artefacts ou commencez un nouveau projet.",
        "cta": "Télécharger le pipeline",
        "url": "export_inference:index",
    }


@studio_login_required
def dashboard_view(request):
    """The studio overview: where the project is, and what to do next."""
    state = request.session.get("project_state", DEFAULT_PROJECT_STATE)
    completed = _completed_steps(state)
    next_step = _next_step(state, completed)

    steps = [
        {
            "num": 1,
            "name": "Données",
            "description": "Importer et profiler le jeu de données.",
            "url": "datasets:index",
            "done": 1 in completed,
            "current": next_step["num"] == 1,
        },
        {
            "num": 2,
            "name": "Exploration",
            "description": "Repérer les distributions, valeurs manquantes et corrélations.",
            "url": "eda:index",
            "done": 2 in completed,
            "current": next_step["num"] == 2,
        },
        {
            "num": 3,
            "name": "Prétraitement",
            "description": "Nettoyer, encoder et découper sans fuite de données.",
            "url": "preprocessing:index",
            "done": 3 in completed,
            "current": next_step["num"] == 3,
        },
        {
            "num": 4,
            "name": "Entraînement",
            "description": "Choisir un algorithme et régler ses hyperparamètres.",
            "url": "ml_engine:index",
            "done": 4 in completed,
            "current": next_step["num"] == 4,
        },
        {
            "num": 5,
            "name": "Diagnostics",
            "description": "Lire les métriques et les graphiques d'erreur.",
            "url": "model_viz:index",
            "done": 5 in completed,
            "current": next_step["num"] == 5,
        },
        {
            "num": 6,
            "name": "Export",
            "description": "Télécharger le pipeline, les prédictions ou le rapport.",
            "url": "export_inference:index",
            "done": 6 in completed,
            "current": next_step["num"] == 6,
        },
    ]

    context = {
        "title": "Vue d'ensemble",
        "state": state,
        "pipeline_steps": steps,
        "next_step": next_step,
        "completed_count": len(completed),
        "progress_percent": round(len(completed) / 6 * 100),
        "samples": available_samples(),
        "has_dataset": bool(state.get("dataset_name")),
    }
    return render(request, "core/dashboard.html", context)


@require_POST
def reset_session_view(request):
    """
    Resets current user project workspace.
    """
    request.session["project_state"] = DEFAULT_PROJECT_STATE.copy()
    request.session.modified = True
    from django.contrib import messages
    messages.success(request, "L'espace de travail a été réinitialisé avec succès.")
    return redirect("core:dashboard")
