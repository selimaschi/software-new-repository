from django import forms
from django.db.models import Q

from ExpeditionAPP.models import Expedition
from VehiculeAPP.models import Vehicule

from .models import Offre


class OffreForm(forms.ModelForm):
    class Meta:
        model = Offre
        # transporteur : jamais fourni par le client (= request.user.entreprise)
        fields = ['expedition', 'vehicule', 'prix', 'delai_jours', 'statut']

    def __init__(self, *args, entreprise=None, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            transporteur = self.instance.transporteur
            # Modification : on garde l'expédition / le véhicule actuels dans la liste
            self.fields['expedition'].queryset = Expedition.objects.filter(
                Q(statut=Expedition.Statut.PUBLIEE) | Q(pk=self.instance.expedition_id)
            )
            self.fields['vehicule'].queryset = Vehicule.objects.filter(
                Q(disponible=True) | Q(pk=self.instance.vehicule_id),
                entreprise=transporteur,
            )
            # Un transporteur ne peut pas s'auto-accepter : seules « proposée » / « retirée »
            if self.instance.statut in (Offre.Statut.ACCEPTEE, Offre.Statut.REFUSEE):
                del self.fields['statut']
            else:
                self.fields['statut'].choices = [
                    (Offre.Statut.PROPOSEE, Offre.Statut.PROPOSEE.label),
                    (Offre.Statut.RETIREE, Offre.Statut.RETIREE.label),
                ]
        else:
            # Création : transporteur fixé avant is_valid() (pour Offre.clean())
            if entreprise is not None:
                self.instance.transporteur = entreprise
            self.fields['expedition'].queryset = Expedition.objects.filter(
                statut=Expedition.Statut.PUBLIEE
            )
            # Uniquement les véhicules DISPONIBLES de SON entreprise
            self.fields['vehicule'].queryset = Vehicule.objects.filter(
                disponible=True, entreprise=entreprise
            )
            del self.fields['statut']  # « proposée » par défaut
