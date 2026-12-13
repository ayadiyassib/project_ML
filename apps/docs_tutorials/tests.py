"""Tests for the documentation catalogue, sanitizer and public routes."""

from __future__ import annotations

from django.test import TestCase
from django.urls import reverse

from apps.docs_tutorials import services


class CatalogAlignmentTests(TestCase):
    """The UI catalogue must document the 11 engine choices without gaps."""

    def test_sheets_cover_the_eleven_engine_choices(self) -> None:
        algorithms = services.get_all_algorithms()
        self.assertEqual(len(algorithms), 10)
        self.assertEqual(services.engine_choice_count(), 11)

        keys = [key for algo in algorithms for key in algo.get("engine_keys", [])]
        self.assertEqual(len(keys), 11)
        self.assertEqual(len(set(keys)), 11, "Chaque choix du moteur doit être couvert une seule fois.")

    def test_engine_choices_match_the_registry(self) -> None:
        from apps.ml_engine.algorithms.registry import ModelRegistry

        documented = {
            key for algo in services.get_all_algorithms() for key in algo.get("engine_keys", [])
        }
        registered = set(ModelRegistry.all_algorithms().keys())
        self.assertEqual(documented, registered)

    def test_every_catalog_entry_has_a_content_file(self) -> None:
        health = services.catalog_health()
        self.assertEqual(health["missing_algorithms"], [])
        self.assertEqual(health["missing_tutorials"], [])

    def test_every_sheet_renders_real_content(self) -> None:
        for algorithm in services.get_all_algorithms():
            with self.subTest(algorithm=algorithm["slug"]):
                detail = services.get_algorithm_by_slug(algorithm["slug"])
                self.assertIn("html_content", detail)
                self.assertNotIn("Fiche en cours de rédaction", detail["html_content"])
                self.assertGreater(len(detail["html_content"]), 200)

    def test_every_tutorial_renders_real_content(self) -> None:
        for tutorial in services.get_all_tutorials():
            with self.subTest(tutorial=tutorial["slug"]):
                detail = services.get_tutorial_by_slug(tutorial["slug"])
                self.assertNotIn("Tutoriel en cours de rédaction", detail["html_content"])
                self.assertGreater(len(detail["html_content"]), 200)


class MarkdownSanitizationTests(TestCase):
    """Raw HTML in the sheets must not survive the ``|safe`` rendering."""

    def test_script_and_event_handlers_are_removed(self) -> None:
        html = services.render_markdown_content(
            "## Titre\n\n<script>alert('xss')</script>\n\n"
            '<img src="x" onerror="alert(1)">\n\n'
            '[lien](javascript:alert(1))\n'
        )
        self.assertNotIn("<script", html.lower())
        self.assertNotIn("alert('xss')", html)
        self.assertNotIn("onerror", html.lower())
        self.assertNotIn("javascript:", html.lower())

    def test_safe_markup_survives(self) -> None:
        html = services.render_markdown_content(
            "# Titre\n\nUn **texte** avec une [source](https://example.com).\n\n"
            "| a | b |\n|---|---|\n| 1 | 2 |\n"
        )
        self.assertIn("<h1", html)
        self.assertIn("<strong>texte</strong>", html)
        self.assertIn('href="https://example.com"', html)
        self.assertIn("<table>", html)


class PublicDocumentationRoutesTests(TestCase):
    """Documentation stays reachable without an account (anonymous wiki)."""

    def test_anonymous_can_browse_the_catalog(self) -> None:
        response = self.client.get(reverse("docs_tutorials:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "choix du moteur")
        self.assertContains(response, "Ctrl K")

    def test_anonymous_can_open_a_sheet_and_a_tutorial(self) -> None:
        algorithm = services.get_all_algorithms()[0]
        tutorial = services.get_all_tutorials()[0]

        sheet = self.client.get(
            reverse("docs_tutorials:algorithm_detail", kwargs={"slug": algorithm["slug"]})
        )
        self.assertEqual(sheet.status_code, 200)

        walkthrough = self.client.get(
            reverse("docs_tutorials:tutorial_detail", kwargs={"slug": tutorial["slug"]})
        )
        self.assertEqual(walkthrough.status_code, 200)
