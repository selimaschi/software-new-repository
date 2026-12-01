from rest_framework import serializers
from .models import Vehicule


class VehiculeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehicule
        fields = '__all__'
        read_only_fields = ['immatriculation', 'created_at', 'updated_at']

    def validate_capacite_kg(self, value):
        if value <= 100:
            raise serializers.ValidationError("la valeur est mauvaise.")
        return value
    def validate_entreprise(self, value):
        if value.type_entreprise != 't':
            raise serializers.ValidationError("Seules les entreprises de type 'transporteur' peuvent créer des véhicules.")
        return value
        