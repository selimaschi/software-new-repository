from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from EntreprisesApp.models import Entreprise      # adaptez
from ExpeditionsApp.models import Expedition      # adaptez

U = get_user_model()
URL = '/api/expeditions/'


class ExpeditionSecurityTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ent_a = Entreprise.objects.create(nom="Chargeur A")      # adaptez les champs
        cls.ent_b = Entreprise.objects.create(nom="Chargeur B")
        cls.ent_t = Entreprise.objects.create(nom="Transporteur A")
        cls.ca = U.objects.create_user("chargeur_a", password="x", role="chargeur", entreprise=cls.ent_a)
        cls.cb = U.objects.create_user("chargeur_b", password="x", role="chargeur", entreprise=cls.ent_b)
        cls.ta = U.objects.create_user("transporteur_a", password="x", role="transporteur", entreprise=cls.ent_t)
        cls.admin = U.objects.create_user("admin_a", password="x", role="administrateur")
        cls.payload = {
            "ville_depart": "Sousse", "ville_arrivee": "Tunis",
            "poids_kg": "100.00", "date_souhaitee": "2026-11-25",
            "description": "test",
        }

    def make_exp(self, entreprise):
        return Expedition.objects.create(entreprise=entreprise, **self.payload)

    def test_anonymous_gets_401(self):
        self.assertEqual(self.client.get(URL).status_code, 401)

    def test_invalid_token_gets_401(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token abc')
        self.assertEqual(self.client.get(URL).status_code, 401)

    def test_transporteur_cannot_create(self):
        self.client.force_authenticate(self.ta)
        self.assertEqual(self.client.post(URL, self.payload, format='json').status_code, 403)

    def test_chargeur_create_forces_own_entreprise(self):
        self.client.force_authenticate(self.ca)
        r = self.client.post(URL, {**self.payload, "entreprise": self.ent_b.pk}, format='json')
        self.assertEqual(r.status_code, 201)
        self.assertEqual(Expedition.objects.get(pk=r.data['id']).entreprise, self.ent_a)

    def test_cannot_patch_other_chargeur_expedition(self):
        exp = self.make_exp(self.ent_b)
        self.client.force_authenticate(self.ca)
        self.assertEqual(self.client.patch(f'{URL}{exp.pk}/', {"description": "x"}, format='json').status_code, 403)

    def test_can_patch_own_expedition(self):
        exp = self.make_exp(self.ent_a)
        self.client.force_authenticate(self.ca)
        self.assertEqual(self.client.patch(f'{URL}{exp.pk}/', {"description": "x"}, format='json').status_code, 200)

    def test_admin_can_delete_any(self):
        exp = self.make_exp(self.ent_b)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.delete(f'{URL}{exp.pk}/').status_code, 204)

    def test_transporteur_cannot_delete(self):
        exp = self.make_exp(self.ent_a)
        self.client.force_authenticate(self.ta)
        self.assertEqual(self.client.delete(f'{URL}{exp.pk}/').status_code, 403)

    def test_jwt_bearer_works(self):
        access = str(RefreshToken.for_user(self.ca).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        self.assertEqual(self.client.get(URL).status_code, 200)

    def test_tampered_jwt_gets_401(self):
        access = str(RefreshToken.for_user(self.ca).access_token)
        bad = access[:-1] + ('A' if access[-1] != 'A' else 'B')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {bad}')
        self.assertEqual(self.client.get(URL).status_code, 401)