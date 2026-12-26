from django import forms

from .models import Expedition


class ExpeditionForm(forms.ModelForm):
    class Meta:
        model = Expedition
        # entreprise et reference : jamais fournies par le client
        fields = [
            'ville_depart', 'ville_arrivee', 'poids_kg',
            'date_souhaitee', 'description', 'statut',
        ]
        widgets = {
            'date_souhaitee': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, entreprise=None, **kwargs):
        super().__init__(*args, **kwargs)
        # À la création : entreprise fixée avant is_valid() (pour Expedition.clean())
        # et statut « publiée » par défaut : on ne le demande pas
        if not self.instance.pk:
            if entreprise is not None:
                self.instance.entreprise = entreprise
            del self.fields['statut']
