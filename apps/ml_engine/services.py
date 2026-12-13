"""
Orchestration and persistence service layer for the ML Engine.
"""

from __future__ import annotations

import json
import logging
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional
import joblib
from sklearn.base import BaseEstimator
from sklearn.pipeline import Pipeline

from apps.datasets.models import Dataset
from apps.preprocessing.config import PreprocessingConfig
from apps.preprocessing.pipeline import build_transformer
from apps.preprocessing.services import load_config, load_prepared, project_dir
from apps.ml_engine.algorithms.registry import ModelRegistry
from apps.ml_engine.algorithms.base import AlgorithmMeta
from apps.ml_engine.models import TrainedModel
from apps.ml_engine.trainer import ModelTrainer, TrainingResult

logger = logging.getLogger(__name__)


class MLEngineError(Exception):
    """Custom exception for ML Engine operational errors."""
    pass


def models_dir(dataset: Dataset) -> Path:
    """Return the directory path where trained models and metrics are saved."""
    path = project_dir(dataset) / "models"
    path.mkdir(parents=True, exist_ok=True)
    return path


def model_artifacts(dataset: Dataset) -> Dict[str, Path]:
    """Dictionary of file paths for model persistence."""
    root = models_dir(dataset)
    return {
        "dir": root,
        "latest_model": root / "latest_model.joblib",
        "latest_result": root / "latest_result.json",
        "leaderboard": root / "leaderboard.json",
    }


def run_artifacts(dataset: Dataset, run_id: str) -> Dict[str, Path]:
    """Per-run artefacts so every training execution keeps its own files."""
    root = models_dir(dataset)
    return {
        "model": root / f"model_{run_id}.joblib",
        "result": root / f"result_{run_id}.json",
    }


def get_available_algorithms(task_type: str) -> List[AlgorithmMeta]:
    """Return algorithms compatible with current dataset task."""
    return ModelRegistry.for_task(task_type)


def load_latest_model(dataset: Dataset) -> Optional[BaseEstimator]:
    """Load the latest trained model estimator from disk."""
    path = model_artifacts(dataset)["latest_model"]
    if not path.exists():
        return None
    try:
        return joblib.load(path)
    except Exception:
        return None


def load_latest_result(dataset: Dataset) -> Optional[Dict[str, Any]]:
    """Load the latest model training evaluation dictionary."""
    path = model_artifacts(dataset)["latest_result"]
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def load_leaderboard(dataset: Dataset) -> List[Dict[str, Any]]:
    """Load the model comparison leaderboard sorted by best score."""
    path = model_artifacts(dataset)["leaderboard"]
    if not path.exists():
        return []
    try:
        board = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(board, list):
            return []
        # Sort descending by summary_score
        return sorted(board, key=lambda x: x.get("summary_score", 0.0), reverse=True)
    except Exception:
        return []


def load_run_result(dataset: Dataset, run_id: str) -> Optional[Dict[str, Any]]:
    """Load the per-run result JSON (full metrics and hyperparameters of one run)."""
    if not run_id:
        return None
    path = run_artifacts(dataset, run_id)["result"]
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    return data if isinstance(data, dict) else None


def save_leaderboard(dataset: Dataset, leaderboard: List[Dict[str, Any]]) -> None:
    """Persist the leaderboard JSON."""
    path = model_artifacts(dataset)["leaderboard"]
    path.write_text(json.dumps(leaderboard, ensure_ascii=False, indent=2), encoding="utf-8")


def record_in_leaderboard(dataset: Dataset, result: TrainingResult) -> List[Dict[str, Any]]:
    """Insert or update a training run in the leaderboard."""
    board = load_leaderboard(dataset)
    
    # Check if an entry for this algo already exists; update it or append
    entry = {
        "algo_key": result.algo_key,
        "algo_name": result.algo_name,
        "task_type": result.task_type,
        "summary_score": round(result.summary_score, 4),
        "cv_mean": result.cv_mean,
        "cv_std": result.cv_std,
        "training_time_ms": round(result.training_time_ms, 2),
        "params": result.params,
        "test_metrics": result.test_metrics,
        # The run identifiers let the PDF report reopen the champion's own
        # result file instead of falling back to "whatever ran last".
        "run_id": result.run_id,
        "artifact_path": result.artifact_path,
        "is_best": False,
    }

    # Replace if exists, else append
    existing_idx = next((i for i, b in enumerate(board) if b.get("algo_key") == result.algo_key), None)
    if existing_idx is not None:
        board[existing_idx] = entry
    else:
        board.append(entry)

    # Sort descending
    board = sorted(board, key=lambda x: x.get("summary_score", 0.0), reverse=True)

    # Flag champion
    if board:
        for b in board:
            b["is_best"] = False
        board[0]["is_best"] = True

    save_leaderboard(dataset, board)
    return board


