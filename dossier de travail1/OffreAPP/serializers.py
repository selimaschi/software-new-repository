from rest_framework import serializers

from config.serializer_mixins import ModelCleanMixin

from .models import Offre


class OffreSerializer(ModelCleanMixin, serializers.ModelSerializer):
    owner_field = 'transporteur'

    class Meta:
        model = Offre
        fields = '__all__'
        read_only_fields = ['transporteur', 'statut', 'date_proposition', 'created_at', 'updated_at']

    def validate(self, attrs):
        offre = self.instance
        if offre is not None:
            modifies = {c for c, v in attrs.items() if getattr(offre, c) != v}
            if offre.statut in (Offre.Statut.ACCEPTEE, Offre.Statut.REFUSEE) and modifies:
                raise serializers.ValidationError("Une offre acceptée ou refusée n'est plus modifiable.")
            if 'expedition' in modifies:
                raise serializers.ValidationError({'expedition': "L'expédition d'une offre ne peut pas changer."})
            if 'vehicule' in modifies and not attrs['vehicule'].disponible:
                raise serializers.ValidationError({'vehicule': "Ce véhicule n'est pas disponible."})
        return super().validate(attrs)
