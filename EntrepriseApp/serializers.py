from rest_framework import serializers
from .models import Entreprise

class EntrepriseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Entreprise
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_type_entreprise(self, value):
        if value not in ['c', 't']:
            raise serializers.ValidationError("Le type d'entreprise doit être 'c' (client) ou 't' (transporteur).")
        return value