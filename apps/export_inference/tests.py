"""
Tests for model export, standalone pipeline serialization, and predictions CSV.
"""

from __future__ import annotations

import shutil
import tempfile
import joblib
import pandas as pd
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from sklearn.pipeline import Pipeline

from apps.datasets.models import Dataset
from apps.datasets.state import SESSION_KEY
from apps.preprocessing.config import PreprocessingConfig
from apps.preprocessing import services as prep_services
from apps.ml_engine.services import train_model_for_dataset
from apps.ml_engine import services as ml_services
from apps.export_inference.exporter import (
    get_standalone_pipeline,
    export_model_joblib,
    generate_predictions_csv,
    generate_python_snippet,
)


class ExporterTests(TestCase):
    """Test suite for pipeline packaging, joblib export, and CSV predictions."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._tmpdir = tempfile.mkdtemp(prefix="mlstudio-export-")
        cls._override = override_settings(MEDIA_ROOT=cls._tmpdir)
        cls._override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._override.disable()
        shutil.rmtree(cls._tmpdir, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.user = User.objects.create_user(
            username="export-user", password="export-pass-123"
        )
        self.client.force_login(self.user)

        # Create dataset
        csv_data = (
            "age,income,category,target\n"
            "25,50000,A,0\n"
            "30,60000,B,0\n"
            "22,45000,A,0\n"
            "28,52000,B,0\n"
            "55,120000,A,1\n"
            "60,150000,B,1\n"
            "58,130000,A,1\n"
            "62,160000,B,1\n"
        )
        upload = SimpleUploadedFile("customers.csv", csv_data.encode("utf-8"), content_type="text/csv")
        self.dataset = Dataset.objects.create(name="Customer Churn", file=upload, n_rows=8, n_cols=4)

        # Preprocess dataset
        config = PreprocessingConfig(
            target="target",
            features=["age", "income", "category"],
            task_type="classification",
            test_size=0.25,
            random_state=42,
        )
        prep_services.prepare(self.dataset, config)

        # Train a model (Logistic Regression)
        train_model_for_dataset(
            dataset=self.dataset,
            algo_key="logistic_regression",
            params={"C": 1.0, "penalty": "l2"},
            cv_folds=2,
        )

    def test_standalone_pipeline_creation_and_raw_prediction(self):
        """Verify that bundled pipeline can predict on raw unseen DataFrames directly."""
        pipeline = get_standalone_pipeline(self.dataset)
        self.assertIsInstance(pipeline, Pipeline)
        self.assertIn("preprocessor", pipeline.named_steps)
        self.assertIn("model", pipeline.named_steps)

        # Predict on raw data with unencoded categories
        raw_input = pd.DataFrame([{
            "age": 45,
            "income": 80000,
            "category": "A",
        }])
        pred = pipeline.predict(raw_input)
        self.assertEqual(len(pred), 1)

    def test_joblib_file_export_and_reload(self):
        """Export to .joblib, reload with joblib.load and predict."""
        exported_path = export_model_joblib(self.dataset)
        self.assertTrue(exported_path.exists())

        # Reload independently
        reloaded = joblib.load(exported_path)
        self.assertIsInstance(reloaded, Pipeline)

        raw_sample = pd.DataFrame([{"age": 29, "income": 55000, "category": "B"}])
        pred = reloaded.predict(raw_sample)
        self.assertIn(pred[0], [0, 1])

    def test_generate_predictions_csv(self):
        """Generate test set predictions CSV and verify its content."""
        csv_path = generate_predictions_csv(self.dataset)
        self.assertTrue(csv_path.exists())

        df_preds = pd.read_csv(csv_path)
        self.assertIn("actual_value", df_preds.columns)
        self.assertIn("predicted_value", df_preds.columns)
        self.assertIn("is_correct", df_preds.columns)
        self.assertGreater(len(df_preds), 0)

    def test_predictions_csv_keeps_one_file_per_run(self):
        """Each training run keeps its own predictions CSV (no overwrite)."""
        first_path = generate_predictions_csv(self.dataset)

        train_model_for_dataset(
            dataset=self.dataset,
            algo_key="random_forest",
            params={"n_estimators": 10, "max_depth": 3},
            cv_folds=2,
        )
        second_path = generate_predictions_csv(self.dataset)

        self.assertNotEqual(first_path, second_path)
        self.assertTrue(first_path.exists())
        self.assertTrue(second_path.exists())
        self.assertTrue((first_path.parent / "predictions.csv").exists())

    def test_export_refuses_incoherent_preprocessing(self):
        """A model trained on another feature set must not be packaged silently."""
        from apps.export_inference.exporter import ExportError

        incoherent = PreprocessingConfig(
            target="target",
            features=["age", "income"],
            task_type="classification",
            test_size=0.25,
            random_state=42,
        )
        prep_services.prepare(self.dataset, incoherent)

        with self.assertRaises(ExportError) as ctx:
            get_standalone_pipeline(self.dataset)
        self.assertIn("Réentraînez", str(ctx.exception))

    def test_download_views(self):
        """Test HTTP download endpoints for model and CSV."""
        session = self.client.session
        session[SESSION_KEY] = {"dataset_id": str(self.dataset.id)}
        session.save()

        # Download model
        res_model = self.client.get(reverse("export_inference:download_model"))
        self.assertEqual(res_model.status_code, 200)
        self.assertIn("attachment", res_model.get("Content-Disposition", ""))

        # Download CSV
        res_csv = self.client.get(reverse("export_inference:download_predictions"))
        self.assertEqual(res_csv.status_code, 200)
        self.assertIn("attachment", res_csv.get("Content-Disposition", ""))

    def test_inference_schema_and_prediction(self):
        """Test dynamic input schema generation and live prediction computation."""
        from apps.export_inference.predictor import get_feature_input_schema, predict_from_inputs

        schema = get_feature_input_schema(self.dataset)
        names = [f["name"] for f in schema]
        self.assertIn("age", names)
        self.assertIn("income", names)
        self.assertIn("category", names)

        # Single prediction
        res = predict_from_inputs(self.dataset, {
            "age": 35,
            "income": 70000,
            "category": "A",
        })
        self.assertIn("prediction", res)
        self.assertEqual(res["task_type"], "classification")
        self.assertIsNotNone(res["confidence"])

    def test_predict_view_endpoint(self):
        """Test HTMX predict endpoint."""
        session = self.client.session
        session[SESSION_KEY] = {"dataset_id": str(self.dataset.id)}
        session.save()

        res = self.client.post(reverse("export_inference:predict"), {
            "age": 28,
            "income": 50000,
            "category": "B",
        })
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Résultat de la Prédiction")
        self.assertContains(res, "Indice de Confiance")

    def test_pdf_report_generation(self):
        """Verify that xhtml2pdf compiles a valid PDF starting with %PDF."""
        from apps.export_inference.pdf_generator import generate_pdf_report_bytes

        pdf_bytes = generate_pdf_report_bytes(self.dataset)
        self.assertIsInstance(pdf_bytes, bytes)
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))
        self.assertGreater(len(pdf_bytes), 1000)

    def test_download_pdf_view(self):
        """Test PDF download endpoint returns 200 and application/pdf."""
        session = self.client.session
        session[SESSION_KEY] = {"dataset_id": str(self.dataset.id)}
        session.save()

        res = self.client.get(reverse("export_inference:download_pdf"))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res["Content-Type"], "application/pdf")
        self.assertIn("attachment", res.get("Content-Disposition", ""))

    def test_export_inference_index_view_rendering(self):
        """Test full index view rendering with all export cards and playground."""
        session = self.client.session
        session[SESSION_KEY] = {"dataset_id": str(self.dataset.id)}
        session.save()

        res = self.client.get(reverse("export_inference:index"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Pipeline Scikit-Learn Autonome")
        self.assertContains(res, "Prédictions du Jeu de Test")
        self.assertContains(res, "Bac à Sable")
        self.assertContains(res, "Consommation du Pipeline en Python")

    def test_clustering_predictions_csv(self):
        """Clustering export uses labels_ without the eager-default bug."""
        csv_data = (
            "x1,x2\n"
            "1.0,1.1\n1.2,1.0\n0.9,1.3\n1.1,0.9\n"
            "5.0,5.1\n5.2,5.0\n4.9,5.3\n5.1,4.9\n"
            "9.0,9.1\n9.2,9.0\n8.9,9.3\n9.1,8.9\n"
        )
        upload = SimpleUploadedFile("blobs.csv", csv_data.encode("utf-8"), content_type="text/csv")
        dataset = Dataset.objects.create(name="Blobs", file=upload, n_rows=12, n_cols=2)

        config = PreprocessingConfig(
            target=None,
            features=["x1", "x2"],
            task_type="clustering",
            test_size=0.25,
            random_state=42,
        )
        prep_services.prepare(dataset, config)
        train_model_for_dataset(
            dataset=dataset,
            algo_key="kmeans",
            params={"n_clusters": 3},
            cv_folds=2,
        )

        csv_path = generate_predictions_csv(dataset)
        self.assertTrue(csv_path.exists())
        df_preds = pd.read_csv(csv_path)
        self.assertIn("cluster_assigned", df_preds.columns)
        self.assertEqual(len(df_preds), 12)

    def test_predict_view_hides_raw_exception(self):
        """A technical exception must not leak into the HTMX response."""
        from unittest.mock import patch

        session = self.client.session
        session[SESSION_KEY] = {"dataset_id": str(self.dataset.id)}
        session.save()

        with patch(
            "apps.export_inference.views.predict_from_inputs",
            side_effect=RuntimeError("secret-token-42"),
        ):
            with self.assertLogs("apps.export_inference.views", level="ERROR"):
                res = self.client.post(
                    reverse("export_inference:predict"),
                    {"age": 30, "income": 50000, "category": "A"},
                )

        self.assertEqual(res.status_code, 200)
        body = res.content.decode("utf-8")
        self.assertNotIn("secret-token-42", body)
        self.assertIn("Erreur lors de la prédiction", body)

    def test_pdf_template_contains_visualizations_and_caveats(self):
        """The report includes the visualization pointer and interpretation caveats."""
        from django.template.loader import get_template
        from apps.export_inference.pdf_generator import build_report_context

        html = get_template("export_inference/pdf_report_template.html").render(
            build_report_context(self.dataset)
        )
        self.assertIn("Visualisations", html)
        self.assertIn("Réserves d'Interprétation", html)
        self.assertIn("Chaque graphique Plotly", html)

    # -- champion consistency -------------------------------------------
    def _train_runner_up(self) -> None:
        """Train a second algorithm so the latest run is not the champion anymore."""
        train_model_for_dataset(
            dataset=self.dataset,
            algo_key="random_forest",
            params={"n_estimators": 10, "max_depth": 3},
            cv_folds=2,
        )

    def _force_champion(self, algo_key: str) -> None:
        """Make ``algo_key`` the best-scored row of the leaderboard."""
        board = ml_services.load_leaderboard(self.dataset)
        for row in board:
            row["summary_score"] = 0.99 if row["algo_key"] == algo_key else 0.10
            row["is_best"] = row["algo_key"] == algo_key
        board.sort(key=lambda row: row["summary_score"], reverse=True)
        ml_services.save_leaderboard(self.dataset, board)

    def test_leaderboard_records_the_run_identity(self):
        board = ml_services.load_leaderboard(self.dataset)
        self.assertTrue(board)
        for row in board:
            self.assertTrue(row.get("run_id"), msg=row)
            self.assertTrue(str(row.get("artifact_path", "")).endswith(".joblib"))

    def test_report_describes_the_champion_not_the_last_run(self):
        from apps.export_inference.pdf_generator import build_report_context

        self._train_runner_up()          # latest run = random forest
        self._force_champion("logistic_regression")

        context = build_report_context(self.dataset)
        champion_row = next(row for row in context["leaderboard"] if row["is_best"])

        self.assertEqual(context["champion"]["algo_key"], "logistic_regression")
        self.assertEqual(context["report_model"]["algo_key"], "logistic_regression")
        self.assertEqual(context["report_model"]["run_id"], champion_row["run_id"])
        self.assertEqual(context["report_model"]["params"]["C"], 1.0)
        self.assertTrue(context["report_model"]["has_train_metrics"])
        self.assertTrue(context["report_model"]["train_metrics"])

        # The last run is surfaced explicitly instead of replacing the champion.
        self.assertEqual(context["last_run"]["algo_key"], "random_forest")

    def test_report_falls_back_to_classement_when_run_file_is_missing(self):
        from django.template.loader import get_template
        from apps.export_inference.pdf_generator import build_report_context

        self._train_runner_up()
        self._force_champion("logistic_regression")

        board = ml_services.load_leaderboard(self.dataset)
        champion_row = next(row for row in board if row["is_best"])
        ml_services.run_artifacts(self.dataset, champion_row["run_id"])["result"].unlink()

        context = build_report_context(self.dataset)
        self.assertEqual(context["report_model"]["algo_key"], "logistic_regression")
        self.assertEqual(context["report_model"]["params"]["C"], 1.0)
        self.assertFalse(context["report_model"]["has_train_metrics"])
        self.assertIn("introuvable", context["report_notice"])

        html = get_template("export_inference/pdf_report_template.html").render(context)
        self.assertIn("Traçabilité incomplète", html)
        self.assertIn("scores du jeu d'entraînement ne sont pas disponibles", html)
