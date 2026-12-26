from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models, transaction
from django.utils import timezone

from EntrepriseApp.models import BaseModel, Entreprise


class Expedition(BaseModel):
    class Statut(models.TextChoices):
        PUBLIEE = 'publiee', 'Publiée'
        ATTRIBUEE = 'attribuee', 'Attribuée'
        EN_COURS = 'en_cours', 'En cours'
        LIVREE = 'livree', 'Livrée'
        ANNULEE = 'annulee', 'Annulée'

    reference = models.CharField(
        'référence', max_length=12, unique=True, blank=True, editable=False
    )
    ville_depart = models.CharField('ville de départ', max_length=100)
    ville_arrivee = models.CharField("ville d'arrivée", max_length=100)
    poids_kg = models.DecimalField(
        'poids (kg)',
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    date_souhaitee = models.DateField('date souhaitée')
    description = models.TextField('description', blank=True)
    statut = models.CharField(
        'statut', max_length=15, choices=Statut.choices, default=Statut.PUBLIEE
    )
    entreprise = models.ForeignKey(
        Entreprise,
        on_delete=models.CASCADE,
        related_name='expeditions',
        verbose_name='entreprise',
    )

    class Meta:
        verbose_name = 'expédition'
        verbose_name_plural = 'expéditions'
        ordering = ['-created_at']

    def __str__(self):
        return self.reference or f'{self.ville_depart} → {self.ville_arrivee}'

    @classmethod
    def generer_reference(cls):
        annee = timezone.now().year % 100
        prefixe = f'EXP-{annee:02d}-'
        derniere = (
            cls._default_manager
            .filter(reference__startswith=prefixe)
            .order_by('-reference')
            .values_list('reference', flat=True)
            .first()
        )
        numero = int(derniere[-5:]) + 1 if derniere else 1
        if numero > 99999:
            raise ValidationError("Le compteur annuel des expéditions (00001-99999) est épuisé.")
        return f'{prefixe}{numero:05d}'

    def motif_non_suppression(self):
        """Raison métier qui interdit la suppression, ou None."""
        if self.statut not in (self.Statut.PUBLIEE, self.Statut.ANNULEE):
            return "Seules les expéditions publiées ou annulées peuvent être supprimées."
        return None

    def clean(self):
        if self.entreprise_id:
            if self.entreprise.type_entreprise != Entreprise.TypeEntreprise.CHARGEUR:
                raise ValidationError("Une expédition doit être publiée par une entreprise de type chargeur.")

    def save(self, *args, **kwargs):
        with transaction.atomic():
            if not self.reference:
                self.reference = self.generer_reference()
            self.full_clean()
            super().save(*args, **kwargs)



     