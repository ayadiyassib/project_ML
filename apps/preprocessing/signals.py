"""
Signal handlers for preprocessing artefacts.

Deleting a ``Dataset`` must also remove its joblib artefacts and any trained
model stored alongside them, otherwise ``media/projects/`` grows forever with
orphaned files.
"""

from __future__ import annotations

from django.db.models.signals import post_delete, pre_delete
from django.dispatch import receiver

from apps.datasets.models import Dataset


@receiver(pre_delete, sender=Dataset)
def _delete_trained_models(sender, instance: Dataset, **kwargs) -> None:
    """Delete ``TrainedModel`` rows before the dataset disappears.

    ``TrainedModel.dataset`` uses ``SET_NULL`` (a model may outlive its data),
    so the rows would survive as orphans once the dataset is deleted.  The
    cleanup happens in ``pre_delete`` because ``post_delete`` runs after the
    foreign keys have already been nulled.
    """
    from apps.ml_engine.models import TrainedModel

    TrainedModel.objects.filter(dataset=instance).delete()


@receiver(post_delete, sender=Dataset)
def _cleanup_project_artifacts(sender, instance: Dataset, **kwargs) -> None:
    # Imported lazily: services imports models, which would be circular at load time.
    from apps.preprocessing.services import clear_artifacts

    clear_artifacts(instance)
