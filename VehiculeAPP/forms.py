from django import forms

from EntrepriseApp.models import Entreprise

from .models import Vehicule


class VehiculeForm(forms.ModelForm):
    class Meta:
        model = Vehicule
        fields = ['entreprise', 'immatriculation', 'type_vehicule', 'capacite_kg', 'disponible']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Seules les entreprises de type transporteur possèdent des véhicules
        self.fields['entreprise'].queryset = Entreprise.objects.filter(
            type_entreprise=Entreprise.TypeEntreprise.TRANSPORTEUR
        )