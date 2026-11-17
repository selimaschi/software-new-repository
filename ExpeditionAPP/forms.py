from django import forms

from EntrepriseApp.models import Entreprise

from .models import Expedition


class ExpeditionForm(forms.ModelForm):
    class Meta:
        model = Expedition
        fields = [
            'entreprise', 'ville_depart', 'ville_arrivee', 'poids_kg',
            'date_souhaitee', 'description', 'statut',
        ]
        widgets = {
            'date_souhaitee': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Seules les entreprises de type chargeur peuvent publier une expédition
        self.fields['entreprise'].queryset = Entreprise.objects.filter(
            type_entreprise=Entreprise.TypeEntreprise.CHARGEUR
        )
        # À la création, le statut est « publiée » par défaut : on ne le demande pas
        if not self.instance.pk:
            del self.fields['statut']