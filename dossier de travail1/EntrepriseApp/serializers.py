from rest_framework import serializers

from .models import Entreprise


class EntrepriseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Entreprise
        exclude = ['utilisateur']  # le compte associé n'est jamais exposé
