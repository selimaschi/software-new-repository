from datetime import date, timedelta

from config.test_utils import APIBase

from .models import Expedition

URL = '/api/expeditions/'


class CrudExpeditionTests(APIBase):
    def test_crud_complet_du_proprietaire(self):
        c = self.comme(self.ch_a)
        r = c.post(URL, self.donnees_expedition(entreprise=self.ent_ch_b.pk), format='json')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data['entreprise'], self.ent_ch_a.pk)  # valeur client ignorée
        self.assertRegex(r.data['reference'], r'^EXP-\d{2}-\d{5}$')
        detail = f"{URL}{r.data['id']}/"
        self.assertEqual(c.get(detail).status_code, 200)
        self.assertEqual(c.put(detail, self.donnees_expedition(), format='json').status_code, 200)
        self.assertEqual(c.put(detail, {'description': 'x'}, format='json').status_code, 400)
        self.assertEqual(c.patch(detail, {'description': 'x'}, format='json').status_code, 200)
        self.assertEqual(c.delete(detail).status_code, 204)
        self.assertEqual(c.delete(detail).status_code, 404)

    def test_validations(self):
        c = self.comme(self.ch_a)
        for champs in ({'poids_kg': '-5'}, {'poids_kg': '0'}, {'ville_arrivee': ' SOUSSE '},
                       {'date_souhaitee': (date.today() - timedelta(days=1)).isoformat()}):
            r = c.post(URL, self.donnees_expedition(**champs), format='json')
            self.assertEqual(r.status_code, 400, champs)

    def test_statut_force_a_la_creation(self):
        r = self.comme(self.ch_a).post(URL, self.donnees_expedition(statut='livree'), format='json')
        self.assertEqual(r.data['statut'], 'publiee')

    def test_suppression_refusee_si_attribuee(self):
        Expedition.objects.filter(pk=self.exp_a.pk).update(statut='attribuee')
        r = self.comme(self.ch_a).delete(f'{URL}{self.exp_a.pk}/')
        self.assertEqual(r.status_code, 400)


class MatriceExpeditionTests(APIBase):
    def test_anonyme_et_jeton_invalide_401(self):
        self.assertEqual(self.client.get(URL).status_code, 401)
        for entete in ('Token abc', 'Bearer abc'):
            self.client.credentials(HTTP_AUTHORIZATION=entete)
            self.assertEqual(self.client.get(URL).status_code, 401, entete)

    def test_matrice(self):
        url_a, url_b = f'{URL}{self.exp_a.pk}/', f'{URL}{self.exp_b.pk}/'
        self.assertEqual(self.comme(self.ch_a).get(URL).status_code, 200)
        r = self.comme(self.tr_a).post(URL, self.donnees_expedition(), format='json')
        self.assertEqual(r.status_code, 403)
        c = self.comme(self.ch_a)
        self.assertEqual(c.patch(url_b, {'description': 'x'}, format='json').status_code, 403)
        self.assertEqual(c.patch(url_a, {'description': 'x'}, format='json').status_code, 200)
        self.assertEqual(self.comme(self.tr_a).delete(url_a).status_code, 403)
        self.assertEqual(self.comme(self.ch_a).delete(url_a).status_code, 204)
        self.assertEqual(self.comme(self.admin).delete(url_b).status_code, 204)

    def test_compte_sans_entreprise_403_et_non_500(self):
        from EntrepriseApp.models import Utilisateur
        seul = Utilisateur.objects.create_user(username='seul', email='seul@gmail.com', password='x')
        r = self.comme(seul).post(URL, self.donnees_expedition(), format='json')
        self.assertEqual(r.status_code, 403)

    def test_offres_d_une_expedition(self):
        self.offre(self.exp_a, self.veh_a, prix=900)
        self.offre(self.exp_a, self.veh_b, prix=700)
        url = f'{URL}{self.exp_a.pk}/offres/'
        r = self.comme(self.ch_a).get(url)
        self.assertEqual([o['prix'] for o in r.data], ['700.00', '900.00'])
        self.assertEqual(self.comme(self.admin).get(url).status_code, 200)
        self.assertEqual(self.comme(self.ch_b).get(url).status_code, 403)
        self.assertEqual(self.comme(self.tr_a).get(url).status_code, 403)


class ListeExpeditionTests(APIBase):
    def test_filtres_recherche_tri_pagination(self):
        for i in range(5):
            self.expedition(self.ent_ch_a, ville_depart='Gabès', poids_kg=100 + i)
        c = self.comme(self.tr_a)
        r = c.get(URL)
        self.assertEqual(set(r.data), {'count', 'next', 'previous', 'results'})
        self.assertEqual((r.data['count'], len(r.data['results'])), (7, 5))
        self.assertEqual(len(c.get(URL, {'page': 2}).data['results']), 2)
        self.assertEqual(c.get(URL, {'ville_depart': 'Gabès'}).data['count'], 5)
        self.assertEqual(c.get(URL, {'ville_depart': 'gabès'}).data['count'], 0)  # filtre exact
        self.assertEqual(c.get(URL, {'search': 'sfax'}).data['count'], 2)  # partiel, sans casse
        poids = c.get(URL, {'ordering': 'poids_kg'}).data['results'][0]['poids_kg']
        self.assertEqual(poids, '100.00')
        r = c.get(URL, {'date_souhaitee_after': (date.today() + timedelta(days=30)).isoformat()})
        self.assertEqual(r.data['count'], 0)
