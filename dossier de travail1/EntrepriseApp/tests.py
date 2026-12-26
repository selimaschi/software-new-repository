from datetime import date, timedelta

from django.test import TestCase
from django.urls import reverse

from ExpeditionAPP.models import Expedition
from OffreAPP.models import Offre
from VehiculeAPP.models import Vehicule

from .models import Entreprise, Utilisateur

MDP = 'Passw0rd!2026'
ADRESSE = 'Avenue Habib Bourguiba, Immeuble Horizon, 1000 Tunis'


def creer_compte(username, type_entreprise, matricule):
    user = Utilisateur.objects.create_user(
        username=username, email=f'{username}@gmail.com', password=MDP
    )
    entreprise = Entreprise.objects.create(
        raison_sociale=username.title(), matricule_fiscal=matricule,
        type_entreprise=type_entreprise, adresse=ADRESSE, utilisateur=user,
    )
    return user, entreprise


class AuthentificationTests(TestCase):
    def test_connexion_et_deconnexion_en_post(self):
        creer_compte('alice', 'chargeur', '1234567AAM000')
        r = self.client.post(reverse('login'), {'username': 'alice', 'password': MDP})
        self.assertRedirects(r, reverse('expeditions:liste'))
        # GET sur la déconnexion : refusé (405) ; POST : OK
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        r = self.client.post(reverse('logout'))
        self.assertRedirects(r, reverse('expeditions:liste'))

    def test_inscription_connecte_puis_creation_entreprise(self):
        r = self.client.post(reverse('inscription'), {
            'username': 'nouveau', 'email': 'nouveau@gmail.com', 'telephone': '20123456',
            'password1': MDP, 'password2': MDP,
        })
        self.assertRedirects(r, reverse('entreprises:ajouter'))
        user = Utilisateur.objects.get(username='nouveau')
        self.assertRegex(user.user_id, r'^\d{2}user\d{2}$')
        self.assertEqual(self.client.get(reverse('entreprises:ajouter')).status_code, 200)
        r = self.client.post(reverse('entreprises:ajouter'), {
            'raison_sociale': 'Nouveau SARL', 'matricule_fiscal': '7654321AAM000',
            'type_entreprise': 'transporteur', 'adresse': ADRESSE,
        })
        self.assertRedirects(r, reverse('expeditions:liste'))
        user.refresh_from_db()
        self.assertEqual(user.entreprise.raison_sociale, 'Nouveau SARL')
        self.assertEqual(user.role, 'transporteur')

    def test_inscription_refuse_email_hors_gmail_et_ignore_role_et_staff(self):
        r = self.client.post(reverse('inscription'), {
            'username': 'x', 'email': 'x@yahoo.fr', 'password1': MDP, 'password2': MDP,
        })
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Utilisateur.objects.filter(username='x').exists())
        self.client.post(reverse('inscription'), {
            'username': 'pirate', 'email': 'pirate@gmail.com', 'password1': MDP,
            'password2': MDP, 'is_superuser': 'on', 'is_staff': 'on', 'role': 'admin',
        })
        pirate = Utilisateur.objects.get(username='pirate')
        self.assertFalse(pirate.is_superuser)
        self.assertFalse(pirate.is_staff)
        self.assertNotEqual(pirate.role, 'admin')


