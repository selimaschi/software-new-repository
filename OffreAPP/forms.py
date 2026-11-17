from django import forms
from django.db.models import Q

from EntrepriseApp.models import Entreprise
from ExpeditionAPP.models import Expedition
from VehiculeAPP.models import Vehicule

from .models import Offre


class OffreForm(forms.ModelForm):
    class Meta:
        model = Offre
        fields = ['expedition', 'transporteur', 'vehicule', 'prix', 'delai_jours', 'statut']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['transporteur'].queryset = Entreprise.objects.filter(
            type_entreprise=Entreprise.TypeEntreprise.TRANSPORTEUR
        )
        if self.instance.pk:
            # Modification : on garde l'expédition / le véhicule actuels dans la liste
            self.fields['expedition'].queryset = Expedition.objects.filter(
                Q(statut=Expedition.Statut.PUBLIEE) | Q(pk=self.instance.expedition_id)
            )
            self.fields['vehicule'].queryset = Vehicule.objects.filter(
                Q(disponible=True) | Q(pk=self.instance.vehicule_id)
            )
        else:
            # Création : expéditions publiées et véhicules disponibles uniquement
            self.fields['expedition'].queryset = Expedition.objects.filter(
                statut=Expedition.Statut.PUBLIEE
            )
            self.fields['vehicule'].queryset = Vehicule.objects.filter(disponible=True)
            del self.fields['statut']  # « proposée » par défaut