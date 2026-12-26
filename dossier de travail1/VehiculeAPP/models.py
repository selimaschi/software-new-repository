from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models, transaction

from EntrepriseApp.models import BaseModel, Entreprise


class Vehicule(BaseModel):
    class TypeVehicule(models.TextChoices):
        CAMIONNETTE = 'camionnette', 'Camionnette / utilitaire léger'
        FOURGON = 'fourgon', 'Fourgon'
        CAMION_PORTEUR = 'camion_porteur', 'Camion porteur'
        SEMI_REMORQUE = 'semi_remorque', 'Semi-remorque'

    CHARGE_MAX_KG = {
        TypeVehicule.CAMIONNETTE: Decimal('1500'),
        TypeVehicule.FOURGON: Decimal('3500'),
        TypeVehicule.CAMION_PORTEUR: Decimal('19000'),
        TypeVehicule.SEMI_REMORQUE: Decimal('26000'),
    }

    immatriculation = models.CharField('immatriculation', max_length=20, unique=True)
    type_vehicule = models.CharField(
        'type de véhicule', max_length=20, choices=TypeVehicule.choices
    )
    capacite_kg = models.PositiveIntegerField(
        'capacité (kg)', validators=[MinValueValidator(1)]
    )
    disponible = models.BooleanField('disponible', default=True)
    entreprise = models.ForeignKey(
        Entreprise,
        on_delete=models.CASCADE,
        related_name='vehicules',
        verbose_name='entreprise',
    )

    class Meta:
        verbose_name = 'véhicule'
        verbose_name_plural = 'véhicules'
        ordering = ['immatriculation']

    def __str__(self):
        return f'{self.immatriculation} ({self.get_type_vehicule_display()})'

    def peut_transporter(self, poids_kg):
        limite = self.CHARGE_MAX_KG.get(self.type_vehicule)
        if limite is None:
            return False
        return Decimal(str(poids_kg)) <= limite

    def motif_non_suppression(self):
        """Raison métier qui interdit la suppression, ou None."""
        if self.offres.filter(statut='acceptee').exists():
            return "Ce véhicule est lié à une offre acceptée : suppression refusée."
        return None

    def clean(self):
        if self.entreprise_id:
            if self.entreprise.type_entreprise != Entreprise.TypeEntreprise.TRANSPORTEUR:
                raise ValidationError("Un véhicule doit appartenir à une entreprise de type transporteur.")

    def save(self, *args, **kwargs):
        with transaction.atomic():
            self.full_clean()
            super().save(*args, **kwargs)

   
   