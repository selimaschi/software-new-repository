from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models, transaction

from EntrepriseApp.models import BaseModel, Entreprise, Utilisateur, entreprise_de
from ExpeditionAPP.models import Expedition
from VehiculeAPP.models import Vehicule


def valider_prix_positif(valeur):
    if valeur is None or valeur <= Decimal('0'):
        raise ValidationError("Le prix doit être strictement supérieur à 0.", code='prix_invalide')


class OffreQuerySet(models.QuerySet):
    def visibles_par(self, utilisateur):
        """Matrice des droits : qui peut lire quelles offres."""
        if not utilisateur.is_authenticated:
            return self.none()
        if utilisateur.role == Utilisateur.Role.ADMIN:
            return self
        entreprise = entreprise_de(utilisateur)
        if entreprise is None:
            return self.none()
        if utilisateur.role == Utilisateur.Role.TRANSPORTEUR:
            return self.filter(transporteur=entreprise)
        return self.filter(expedition__entreprise=entreprise)


class Offre(BaseModel):
    class Statut(models.TextChoices):
        PROPOSEE = 'proposee', 'Proposée'
        ACCEPTEE = 'acceptee', 'Acceptée'
        REFUSEE = 'refusee', 'Refusée'
        RETIREE = 'retiree', 'Retirée'

    prix = models.DecimalField(
        'prix', max_digits=10, decimal_places=2, validators=[valider_prix_positif]
    )
    delai_jours = models.PositiveIntegerField(
        'délai (jours)', validators=[MinValueValidator(1)]
    )
    statut = models.CharField(
        'statut', max_length=15, choices=Statut.choices, default=Statut.PROPOSEE
    )
    date_proposition = models.DateField('date de proposition', auto_now_add=True)
    expedition = models.ForeignKey(
        Expedition,
        on_delete=models.CASCADE,
        related_name='offres',
        verbose_name='expédition',
    )
    transporteur = models.ForeignKey(
        Entreprise,
        on_delete=models.CASCADE,
        related_name='offres',
        verbose_name='transporteur',
    )
    vehicule = models.ForeignKey(
        Vehicule,
        on_delete=models.CASCADE,
        related_name='offres',
        verbose_name='véhicule',
    )

    objects = OffreQuerySet.as_manager()

    class Meta:
        verbose_name = 'offre'
        verbose_name_plural = 'offres'
        ordering = ['-created_at']

    def __str__(self):
        return f'Offre n°{self.pk or "—"} sur {self.expedition} par {self.transporteur}'

    def motif_non_suppression(self):
        """Raison métier qui interdit la suppression, ou None."""
        if self.statut == self.Statut.ACCEPTEE:
            return "Une offre acceptée ne peut pas être supprimée."
        return None

    def _ancien_statut(self):
        if self.pk and not self._state.adding:
            return (
                Offre.objects.filter(pk=self.pk)
                .values_list('statut', flat=True)
                .first()
            )
        return None

    def clean(self):
        erreurs = []
        creation = self._state.adding
        transporteur = self.transporteur if self.transporteur_id else None
        vehicule = self.vehicule if self.vehicule_id else None
        expedition = self.expedition if self.expedition_id else None
        ancien_statut = self._ancien_statut()

        if transporteur and transporteur.type_entreprise != Entreprise.TypeEntreprise.TRANSPORTEUR:
            erreurs.append("Une offre ne peut être créée que par une entreprise de type transporteur.")

        if transporteur and vehicule and vehicule.entreprise_id != transporteur.pk:
            erreurs.append("Le véhicule doit appartenir à la même entreprise que le transporteur de l'offre.")

        if expedition and creation and expedition.statut != Expedition.Statut.PUBLIEE:
            erreurs.append("Une expédition ne peut recevoir de nouvelles offres que si son statut est « publiée ».")

        if transporteur and expedition and self.statut == self.Statut.PROPOSEE:
            doublons = Offre.objects.filter(
                expedition=expedition,
                transporteur=transporteur,
                statut=self.Statut.PROPOSEE,
            )
            if self.pk:
                doublons = doublons.exclude(pk=self.pk)
            if doublons.exists():
                erreurs.append("Ce transporteur a déjà une offre proposée sur cette expédition.")

        if vehicule and creation and not vehicule.disponible:
            erreurs.append("Un véhicule indisponible ne peut pas être proposé sur une nouvelle offre.")

        if (
            vehicule
            and expedition
            and self.statut in (self.Statut.PROPOSEE, self.Statut.ACCEPTEE)
            and not vehicule.peut_transporter(expedition.poids_kg)
        ):
            erreurs.append(
                f"Un véhicule de type « {vehicule.get_type_vehicule_display()} » ne peut pas "
                f"transporter {expedition.poids_kg} kg."
            )

        if (
            expedition
            and self.statut == self.Statut.ACCEPTEE
            and ancien_statut != self.Statut.ACCEPTEE
            and expedition.statut != Expedition.Statut.PUBLIEE
        ):
            erreurs.append("Une offre ne peut être acceptée que sur une expédition « publiée ».")

        if erreurs:
            raise ValidationError(erreurs)

    def _appliquer_cascade_acceptation(self):
        expedition = self.expedition
        expedition.statut = Expedition.Statut.ATTRIBUEE
        expedition.save()

        autres = (
            Offre.objects
            .filter(expedition=expedition, statut=self.Statut.PROPOSEE)
            .exclude(pk=self.pk)
        )
        for autre in autres:
            autre.statut = self.Statut.REFUSEE
            autre.save()

        vehicule = self.vehicule
        vehicule.disponible = False
        vehicule.save()

    def save(self, *args, **kwargs):
        with transaction.atomic():
            ancien_statut = self._ancien_statut()
            self.full_clean()
            super().save(*args, **kwargs)
            if self.statut == self.Statut.ACCEPTEE and ancien_statut != self.Statut.ACCEPTEE:
                self._appliquer_cascade_acceptation()


