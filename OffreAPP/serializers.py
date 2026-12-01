from  rest_framework import serializers
from .models import Offre

class OffreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Offre
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']

def validate_prix(self, value):
    if value <= 0:
        raise serializers.ValidationError("Le prix doit être supérieur à zéro.")
    return value
def validate_entreprise(self, value):
    if value.type_entreprise != 't':
        raise serializers.ValidationError("Seules les entreprises de type 'transporteur' peuvent créer des offres.")
    return value