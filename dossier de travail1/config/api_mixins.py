from rest_framework.exceptions import ValidationError


class SuppressionMetierMixin:
    """Applique à l'API les mêmes interdictions de suppression que le site web."""

    def perform_destroy(self, instance):
        motif = instance.motif_non_suppression()
        if motif:
            raise ValidationError({'detail': motif})
        instance.delete()