class ProtectionDesVuesTests(TestCase):
    def setUp(self):
        self.chargeur, self.ent_c = creer_compte('chargeur1', 'chargeur', '1234567AAM000')
        self.userA, self.entA = creer_compte('transA', 'transporteur', '2345678BAM000')
        self.userB, self.entB = creer_compte('transB', 'transporteur', '3456789CBM001')
        self.vehB = Vehicule.objects.create(
            immatriculation='202 TUN 2001', type_vehicule='fourgon',
            capacite_kg=3000, entreprise=self.entB,
        )
        self.exp = Expedition.objects.create(
            ville_depart='Tunis', ville_arrivee='Sfax', poids_kg=1000,
            date_souhaitee=date.today() + timedelta(days=5), entreprise=self.ent_c,
        )

    def test_visiteur_anonyme_redirige_vers_login_avec_next(self):
        url = reverse('expeditions:supprimer_cbv', args=[self.exp.reference])
        r = self.client.get(url)
        self.assertRedirects(r, f"{reverse('login')}?next={url}")
        for nom in ('vehicules:creer_cbv', 'vehicules:creer', 'offres:creer_cbv',
                    'expeditions:creer_cbv', 'entreprises:ajouter'):
            self.assertEqual(self.client.get(reverse(nom)).status_code, 302, nom)
        # Les pages de lecture restent publiques
        self.assertEqual(self.client.get(reverse('expeditions:liste')).status_code, 200)

    def test_manipulation_section_vii_vehicule_d_un_autre_est_introuvable(self):
        self.client.login(username='transA', password=MDP)
        for nom in ('vehicules:modifier_cbv', 'vehicules:supprimer_cbv',
                    'vehicules:modifier', 'vehicules:supprimer'):
            url = reverse(nom, args=[self.vehB.pk])
            self.assertEqual(self.client.get(url).status_code, 404, nom)
        r = self.client.post(reverse('vehicules:supprimer_cbv', args=[self.vehB.pk]))
        self.assertEqual(r.status_code, 404)
        self.assertTrue(Vehicule.objects.filter(pk=self.vehB.pk).exists())

    def test_proprietaire_peut_modifier_et_supprimer_son_vehicule(self):
        self.client.login(username='transB', password=MDP)
        url = reverse('vehicules:modifier_cbv', args=[self.vehB.pk])
        r = self.client.post(url, {
            'immatriculation': '202 TUN 2001', 'type_vehicule': 'fourgon',
            'capacite_kg': 3200, 'disponible': 'on',
        })
        self.assertEqual(r.status_code, 302)
        self.vehB.refresh_from_db()
        self.assertEqual(self.vehB.capacite_kg, 3200)
        self.client.post(reverse('vehicules:supprimer_cbv', args=[self.vehB.pk]))
        self.assertFalse(Vehicule.objects.filter(pk=self.vehB.pk).exists())

    def test_creation_vehicule_entreprise_fixee_cote_serveur(self):
        self.client.login(username='transA', password=MDP)
        form = self.client.get(reverse('vehicules:creer_cbv')).context['form']
        self.assertNotIn('entreprise', form.fields)
        # Même si le client envoie entreprise=B, elle est ignorée
        self.client.post(reverse('vehicules:creer_cbv'), {
            'immatriculation': '300 TUN 1', 'type_vehicule': 'fourgon',
            'capacite_kg': 2000, 'disponible': 'on', 'entreprise': self.entB.pk,
        })
        self.assertEqual(Vehicule.objects.get(immatriculation='300 TUN 1').entreprise, self.entA)

    def test_chargeur_ne_peut_pas_creer_de_vehicule_ni_d_offre(self):
        self.client.login(username='chargeur1', password=MDP)
        self.assertEqual(self.client.get(reverse('vehicules:creer_cbv')).status_code, 403)
        self.assertEqual(self.client.get(reverse('offres:creer_cbv')).status_code, 403)
        self.assertEqual(self.client.get(reverse('offres:creer')).status_code, 403)

    def test_expedition_sans_champ_entreprise_et_proprietaire_serveur(self):
        self.client.login(username='chargeur1', password=MDP)
        form = self.client.get(reverse('expeditions:creer_cbv')).context['form']
        self.assertNotIn('entreprise', form.fields)
        r = self.client.post(reverse('expeditions:creer_cbv'), {
            'ville_depart': 'Sousse', 'ville_arrivee': 'Gabès', 'poids_kg': '500',
            'date_souhaitee': (date.today() + timedelta(days=3)).isoformat(),
            'description': 'Test', 'entreprise': self.entA.pk,
        })
        self.assertEqual(r.status_code, 302)
        e = Expedition.objects.get(ville_depart='Sousse')
        self.assertEqual(e.entreprise, self.ent_c)
        self.assertRegex(e.reference, r'^EXP-\d{2}-\d{5}$')

    def test_transporteur_ne_peut_pas_creer_d_expedition(self):
        self.client.login(username='transA', password=MDP)
        self.assertEqual(self.client.get(reverse('expeditions:creer_cbv')).status_code, 403)

    def test_expedition_d_un_autre_chargeur_est_introuvable(self):
        autre, _ = creer_compte('chargeur2', 'chargeur', '4567890DBM002')
        self.client.login(username='chargeur2', password=MDP)
        for nom in ('expeditions:modifier_cbv', 'expeditions:supprimer_cbv',
                    'expeditions:modifier', 'expeditions:supprimer'):
            self.assertEqual(
                self.client.get(reverse(nom, args=[self.exp.reference])).status_code, 404, nom)

    def test_offre_sans_entreprise_id_dans_l_url(self):
        vehA = Vehicule.objects.create(
            immatriculation='201 TUN 1001', type_vehicule='fourgon',
            capacite_kg=3000, entreprise=self.entA,
        )
        self.client.login(username='transA', password=MDP)
        form = self.client.get(reverse('offres:creer_cbv')).context['form']
        self.assertNotIn('transporteur', form.fields)
        # Le véhicule de B n'est pas proposé à A
        self.assertEqual(list(form.fields['vehicule'].queryset), [vehA])
        r = self.client.post(reverse('offres:creer_cbv'), {
            'expedition': self.exp.pk, 'vehicule': vehA.pk, 'prix': '500', 'delai_jours': 2,
            'transporteur': self.entB.pk,
        })
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Offre.objects.get().transporteur, self.entA)
        # Utiliser le véhicule d'un autre transporteur est refusé par le formulaire
        r = self.client.post(reverse('offres:creer_cbv'), {
            'expedition': self.exp.pk, 'vehicule': self.vehB.pk, 'prix': '400', 'delai_jours': 2,
        })
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Offre.objects.count(), 1)

    def test_offre_d_un_autre_transporteur_est_introuvable(self):
        vehA = Vehicule.objects.create(
            immatriculation='201 TUN 1001', type_vehicule='fourgon',
            capacite_kg=3000, entreprise=self.entA,
        )
        offre = Offre.objects.create(
            expedition=self.exp, transporteur=self.entA, vehicule=vehA, prix=500, delai_jours=2)
        self.client.login(username='transB', password=MDP)
        for nom in ('offres:modifier_cbv', 'offres:supprimer_cbv',
                    'offres:modifier', 'offres:supprimer'):
            self.assertEqual(self.client.get(reverse(nom, args=[offre.pk])).status_code, 404, nom)
