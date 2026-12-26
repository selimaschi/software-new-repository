from django.utils import timezone
from rest_framework import serializers

from config.serializer_mixins import ModelCleanMixin

from .models import Expedition


class ExpeditionSerializer(ModelCleanMixin, serializers.ModelSerializer):
    owner_field = 'entreprise'

    class Meta:
        model = Expedition
        fields = '__all__'
        read_only_fields = ['reference', 'entreprise', 'created_at', 'updated_at']

    def get_fields(self):
        fields = super().get_fields()
        if self.instance is None:  # comme le site web : une expédition naît « publiée »
            fields['statut'].read_only = True
        return fields

    def validate_date_souhaitee(self, value):
        inchangee = self.instance is not None and getattr(self.instance, 'date_souhaitee', None) == value
        if value < timezone.localdate() and not inchangee:
            raise serializers.ValidationError("La date souhaitée ne peut pas être dans le passé.")
        return value

    def validate(self, attrs):
        depart = attrs.get('ville_depart', getattr(self.instance, 'ville_depart', ''))
        arrivee = attrs.get('ville_arrivee', getattr(self.instance, 'ville_arrivee', ''))
        if depart.strip().casefold() == arrivee.strip().casefold():
            raise serializers.ValidationError(
                {'ville_arrivee': "La ville d'arrivée doit être différente de la ville de départ."}
            )
        return super().validate(attrs)
