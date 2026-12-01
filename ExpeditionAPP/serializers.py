from  rest_framework import serializers
from .models import Expedition

class ExpeditionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Expedition
        fields = '__all__'
        read_only_fields = ['reference', 'created_at', 'updated_at']

def validate_poids_kg(self, value):
    if value <= 0:
        raise serializers.ValidationError("Le poids doit être supérieur à zéro.")
    return value

def validate_entreprise(self, value):
    if value.type_entreprise != 'c':
        raise serializers.ValidationError("Seules les entreprises de type 'client' peuvent créer des expéditions.")
    return value
        
       
