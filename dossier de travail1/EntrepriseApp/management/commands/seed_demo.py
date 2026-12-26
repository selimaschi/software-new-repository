from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from EntrepriseApp.models import Entreprise, Utilisateur
from ExpeditionAPP.models import Expedition
from OffreAPP.models import Offre
from VehiculeAPP.models import Vehicule

MARQUEUR = '[seed_demo]'


class Command(BaseCommand):
    help = 'Génère le jeu de données de démonstration (EXP-26-00001 et EXP-26-00002).'

    def _utilisateur(self, username, email, role):
        utilisateur = Utilisateur.objects.filter(email=email).first()
        if utilisateur:
            return utilisateur
        return Utilisateur.objects.create_user(
            username=username, email=email, password='Passw0rd!2026', role=role
        )

    def _entreprise(self, raison_sociale, matricule, type_entreprise, adresse, utilisateur):
        entreprise, _ = Entreprise.objects.get_or_create(
            matricule_fiscal=matricule,
            defaults={
                'raison_sociale': raison_sociale,
                'type_entreprise': type_entreprise,
                'adresse': adresse,
                'utilisateur': utilisateur,
            },
        )
        return entreprise

    def _vehicule(self, immatriculation, type_vehicule, capacite_kg, entreprise):
        vehicule, _ = Vehicule.objects.get_or_create(
            immatriculation=immatriculation,
            defaults={
                'type_vehicule': type_vehicule,
                'capacite_kg': capacite_kg,
                'entreprise': entreprise,
            },
        )
        return vehicule

    @transaction.atomic
    def handle(self, *args, **options):
        if Expedition.objects.filter(description__startswith=MARQUEUR).exists():
            self.stdout.write(self.style.WARNING('Le jeu de données de démonstration existe déjà.'))
            return

        chargeur = self._entreprise(
            'Carthage Distribution',
            '1234567AAM000',
            Entreprise.TypeEntreprise.CHARGEUR,
            'Avenue Habib Bourguiba, Immeuble Horizon, 1000 Tunis',
            self._utilisateur('carthage', 'carthage.distribution@gmail.com', Utilisateur.Role.CHARGEUR),
        )
        transporteur_1 = self._entreprise(
            'Sfax Transport Express',
            '2345678BAM000',
            Entreprise.TypeEntreprise.TRANSPORTEUR,
            'Route de Gabès Km 4, Zone Industrielle, 3000 Sfax',
            self._utilisateur('sfaxexpress', 'sfax.transport.express@gmail.com', Utilisateur.Role.TRANSPORTEUR),
        )
        transporteur_2 = self._entreprise(
            'Sahel Logistique',
            '3456789CBM001',
            Entreprise.TypeEntreprise.TRANSPORTEUR,
            'Boulevard de la Corniche, Centre Affaires, 4000 Sousse',
            self._utilisateur('sahellog', 'sahel.logistique@gmail.com', Utilisateur.Role.TRANSPORTEUR),
        )

        vehicule_1 = self._vehicule('201 TUN 1001', Vehicule.TypeVehicule.CAMION_PORTEUR, 12000, transporteur_1)
        vehicule_2 = self._vehicule('202 TUN 2001', Vehicule.TypeVehicule.SEMI_REMORQUE, 24000, transporteur_2)

        date_souhaitee = timezone.localdate() + timedelta(days=10)

        expedition_1 = Expedition.objects.create(
            ville_depart='Tunis',
            ville_arrivee='Sfax',
            poids_kg=8000,
            date_souhaitee=date_souhaitee,
            description=f'{MARQUEUR} Palettes de produits alimentaires',
            entreprise=chargeur,
        )
        Offre.objects.create(
            expedition=expedition_1, transporteur=transporteur_1, vehicule=vehicule_1,
            prix='1200.00', delai_jours=2,
        )
        Offre.objects.create(
            expedition=expedition_1, transporteur=transporteur_2, vehicule=vehicule_2,
            prix='1100.00', delai_jours=3,
        )

        expedition_2 = Expedition.objects.create(
            ville_depart='Sousse',
            ville_arrivee='Bizerte',
            poids_kg=5000,
            date_souhaitee=date_souhaitee,
            description=f'{MARQUEUR} Matériaux de construction',
            entreprise=chargeur,
        )
        Offre.objects.create(
            expedition=expedition_2, transporteur=transporteur_1, vehicule=vehicule_1,
            prix='900.00', delai_jours=2,
        )
        Offre.objects.create(
            expedition=expedition_2, transporteur=transporteur_2, vehicule=vehicule_2,
            prix='850.00', delai_jours=4,
        )

        self.stdout.write(self.style.SUCCESS(
            f'Jeu de données créé : {expedition_1.reference} et {expedition_2.reference}.'
        ))