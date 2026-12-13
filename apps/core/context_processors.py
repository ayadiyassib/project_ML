"""
Global context processor for ML Studio.
Injects persistent workspace and pipeline state into every template.
"""

from typing import Dict, Any, List, Optional, Set, Tuple

DEFAULT_PROJECT_STATE: Dict[str, Any] = {
    "project_id": None,
    "dataset_name": None,
    "dataset_path": None,
    "total_rows": 0,
    "total_cols": 0,
    "target_column": None,
    "task_type": None,  # 'classification' | 'regression' | 'clustering'
    "eda_done": False,
    "preprocessing_done": False,
    "model_trained": False,
    "selected_model_name": None,
    "best_score": None,
    "active_step": 1,  # 1: Dataset -> 2: EDA -> 3: Preprocessing -> 4: ML -> 5: Viz -> 6: Export
}

PIPELINE_STEP_DEFS: Tuple[Tuple[int, str, str, str], ...] = (
    (1, "datasets", "Données", "datasets:index"),
    (2, "eda", "Exploration", "eda:index"),
    (3, "preprocessing", "Prétraitement", "preprocessing:index"),
    (4, "ml_engine", "Entraînement", "ml_engine:index"),
    (5, "model_viz", "Diagnostics", "model_viz:index"),
    (6, "export_inference", "Export", "export_inference:index"),
)
STEP_NAMESPACE_MAP: Dict[str, int] = {ns: num for num, ns, _, _ in PIPELINE_STEP_DEFS}


def _resolve_active_step(request) -> Optional[int]:
    """Return the pipeline step (1..6) matching the currently visited Django app."""
    resolver_match = getattr(request, "resolver_match", None)
    if resolver_match is None:
        return None
    for ns in getattr(resolver_match, "namespaces", None) or ():
        if ns in STEP_NAMESPACE_MAP:
            return STEP_NAMESPACE_MAP[ns]
    app_name = getattr(resolver_match, "app_name", None)
    if app_name in STEP_NAMESPACE_MAP:
        return STEP_NAMESPACE_MAP[app_name]
    return None


def _completed_steps(state: Dict[str, Any]) -> Set[int]:
    """Derive which pipeline steps (1..6) are already completed in session."""
    furthest = state.get("active_step") or 1
    has_dataset = bool(state.get("dataset_id") or state.get("dataset_name"))
    preprocessing_done = bool(state.get("preprocessing_done"))
    model_trained = bool(state.get("model_trained"))

    completed: Set[int] = set()
    if has_dataset:
        completed.add(1)
    if has_dataset and (state.get("eda_done") or preprocessing_done or furthest >= 3):
        completed.add(2)
    if preprocessing_done or furthest >= 4:
        completed.add(3)
    if model_trained or furthest >= 5:
        completed.add(4)
    if model_trained and furthest >= 5:
        completed.add(5)
    if model_trained and furthest >= 6:
        completed.add(6)
    return completed


def project_context(request) -> Dict[str, Any]:
    """
    Context processor that ensures 'project', 'current_step', 'stepper_steps',
    and user RBAC context variables are available in every template.
    """
    if "project_state" not in request.session:
        request.session["project_state"] = DEFAULT_PROJECT_STATE.copy()

    state = request.session.get("project_state", DEFAULT_PROJECT_STATE)
    active_step = _resolve_active_step(request)
    completed = _completed_steps(state)
    stepper_steps: List[Dict[str, Any]] = [
        {
            "num": num,
            "namespace": ns,
            "label": label,
            "url_name": url_name,
            "is_active": active_step == num,
            "is_completed": num in completed,
        }
        for num, ns, label, url_name in PIPELINE_STEP_DEFS
    ]

    user = getattr(request, "user", None)
    if user and user.is_authenticated:
        profile = getattr(user, "profile", None)
        initials = profile.initials if profile else (user.username[:2]).upper()
        avatar_color = profile.avatar_color if profile else "#B8323C"
        is_admin = bool(user.is_staff or user.is_superuser)
        role_label = "Administrateur" if is_admin else "Membre Studio"
    else:
        initials = "GU"
        avatar_color = "#756e66"
        is_admin = False
        role_label = "Visiteur"

    return {
        "project": state,
        "current_step": active_step,
        "completed_steps": completed,
        "stepper_steps": stepper_steps,
        "user_initials": initials,
        "avatar_color": avatar_color,
        "is_admin": is_admin,
        "user_role_label": role_label,
    }

