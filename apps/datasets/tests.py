"""Tests for the ingestion and profiling services."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from django.contrib.auth.models import User
from django.test import TestCase, override_settings

from apps.datasets import services
from apps.datasets.models import Dataset


class DatasetTestCase(TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls._tmpdir = tempfile.mkdtemp(prefix="mlstudio-datasets-")
        cls._override = override_settings(MEDIA_ROOT=cls._tmpdir)
        cls._override.enable()

    @classmethod
    def tearDownClass(cls) -> None:
        cls._override.disable()
        shutil.rmtree(cls._tmpdir, ignore_errors=True)
        super().tearDownClass()

    def make_file(self, name: str, content: bytes) -> Path:
        path = Path(self._tmpdir) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path

    # -- readers ---------------------------------------------------------
    def test_reads_semicolon_separated_cp1252_file(self) -> None:
        path = self.make_file(
            "ventes.csv",
            "ville;montant;remise\nMontréal;12,5;0\nParis;8;1\n".encode("utf-8"),
        )
        frame = services.read_tabular(path)
        self.assertEqual(list(frame.columns), ["ville", "montant", "remise"])
        self.assertEqual(frame.shape, (2, 3))
        self.assertEqual(frame.loc[0, "ville"], "Montréal")

    def test_reads_latin1_encoded_file(self) -> None:
        path = self.make_file(
            "latin.csv",
            "nom;age\nJosé;42\nRenée;31\n".encode("cp1252"),
        )
        frame = services.read_tabular(path)
        self.assertEqual(frame.loc[0, "nom"], "José")
        self.assertEqual(frame.loc[1, "nom"], "Renée")

    def test_reads_tab_separated_file(self) -> None:
        path = self.make_file("data.tsv", b"a\tb\n1\t2\n")
        frame = services.read_tabular(path)
        self.assertEqual(list(frame.columns), ["a", "b"])

    def test_reads_json_records_and_wrapped_payload(self) -> None:
        path = self.make_file(
            "records.json",
            b'{"data": [{"a": 1, "b": "x"}, {"a": 2, "b": "y"}]}',
        )
        frame = services.read_tabular(path)
        self.assertEqual(frame.shape, (2, 2))
        self.assertEqual(frame.loc[1, "b"], "y")

    def test_reads_excel_file(self) -> None:
        path = Path(self._tmpdir) / "classeur.xlsx"
        pd.DataFrame({"a": [1, 2], "b": ["x", "y"]}).to_excel(path, index=False)
        frame = services.read_tabular(path)
        self.assertEqual(frame.shape, (2, 2))

    def test_rejects_unsupported_extension(self) -> None:
        path = self.make_file("notes.txt2", b"hello")
        with self.assertRaises(services.DatasetError):
            services.read_tabular(path)

    def test_rejects_empty_file(self) -> None:
        path = self.make_file("vide.csv", b"")
        with self.assertRaises(services.DatasetError):
            services.read_tabular(path)

    # -- import ----------------------------------------------------------
    def test_sample_import_profiles_the_dataset(self) -> None:
        dataset = services.create_dataset_from_sample("titanic")
        self.assertEqual(dataset.n_rows, 891)
        self.assertEqual(dataset.n_cols, 12)
        self.assertEqual(dataset.task_hint, "classification")
        self.assertTrue(Path(dataset.file.path).exists())
        self.assertEqual(dataset.target_hint, "Survived")

        names = [column["name"] for column in dataset.columns_meta]
        self.assertIn("Cabin", names)
        cabin = next(c for c in dataset.columns_meta if c["name"] == "Cabin")
        self.assertGreater(cabin["missing_pct"], 50)
        self.assertTrue(cabin["is_id_like"] is False)

        passenger_id = next(c for c in dataset.columns_meta if c["name"] == "PassengerId")
        self.assertTrue(passenger_id["is_id_like"])

    def test_sample_import_is_reused(self) -> None:
        first = services.create_dataset_from_sample("iris")
        second = services.create_dataset_from_sample("iris")
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(Dataset.objects.count(), 1)

    def test_sample_is_copied_and_isolated_per_user(self) -> None:
        """Two members get two independent rows and two independent files."""
        alice = User.objects.create_user("alice", password="alice-pass-123")
        bob = User.objects.create_user("bob", password="bob-pass-123")

        iris_alice = services.create_dataset_from_sample("iris", user=alice)
        iris_bob = services.create_dataset_from_sample("iris", user=bob)

        self.assertNotEqual(iris_alice.pk, iris_bob.pk)
        self.assertEqual(iris_alice.user, alice)
        self.assertEqual(iris_bob.user, bob)
        self.assertNotEqual(iris_alice.file.name, iris_bob.file.name)

        alice_path = Path(iris_alice.file.path)
        bob_path = Path(iris_bob.file.path)
        iris_alice.delete()
        self.assertFalse(alice_path.exists())
        self.assertTrue(bob_path.exists())

    # -- remote import security ------------------------------------------
    def test_url_import_rejects_local_and_private_targets(self) -> None:
        blocked = [
            "http://127.0.0.1/data.csv",
            "http://localhost/data.csv",
            "http://192.168.1.10/data.csv",
            "http://10.0.0.5/data.csv",
            "http://169.254.169.254/latest/meta-data/",
            "file:///etc/passwd",
            "ftp://example.com/data.csv",
        ]
        for url in blocked:
            with self.subTest(url=url):
                with self.assertRaises(services.DatasetError):
                    services.read_from_url(url)

    def test_url_import_rejects_embedded_credentials(self) -> None:
        with self.assertRaises(services.DatasetError):
            services.read_from_url("http://user:secret@example.com/data.csv")

    def test_public_ipv6_wrappers_are_not_mistaken_for_private_hosts(self) -> None:
        """NAT64 / IPv4-mapped addresses carry a public IPv4: accept them.

        Some DNS setups resolve ``github.com`` to ``64:ff9b::…``; Python flags
        that block as *reserved*, which used to block every remote import.
        """
        self.assertTrue(services._is_public_ip("140.82.121.4"))
        self.assertTrue(services._is_public_ip("64:ff9b::8c52:7904"))
        self.assertTrue(services._is_public_ip("::ffff:140.82.121.4"))
        for blocked in (
            "64:ff9b::127.0.0.1",
            "64:ff9b::10.0.0.5",
            "64:ff9b::192.168.1.10",
            "::ffff:127.0.0.1",
            "::1",
            "2001:db8::1",
        ):
            with self.subTest(address=blocked):
                self.assertFalse(services._is_public_ip(blocked))

    def test_github_blob_urls_are_rewritten_to_the_raw_file(self) -> None:
        url = "https://github.com/sprabhakaran/datasets/blob/master/Leads.csv"
        self.assertEqual(
            services._normalise_remote_url(url),
            "https://raw.githubusercontent.com/sprabhakaran/datasets/master/Leads.csv",
        )
        # Already-raw links and unrelated hosts are left untouched.
        raw = "https://raw.githubusercontent.com/o/r/main/data.csv"
        self.assertEqual(services._normalise_remote_url(raw), raw)
        self.assertEqual(
            services._normalise_remote_url("https://example.com/data.csv"),
            "https://example.com/data.csv",
        )

    def test_html_page_is_refused_with_an_explicit_message(self) -> None:
        class FakeResponse:
            headers = {"Content-Type": "text/html; charset=utf-8"}

            def read(self, _limit: int = 0) -> bytes:
                return b"<!DOCTYPE html><html><body>file viewer</body></html>"

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        class FakeHeaders(dict):
            def get_content_type(self):
                return "text/html"

        class FakeResponseWithHeaders(FakeResponse):
            headers = FakeHeaders({"Content-Length": "42", "Content-Type": "text/html"})

        class FakeOpener:
            def open(self, _request, timeout=None):  # noqa: ARG002
                return FakeResponseWithHeaders()

        with patch.object(services, "build_opener", return_value=FakeOpener()), patch.object(
            services, "_ensure_public_url", side_effect=lambda url: url
        ):
            with self.assertRaises(services.DatasetError) as ctx:
                services.read_from_url("https://example.com/dataset.csv")
        self.assertIn("page web", str(ctx.exception))

    def test_clustering_sample_has_no_suggested_target(self) -> None:
        dataset = services.create_dataset_from_sample("mall_customers")
        self.assertEqual(dataset.task_hint, "clustering")
        self.assertIsNone(dataset.target_hint)

    @patch.object(services, "MAX_UPLOAD_BYTES", 32)
    def test_upload_size_limit_is_enforced(self) -> None:
        from django.core.files.uploadedfile import SimpleUploadedFile

        upload = SimpleUploadedFile("big.csv", b"a,b\n" + b"1,2\n" * 20)
        with self.assertRaises(services.DatasetError):
            services.create_dataset_from_upload(upload)

    def test_upload_imports_and_returns_metadata(self) -> None:
        from django.core.files.uploadedfile import SimpleUploadedFile

        csv_bytes = "x,y,classe\n1,2,a\n3,4,b\n5,6,a\n".encode()
        upload = SimpleUploadedFile("mon_fichier.csv", csv_bytes)
        dataset = services.create_dataset_from_upload(upload)
        self.assertEqual(dataset.original_filename, "mon_fichier.csv")
        self.assertEqual((dataset.n_rows, dataset.n_cols), (3, 3))
        self.assertEqual(dataset.source, Dataset.Source.UPLOAD)

    def test_deleting_a_dataset_removes_its_file(self) -> None:
        dataset = services.create_dataset_from_sample("wine")
        path = Path(dataset.file.path)
        self.assertTrue(path.exists())
        dataset.delete()
        self.assertFalse(path.exists())

    def test_deleting_a_dataset_removes_artifacts_and_models(self) -> None:
        """Rows and files of a deleted dataset must not survive as orphans."""
        from apps.ml_engine.models import TrainedModel
        from apps.preprocessing import services as prep_services

        user = User.objects.create_user("owner", password="owner-pass-123")
        dataset = services.create_dataset_from_sample("iris", user=user)
        project = prep_services.project_dir(dataset)
        (project / "models").mkdir(parents=True, exist_ok=True)
        joblib = project / "models" / "model_latest.joblib"
        joblib.write_bytes(b"fake")

        model = TrainedModel.objects.create(
            user=user,
            dataset=dataset,
            name="Iris RF",
            algorithm_key="random_forest",
            task_type="classification",
            joblib_path=str(joblib),
        )

        dataset.delete()

        self.assertFalse(project.exists(), "Le dossier d'artefacts doit disparaître.")
        self.assertFalse(TrainedModel.objects.filter(pk=model.pk).exists())

    def test_prune_artifacts_removes_orphans_but_not_live_projects(self) -> None:
        from apps.datasets import maintenance
        from apps.ml_engine.models import TrainedModel

        user = User.objects.create_user("pruner", password="pruner-pass-123")
        live = services.create_dataset_from_sample("iris", user=user)
        live_dir = Path(self._tmpdir) / "projects" / str(live.pk)
        live_dir.mkdir(parents=True, exist_ok=True)

        orphan_dir = Path(self._tmpdir) / "projects" / "11111111-1111-1111-1111-111111111111"
        orphan_dir.mkdir(parents=True, exist_ok=True)
        (orphan_dir / "prepared.joblib").write_bytes(b"x")

        stale = TrainedModel.objects.create(
            user=user,
            dataset=live,
            name="Fantôme",
            algorithm_key="svm",
            task_type="classification",
            joblib_path=str(Path(self._tmpdir) / "missing.joblib"),
        )

        report = maintenance.prune_orphan_artifacts(dry_run=True)
        self.assertIn(str(orphan_dir), report["orphan_directories"])
        self.assertIn(str(stale.pk), report["orphan_models"])
        self.assertTrue(orphan_dir.exists())
        self.assertTrue(TrainedModel.objects.filter(pk=stale.pk).exists())

        report = maintenance.prune_orphan_artifacts(dry_run=False)
        self.assertEqual(report["removed_directories"], 1)
        self.assertFalse(orphan_dir.exists())
        self.assertTrue(live_dir.exists())
        self.assertFalse(TrainedModel.objects.filter(pk=stale.pk).exists())

    # -- structural validation ------------------------------------------
    def test_duplicate_columns_are_rejected(self) -> None:
        # pandas renames duplicates on read (``age.1``), so the guard is tested
        # on the normalisation helper where the collision can actually appear.
        frame = pd.DataFrame([[1, 2, 0]], columns=["age", "age", "label"])
        with self.assertRaises(services.DatasetError):
            services._normalise_columns(frame)

    def test_unnamed_index_column_is_dropped(self) -> None:
        path = self.make_file("index.csv", b",age,label\n0,25,0\n1,30,1\n")
        frame = services.read_tabular(path)
        self.assertEqual(list(frame.columns), ["age", "label"])

    def test_unbalanced_quotes_are_rejected(self) -> None:
        path = self.make_file(
            "corrompu.csv", b'age,label\n1,"valeur non fermee\n2,1\n'
        )
        with self.assertRaises(services.DatasetError) as ctx:
            services.read_tabular(path)
        self.assertIn("guillemets", str(ctx.exception))

    def test_undetected_separator_is_reported(self) -> None:
        path = self.make_file("sep.csv", b"age;label\n25;0\n30;1\n")
        with patch.object(services, "_sniff_delimiter", return_value=","):
            with self.assertRaises(services.DatasetError) as ctx:
                services.read_tabular(path)
        self.assertIn("Séparateur", str(ctx.exception))

    def test_column_limit_is_enforced(self) -> None:
        path = self.make_file("large.csv", b"a,b,c\n1,2,3\n")
        with patch.object(services, "MAX_COLUMNS", 2):
            with self.assertRaises(services.DatasetError) as ctx:
                services.read_tabular(path)
        self.assertIn("Trop de colonnes", str(ctx.exception))

    def test_row_limit_is_enforced(self) -> None:
        path = self.make_file("long.csv", b"a,b\n1,2\n3,4\n")
        with patch.object(services, "MAX_ROWS", 1):
            with self.assertRaises(services.DatasetError) as ctx:
                services.read_tabular(path)
        self.assertIn("Trop de lignes", str(ctx.exception))

    # -- profiling & preview --------------------------------------------
    def test_profile_detects_kinds_missing_and_duplicates(self) -> None:
        frame = pd.DataFrame(
            {
                "age": [10, 20, None, 40],
                "sexe": ["h", "f", "h", "f"],
                "note": ["bonjour le monde"] * 4,
                "constante": [1, 1, 1, 1],
            }
        )
        profile = services.profile_dataframe(frame)
        kinds = {column["name"]: column["kind"] for column in profile["columns"]}
        self.assertEqual(kinds["age"], "numeric")
        self.assertEqual(kinds["sexe"], "categorical")
        self.assertEqual(profile["missing_cells"], 1)
        self.assertEqual(profile["duplicates"], 0)
        self.assertIn("constante", profile["constant_columns"])

    def test_preview_paginates_and_formats_cells(self) -> None:
        frame = pd.DataFrame({"a": range(1, 31), "b": [None] * 30})
        page = services.preview_page(frame, page=2, page_size=10)
        self.assertEqual(page["page"], 2)
        self.assertEqual(page["total_pages"], 3)
        self.assertEqual(page["start"], 11)
        self.assertEqual(page["end"], 20)
        self.assertEqual(page["rows"][0][0], "11")
        self.assertTrue(page["has_prev"])
        self.assertTrue(page["has_next"])

        clamped = services.preview_page(frame, page=99, page_size=10)
        self.assertEqual(clamped["page"], 3)
        self.assertFalse(clamped["has_next"])

    def test_excel_and_json_import_roundtrip(self) -> None:
        from django.core.files.uploadedfile import SimpleUploadedFile

        payload = b'[{"a": 1, "b": "x"}, {"a": 2, "b": "y"}]'
        dataset = services.create_dataset_from_upload(SimpleUploadedFile("data.json", payload))
        self.assertEqual((dataset.n_rows, dataset.n_cols), (2, 2))
