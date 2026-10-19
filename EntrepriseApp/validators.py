from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator


def valider_gmail(valeur):
    if not valeur or not valeur.lower().endswith('@gmail.com'):
        raise ValidationError(
            "Seules les adresses du domaine gmail.com sont acceptées.",
            code='domaine_invalide',
        )


valider_matricule_fiscal = RegexValidator(
    regex=r'^\d{7}[/ -]?[A-Za-z][/ -]?[ABDNPEabdnpe][/ -]?[MPCNEmpcne][/ -]?\d{3}$',
    message="Matricule fiscal invalide (ex. 1234567AAM000 ou 1234567-A-A-M-000).",
    code='matricule_invalide',
)