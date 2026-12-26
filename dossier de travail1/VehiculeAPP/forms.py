from django import forms

from .models import Vehicule


class VehiculeForm(forms.ModelForm):
    class Meta:
        model = Vehicule
        # entreprise : jamais fournie par le client, fixée côté serveur
        fields = ['immatriculation', 'type_vehicule', 'capacite_kg', 'disponible']

    def __init__(self, *args, entreprise=None, **kwargs):
        super().__init__(*args, **kwargs)
        # Avant is_valid() : permet à Vehicule.clean() de contrôler le type d'entreprise
        if entreprise is not None and not self.instance.pk:
            self.instance.entreprise = entreprise
