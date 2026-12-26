from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import MinLengthValidator
from django.db import models, transaction
from django.utils import timezone

from .validators import valider_gmail, valider_matricule_fiscal


def entreprise_de(utilisateur):
    """Entreprise de l'utilisateur, ou None (anonyme ou compte sans entreprise)."""
    return getattr(utilisateur, 'entreprise', None)


class BaseModel(models.Model):
    created_at = models.DateTimeField('créé le', auto_now_add=True)
    updated_at = models.DateTimeField('modifié le', auto_now=True)

    class Meta:
        abstract = True


class Utilisateur(AbstractUser, BaseModel):
    class Role(models.TextChoices):
        CHARGEUR = 'chargeur', 'Chargeur'
        TRANSPORTEUR = 'transporteur', 'Transporteur'
        ADMIN = 'admin', 'Administrateur'

    user_id = models.CharField('identifiant', max_length=8, primary_key=True, editable=False)
    email = models.EmailField('adresse e-mail', unique=True, validators=[valider_gmail])
    role = models.CharField('rôle', max_length=15, choices=Role.choices, default=Role.CHARGEUR)
    telephone = models.CharField('téléphone', max_length=20, blank=True)

    class Meta:
        verbose_name = 'utilisateur'
        verbose_name_plural = 'utilisateurs'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user_id} — {self.username}'

    @classmethod
    def generer_user_id(cls):
        annee = timezone.now().year % 100
        prefixe = f'{annee:02d}user'
        dernier = (
            cls._default_manager
            .filter(user_id__startswith=prefixe)
            .order_by('-user_id')
            .values_list('user_id', flat=True)
            .first()
        )
        numero = int(dernier[-2:]) + 1 if dernier else 0
        if numero > 99:
            raise ValidationError("Le compteur annuel des utilisateurs (00-99) est épuisé.")
        return f'{prefixe}{numero:02d}'

    def save(self, *args, **kwargs):
        with transaction.atomic():
            if not self.user_id:
                self.user_id = self.generer_user_id()
            if self.is_superuser:
                self.role = self.Role.ADMIN
            super().save(*args, **kwargs)


class Entreprise(BaseModel):
    class TypeEntreprise(models.TextChoices):
        CHARGEUR = 'chargeur', 'Chargeur'
        TRANSPORTEUR = 'transporteur', 'Transporteur'

    raison_sociale = models.CharField('raison sociale', max_length=150)
    matricule_fiscal = models.CharField(
        'matricule fiscal',
        max_length=17,
        unique=True,
        validators=[valider_matricule_fiscal],
    )
    type_entreprise = models.CharField(
        "type d'entreprise", max_length=15, choices=TypeEntreprise.choices
    )
    adresse = models.TextField('adresse', validators=[MinLengthValidator(20)])
    utilisateur = models.OneToOneField(
        Utilisateur,
        on_delete=models.CASCADE,
        related_name='entreprise',
        verbose_name='utilisateur',
    )

    class Meta:
        verbose_name = 'entreprise'
        verbose_name_plural = 'entreprises'
        ordering = ['raison_sociale']

    def __str__(self):
        return self.raison_sociale

    def clean(self):
        if self.matricule_fiscal:
            self.matricule_fiscal = self.matricule_fiscal.strip().upper()

    def save(self, *args, **kwargs):
        with transaction.atomic():
            super().save(*args, **kwargs)
            utilisateur = self.utilisateur
            if utilisateur.role != Utilisateur.Role.ADMIN and utilisateur.role != self.type_entreprise:
                utilisateur.role = self.type_entreprise
                utilisateur.save(update_fields=['role', 'updated_at'])
    

