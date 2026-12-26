from django.urls import reverse

from config.test_utils import MDP, APIBase
from ExpeditionAPP.models import Expedition

from .models import Offre

URL = '/api/offres/'


class OffreAPITests(APIBase):
    def poster(self, user=None, **champs):
        return self.comme(user or self.tr_a).post(URL, self.donnees_offre(**champs), format='json')

    def test_creation_valide_et_doublon(self):
        r = self.poster(transporteur=self.ent_tr_b.pk, statut='acceptee')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual((r.data['transporteur'], r.data['statut']), (self.ent_tr_a.pk, 'proposee'))
        self.assertEqual(self.poster().status_code, 400)

    def test_regles_metier_400(self):
        camionnette = self.vehicule('103 TUN 3', self.ent_tr_a, 'camionnette', 1500)
        indisponible = self.vehicule('104 TUN 4', self.ent_tr_a)
        indisponible.disponible = False
        indisponible.save()
        lourde = self.expedition(self.ent_ch_a, poids_kg=5000)
        annulee = self.expedition(self.ent_ch_a, statut='annulee')
        for champs in ({'prix': '0'}, {'delai_jours': 0}, {'vehicule': self.veh_b.pk},
                       {'vehicule': indisponible.pk}, {'expedition': annulee.pk},
                       {'expedition': lourde.pk, 'vehicule': camionnette.pk}):
            self.assertEqual(self.poster(**champs).status_code, 400, champs)
        self.assertEqual(self.poster(user=self.ch_a).status_code, 403)

    def test_visibilite(self):
        self.offre(self.exp_a, self.veh_a)
        self.offre(self.exp_b, self.veh_b)
        for user, attendu in ((self.tr_a, 1), (self.tr_b, 1), (self.ch_a, 1), (self.admin, 2)):
            self.assertEqual(self.comme(user).get(URL).data['count'], attendu, user.username)

    def test_modification_et_suppression(self):
        offre = self.offre(self.exp_a, self.veh_a)
        url = f'{URL}{offre.pk}/'
        self.assertEqual(self.comme(self.tr_b).get(url).status_code, 404)
        self.assertEqual(self.comme(self.ch_a).delete(url).status_code, 403)
        c = self.comme(self.tr_a)
        self.assertEqual(c.patch(url, {'prix': '450'}, format='json').status_code, 200)
        self.assertEqual(c.patch(url, {'expedition': self.exp_b.pk}, format='json').status_code, 400)
        self.assertEqual(c.delete(url).status_code, 204)

    def test_offre_acceptee_verrouillee_et_cascade(self):
        offre = self.offre(self.exp_a, self.veh_a)
        autre = self.offre(self.exp_a, self.veh_b)
        offre.statut = 'acceptee'
        offre.save()
        self.exp_a.refresh_from_db()
        autre.refresh_from_db()
        self.assertEqual((self.exp_a.statut, autre.statut), (Expedition.Statut.ATTRIBUEE, 'refusee'))
        c = self.comme(self.tr_a)
        self.assertEqual(c.patch(f'{URL}{offre.pk}/', {'prix': '1'}, format='json').status_code, 400)
        self.assertEqual(c.delete(f'{URL}{offre.pk}/').status_code, 400)


class PagesWebOffresTests(APIBase):
    def test_les_prix_ne_sont_plus_publics(self):
        offre = self.offre(self.exp_a, self.veh_a, prix=777)
        pages = [reverse('offres:liste'), reverse('offres:liste_cbv'),
                 reverse('expeditions:detail', args=[self.exp_a.reference]),
                 reverse('expeditions:detail_cbv', args=[self.exp_a.reference]),
                 reverse('vehicules:detail', args=[self.veh_a.pk]),
                 reverse('vehicules:detail_cbv', args=[self.veh_a.pk])]
        for url in pages:
            self.assertNotContains(self.client.get(url), '777')
        for nom in ('offres:detail', 'offres:detail_cbv'):
            self.assertEqual(self.client.get(reverse(nom, args=[offre.pk])).status_code, 404)
        self.client.login(username='chargeur_a', password=MDP)
        self.assertContains(self.client.get(pages[2]), '777')


class JWTTests(APIBase):
    def jetons(self):
        return self.client.post('/api/auth/jwt/', {'username': 'chargeur_a', 'password': MDP}).data

    def test_obtention_usage_renouvellement_falsification(self):
        j = self.jetons()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {j['access']}")
        self.assertEqual(self.client.get('/api/expeditions/').status_code, 200)
        entete, corps, signature = j['access'].split('.')
        faux = f"{entete}.{corps}.{'A' if signature[0] != 'A' else 'B'}{signature[1:]}"
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {faux}')
        self.assertEqual(self.client.get('/api/expeditions/').status_code, 401)
        self.client.credentials()
        r = self.client.post('/api/auth/jwt/refresh/', {'refresh': j['refresh']})
        self.assertIn('access', r.data)

    def test_jeton_expire_401(self):
        from datetime import timedelta

        from rest_framework_simplejwt.tokens import AccessToken

        jeton = AccessToken.for_user(self.ch_a)
        jeton.set_exp(lifetime=-timedelta(seconds=1))
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {jeton}')
        self.assertEqual(self.client.get('/api/expeditions/').status_code, 401)

    def test_token_drf_et_basic(self):
        import base64

        t = self.client.post('/api/auth/token/', {'username': 'chargeur_a', 'password': MDP}).data['token']
        basic = base64.b64encode(f'chargeur_a:{MDP}'.encode()).decode()
        for entete in (f'Token {t}', f'Basic {basic}'):
            self.client.credentials(HTTP_AUTHORIZATION=entete)
            self.assertEqual(self.client.get('/api/expeditions/').status_code, 200)
