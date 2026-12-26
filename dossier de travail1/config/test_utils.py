from datetime import date, timedelta

from rest_framework.test import APITestCase

from EntrepriseApp.models import Entreprise, Utilisateur
from ExpeditionAPP.models import Expedition
from OffreAPP.models import Offre
from VehiculeAPP.models import Vehicule

MDP = 'Passw0rd!2026'
ADRESSE = 'Avenue Habib Bourguiba, Immeuble Horizon, 1000 Tunis'
DEMAIN = date.today() + timedelta(days=10)


class DonneesMixin:
    """Deux chargeurs, deux transporteurs, un admin, dans la base de TEST."""

    def creer_donnees(self):
        def compte(username, type_entreprise, matricule):
            user = Utilisateur.objects.create_user(
                username=username, email=f'{username}@gmail.com', password=MDP)
            ent = Entreprise.objects.create(
                raison_sociale=username, matricule_fiscal=matricule,
                type_entreprise=type_entreprise, adresse=ADRESSE, utilisateur=user)
            user.refresh_from_db()
            return user, ent

        self.ch_a, self.ent_ch_a = compte('chargeur_a', 'chargeur', '1000001AAM000')
        self.ch_b, self.ent_ch_b = compte('chargeur_b', 'chargeur', '1000002AAM000')
        self.tr_a, self.ent_tr_a = compte('transporteur_a', 'transporteur', '1000003AAM000')
        self.tr_b, self.ent_tr_b = compte('transporteur_b', 'transporteur', '1000004AAM000')
        self.admin = Utilisateur.objects.create_user(
            username='admin_a', email='admin_a@gmail.com', password=MDP, role='admin')
        self.veh_a = self.vehicule('101 TUN 1', self.ent_tr_a)
        self.veh_b = self.vehicule('102 TUN 2', self.ent_tr_b)
        self.exp_a = self.expedition(self.ent_ch_a)
        self.exp_b = self.expedition(self.ent_ch_b)

    def vehicule(self, immat, entreprise, type_vehicule='camion_porteur', capacite=12000):
        return Vehicule.objects.create(immatriculation=immat, entreprise=entreprise,
                                       type_vehicule=type_vehicule, capacite_kg=capacite)

    def expedition(self, entreprise, **champs):
        valeurs = dict(ville_depart='Sfax', ville_arrivee='Tunis', poids_kg=1000,
                       date_souhaitee=DEMAIN, description='Palettes')
        valeurs.update(champs)
        return Expedition.objects.create(entreprise=entreprise, **valeurs)

    def offre(self, expedition, vehicule, prix=500):
        return Offre.objects.create(expedition=expedition, transporteur=vehicule.entreprise,
                                    vehicule=vehicule, prix=prix, delai_jours=2)


class APIBase(DonneesMixin, APITestCase):
    def setUp(self):
        self.creer_donnees()

    def comme(self, user):
        self.client.force_authenticate(user)
        return self.client

    def donnees_expedition(self, **champs):
        d = {'ville_depart': 'Sousse', 'ville_arrivee': 'Bizerte', 'poids_kg': '850.00',
             'date_souhaitee': DEMAIN.isoformat(), 'description': 'Céramique'}
        d.update(champs)
        return d

    def donnees_offre(self, **champs):
        d = {'expedition': self.exp_a.pk, 'vehicule': self.veh_a.pk, 'prix': '500.00',
             'delai_jours': 2}
        d.update(champs)
        return d
