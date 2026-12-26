from rest_framework import serializers

from config.serializer_mixins import ModelCleanMixin

from .models import Vehicule


class VehiculeSerializer(ModelCleanMixin, serializers.ModelSerializer):
    owner_field = 'entreprise'

    class Meta:
        model = Vehicule
        fields = '__all__'
        read_only_fields = ['entreprise', 'created_at', 'updated_at']