def train_model_for_dataset(
    dataset: Dataset,
    algo_key: str,
    params: Optional[Dict[str, Any]] = None,
    cv_folds: int = 5,
) -> TrainingResult:
    """
    Complete workflow:
    1. Loads PreparedData
    2. Builds model from ModelRegistry
    3. Trains and computes metrics
    4. Saves latest_model.joblib and latest_result.json
    5. Updates leaderboard
    """
    prepared = load_prepared(dataset)
    if prepared is None:
        raise MLEngineError("Les données n'ont pas encore été prétraitées. Effectuez d'abord l'étape 3.")

    algo_wrapper = ModelRegistry.get(algo_key)
    model = ModelRegistry.build_model(algo_key, prepared.task_type, params)

    # Fold-safe cross-validation: build a Pipeline(ColumnTransformer, model)
    # evaluated on the *raw* training frame so imputation/encoding/scaling are
    # refitted on each fold's training part only.
    cv_estimator = None
    cv_X = None
    cv_y = None
    raw_train = getattr(prepared, "X_train_raw", None)
    if raw_train is not None and prepared.y_train is not None:
        try:
            config = load_config(dataset) or PreprocessingConfig.from_dict(prepared.config)
            transformer = build_transformer(
                config,
                prepared.numeric_features,
                prepared.categorical_features,
                n_train=len(raw_train),
            )
            cv_estimator = Pipeline([("preprocessor", transformer), ("model", model)])
            cv_X = raw_train
            cv_y = prepared.y_train
        except Exception as exc:  # noqa: BLE001 - logged, fallback to matrix CV
            logger.warning("Pipeline de validation croisée non constructible : %s", exc)

    trainer = ModelTrainer(model=model, task_type=prepared.task_type, cv_folds=cv_folds)

    result = trainer.train_and_evaluate(
        X_train=prepared.X_train,
        y_train=prepared.y_train,
        X_test=prepared.X_test,
        y_test=prepared.y_test,
        feature_names=prepared.feature_names,
        class_labels=prepared.class_labels,
        diagnostics_extractor=algo_wrapper.extract_diagnostics,
        cv_estimator=cv_estimator,
        cv_X=cv_X,
        cv_y=cv_y,
    )

    # Enrich metadata
    result.algo_key = algo_key
    result.algo_name = algo_wrapper.name
    result.params = {f.name: f.clean_value(params.get(f.name) if params else None) for f in algo_wrapper.get_hyperparams(prepared.task_type)}

    # Persist a dedicated artefact for this run, plus the "latest" shortcuts
    # kept for the inference/export hub.
    run_id = uuid.uuid4().hex[:12]
    paths = model_artifacts(dataset)
    run_paths = run_artifacts(dataset, run_id)
    result.run_id = run_id
    result.artifact_path = str(run_paths["model"])

    joblib.dump(model, run_paths["model"])
    joblib.dump(model, paths["latest_model"])

    payload = json.dumps(result.to_dict(), ensure_ascii=False, indent=2)
    run_paths["result"].write_text(payload, encoding="utf-8")
    paths["latest_result"].write_text(payload, encoding="utf-8")

    # Update Leaderboard
    record_in_leaderboard(dataset, result)

    return result


def clear_models(dataset: Dataset, user=None) -> None:
    """Remove trained model artefacts and matching ``TrainedModel`` rows.

    ``user`` limits the database cleanup to one account; when omitted every
    record attached to the dataset is removed (used by the per-dataset reset).
    """
    root = models_dir(dataset)
    for path in root.glob("*"):
        try:
            if path.is_file():
                path.unlink()
        except OSError as exc:
            logger.warning("Suppression impossible de %s : %s", path, exc)

    rows = TrainedModel.objects.filter(dataset=dataset)
    if user is not None and getattr(user, "is_authenticated", False):
        rows = rows.filter(user=user)
    rows.delete()
