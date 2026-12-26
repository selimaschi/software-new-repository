from config.test_utils import APIBase

URL = '/api/vehicules/'


class VehiculeAPITests(APIBase):
    def donnees(self, **champs):
        d = {'immatriculation': '900 TUN 9', 'type_vehicule': 'fourgon', 'capacite_kg': 2000}
        d.update(champs)
        return d

    def test_creation_entreprise_deduite(self):
        r = self.comme(self.tr_a).post(URL, self.donnees(entreprise=self.ent_tr_b.pk), format='json')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data['entreprise'], self.ent_tr_a.pk)

    def test_capacite_nulle_400(self):
        r = self.comme(self.tr_a).post(URL, self.donnees(capacite_kg=0), format='json')
        self.assertEqual(r.status_code, 400)

    def test_droits(self):
        self.assertEqual(self.comme(self.ch_a).get(URL).status_code, 200)
        self.assertEqual(self.client.post(URL, self.donnees(), format='json').status_code, 403)
        url_b = f'{URL}{self.veh_b.pk}/'
        c = self.comme(self.tr_a)
        self.assertEqual(c.patch(url_b, {'disponible': False}, format='json').status_code, 403)
        self.assertEqual(c.delete(url_b).status_code, 403)
        self.assertEqual(self.comme(self.admin).delete(url_b).status_code, 204)

    def test_filtres(self):
        c = self.comme(self.tr_a)
        self.assertEqual(c.get(URL, {'entreprise': self.ent_tr_a.pk}).data['count'], 1)
        self.assertEqual(c.get(URL, {'search': '102'}).data['count'], 1)


class EntrepriseAPITests(APIBase):
    def test_lecture_seule_sans_utilisateur(self):
        c = self.comme(self.ch_a)
        r = c.get('/api/entreprises/', {'type_entreprise': 'transporteur'})
        self.assertEqual(r.data['count'], 2)
        self.assertNotIn('utilisateur', r.data['results'][0])
        self.assertEqual(c.post('/api/entreprises/', {}).status_code, 405)
