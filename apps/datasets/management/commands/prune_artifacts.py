"""Remove dataset files, project artefacts and rows left behind by hand."""

from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.datasets.maintenance import prune_orphan_artifacts


class Command(BaseCommand):
    help = (
        "Supprime les dossiers media/projects/<id> sans dataset correspondant "
        "et les lignes TrainedModel dont le fichier .joblib a disparu."
    )

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Affiche uniquement ce qui serait supprimé.",
        )

    def handle(self, *args, **options) -> None:
        report = prune_orphan_artifacts(dry_run=bool(options.get("dry_run")))

        if not report["orphan_directories"] and not report["orphan_models"]:
            self.stdout.write(self.style.SUCCESS("Aucun artefact orphelin détecté."))
            return

        for directory in report["orphan_directories"]:
            self.stdout.write(f"Dossier orphelin : {directory}")
        for model_id in report["orphan_models"]:
            self.stdout.write(f"Modèle orphelin : {model_id}")

        if report["dry_run"]:
            self.stdout.write(
                self.style.WARNING(
                    f"Mode simulation : {len(report['orphan_directories'])} dossier(s) "
                    f"et {len(report['orphan_models'])} modèle(s) seraient supprimés."
                )
            )
            return

        self.stdout.write(
            self.style.SUCCESS(
                f"{report['removed_directories']} dossier(s) et "
                f"{report['removed_models']} ligne(s) TrainedModel supprimé(s)."
            )
        )
