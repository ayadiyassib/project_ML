"""Tests for global UI context processor, topbar stepper, and shell templates."""

import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.datasets.models import Dataset
from apps.datasets.state import SESSION_KEY


class TopbarStepperAndShellTests(TestCase):
    """Verify stepper active/completed state and template bug fixes."""

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls._tmpdir = tempfile.mkdtemp(prefix="mlstudio-core-test-")
        cls._override = override_settings(MEDIA_ROOT=cls._tmpdir)
        cls._override.enable()

    @classmethod
    def tearDownClass(cls) -> None:
        cls._override.disable()
        shutil.rmtree(cls._tmpdir, ignore_errors=True)
        super().tearDownClass()

    def setUp(self) -> None:
        User = get_user_model()
        self.user = User.objects.create_user(username="tester", password="secret-password-123")
        self.client.force_login(self.user)
        upload = SimpleUploadedFile("iris.csv", b"a,b,target\n1,2,0\n3,4,1\n", content_type="text/csv")
        self.dataset = Dataset.objects.create(name="iris.csv", file=upload, n_rows=2, n_cols=3)

    def test_datasets_page_does_not_render_raw_django_comment(self) -> None:
        resp = self.client.get(reverse("datasets:index"))
        self.assertEqual(resp.status_code, 200)
        self.assertNotContains(resp, "{#")
        self.assertNotContains(resp, "Expects an Alpine scope exposing")

    def test_stepper_highlights_visited_app_even_when_session_lags_or_leads(self) -> None:
        # Session still thinks active_step=2 (just loaded dataset), while user visits Step 3
        session = self.client.session
        session[SESSION_KEY] = {
            "dataset_id": str(self.dataset.id),
            "dataset_name": self.dataset.name,
            "eda_done": True,
            "preprocessing_done": False,
            "model_trained": False,
            "active_step": 2,
        }
        session.save()

        resp = self.client.get(reverse("preprocessing:index"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context["current_step"], 3)
        stepper = {s["num"]: s for s in resp.context["stepper_steps"]}
        self.assertTrue(stepper[3]["is_active"])
        self.assertFalse(stepper[2]["is_active"])
        self.assertTrue(stepper[1]["is_completed"])
        self.assertTrue(stepper[2]["is_completed"])
        self.assertFalse(stepper[3]["is_completed"])
        self.assertContains(resp, 'data-testid="pipeline-step-3"')
        self.assertContains(resp, 'aria-current="page"')
        self.assertContains(resp, 'data-step-state="done"')

    def test_stepper_step_6_active_when_visiting_export_inference(self) -> None:
        session = self.client.session
        session[SESSION_KEY] = {
            "dataset_id": str(self.dataset.id),
            "dataset_name": self.dataset.name,
            "eda_done": True,
            "preprocessing_done": True,
            "model_trained": True,
            "active_step": 5,
        }
        session.save()

        resp = self.client.get(reverse("export_inference:index"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context["current_step"], 6)
        stepper = {s["num"]: s for s in resp.context["stepper_steps"]}
        self.assertTrue(stepper[6]["is_active"])
        self.assertFalse(stepper[5]["is_active"])
        self.assertTrue(stepper[5]["is_completed"])

    def test_stepper_maps_all_pipeline_apps_and_none_on_dashboard(self) -> None:
        cases = [
            ("datasets:index", 1),
            ("eda:index", 2),
            ("preprocessing:index", 3),
            ("ml_engine:index", 4),
            ("model_viz:index", 5),
            ("export_inference:index", 6),
            ("core:dashboard", None),
        ]
        for url_name, expected_step in cases:
            with self.subTest(url_name=url_name):
                resp = self.client.get(reverse(url_name))
                self.assertEqual(resp.status_code, 200)
                self.assertEqual(resp.context["current_step"], expected_step)

    def test_sidebar_and_main_landmarks_present(self) -> None:
        resp = self.client.get(reverse("core:dashboard"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'id="sidebar"')
        self.assertContains(resp, 'class="sidebar"')
        self.assertContains(resp, 'aria-label="Navigation principale"')
        self.assertContains(resp, 'id="main-content"')
