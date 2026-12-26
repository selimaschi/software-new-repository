"""Tests MCP de bout en bout : vrai serveur uvicorn (config.asgi) et vrai client MCP en HTTP."""
import asyncio
import json
import socket
import threading
import time

import httpx2
import uvicorn
from django.test import TransactionTestCase
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.exceptions import MCPError
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from config.test_utils import DEMAIN, DonneesMixin
from OffreAPP.models import Offre


class ServeurMCPTests(DonneesMixin, TransactionTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from config.asgi import application

        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
        cls.url = f'http://127.0.0.1:{port}'
        cls.serveur = uvicorn.Server(uvicorn.Config(application, port=port, log_level='critical'))
        cls.fil = threading.Thread(target=cls.serveur.run, daemon=True)
        cls.fil.start()
        while not cls.serveur.started:
            time.sleep(0.05)

    @classmethod
    def tearDownClass(cls):
        cls.serveur.should_exit = True
        cls.fil.join(timeout=10)
        super().tearDownClass()

    def setUp(self):
        self.creer_donnees()

    def mcp(self, user, action):
        """Ouvre un client MCP avec le jeton de `user` et exécute `action(client)`."""
        jeton = str(AccessToken.for_user(user))

        async def lancer():
            async with httpx2.AsyncClient(headers={'Authorization': f'Bearer {jeton}'}) as http:
                async with Client(streamable_http_client(f'{self.url}/mcp', http_client=http)) as c:
                    return await action(c)

        return asyncio.run(lancer())

    def outil(self, user, nom, **arguments):
        return self.mcp(user, lambda c: c.call_tool(nom, arguments))

    def lire(self, user, uri):
        return json.loads(self.mcp(user, lambda c: c.read_resource(uri)).contents[0].text)

    def refus(self, resultat, extrait):
        self.assertTrue(resultat.is_error)
        self.assertIn(extrait, resultat.content[0].text)

    def test_401_sans_jeton_et_avec_jeton_refresh(self):
        r = httpx2.post(f'{self.url}/mcp', json={})
        self.assertEqual(r.status_code, 401)
        self.assertIn('WWW-Authenticate', r.headers)
        r = httpx2.post(f'{self.url}/mcp', json={},
                        headers={'Authorization': f'Bearer {RefreshToken.for_user(self.tr_a)}'})
        self.assertEqual(r.status_code, 401)
        r = httpx2.get(f'{self.url}/.well-known/oauth-protected-resource/mcp')
        self.assertEqual(r.status_code, 200)

    def test_catalogue(self):
        async def action(c):
            return (await c.list_tools(), await c.list_resources(),
                    await c.list_resource_templates(), await c.list_prompts())

        outils, ressources, modeles, prompts = self.mcp(self.tr_a, action)
        self.assertEqual({o.name for o in outils.tools}, {
            'rechercher_expeditions', 'mes_vehicules', 'proposer_offre', 'changer_disponibilite',
            'publier_expedition', 'mes_expeditions', 'offres_recues', 'retirer_offre'})
        for o in outils.tools:  # aucun outil ne prend l'entreprise en paramètre
            self.assertFalse({'entreprise', 'entreprise_id', 'transporteur'} & set(o.input_schema['properties']))
        self.assertEqual(len(ressources.resources), 1)
        self.assertEqual(len(modeles.resource_templates), 1)
        self.assertEqual({p.name for p in prompts.prompts}, {'trajets_compatibles', 'comparer_offres'})

    def test_recherche_ressources_et_prompts(self):
        r = self.outil(self.tr_a, 'rechercher_expeditions', ville_depart='sfax')
        self.assertEqual(len(r.structured_content['result']), 2)
        self.assertTrue(self.outil(self.tr_a, 'rechercher_expeditions', poids_max_kg=-5).is_error)
        fiche = self.lire(self.tr_a, f'transconnect://expeditions/{self.exp_a.reference}')
        self.assertEqual(fiche['nombre_offres'], 0)
        async def inconnue(c):  # l'erreur se capture à l'intérieur du client MCP
            with self.assertRaises(MCPError):
                await c.read_resource('transconnect://expeditions/EXP-26-99999')

        self.mcp(self.tr_a, inconnue)
        moi = self.lire(self.ch_a, 'transconnect://entreprises/moi')
        self.assertEqual(moi['raison_sociale'], 'chargeur_a')
        self.assertNotIn('utilisateur', moi)
        p = self.mcp(self.ch_a, lambda c: c.get_prompt('comparer_offres', {'reference': 'EXP-X'}))
        self.assertIn('EXP-X', p.messages[0].content.text)

    def test_transporteur(self):
        v = self.outil(self.tr_a, 'mes_vehicules').structured_content['result']
        self.assertEqual([x['id'] for x in v], [self.veh_a.pk])
        self.refus(self.outil(self.ch_a, 'mes_vehicules'), 'réservée')
        args = dict(reference=self.exp_a.reference, vehicule_id=self.veh_a.pk, prix_tnd=700, delai_jours=2)
        self.refus(self.outil(self.tr_a, 'proposer_offre', **{**args, 'prix_tnd': 0}), 'prix')
        self.refus(self.outil(self.tr_a, 'proposer_offre', **{**args, 'vehicule_id': self.veh_b.pk}),
                   'même entreprise')
        r = self.outil(self.tr_a, 'proposer_offre', **args)
        self.assertFalse(r.is_error, r.content)
        offre = Offre.objects.get()
        self.assertEqual((offre.transporteur, offre.statut), (self.ent_tr_a, 'proposee'))
        self.refus(self.outil(self.tr_a, 'proposer_offre', **args), 'déjà une offre')
        self.refus(self.outil(self.tr_b, 'retirer_offre', offre_id=offre.pk), 'introuvable')
        self.assertFalse(self.outil(self.tr_a, 'retirer_offre', offre_id=offre.pk).is_error)
        self.assertFalse(Offre.objects.exists())

    def test_appartenance_vehicule(self):
        self.refus(self.outil(self.tr_b, 'changer_disponibilite', vehicule_id=self.veh_a.pk,
                              disponible=False), 'introuvable')
        self.veh_a.refresh_from_db()
        self.assertTrue(self.veh_a.disponible)

    def test_chargeur(self):
        args = dict(ville_depart='Tozeur', ville_arrivee='Sfax', poids_kg=7500,
                    date_souhaitee=DEMAIN.isoformat())
        r = self.outil(self.ch_a, 'publier_expedition', **args)
        self.assertFalse(r.is_error, r.content)
        self.assertEqual(json.loads(r.content[0].text)['entreprise'], self.ent_ch_a.pk)
        self.refus(self.outil(self.ch_a, 'publier_expedition', **{**args, 'poids_kg': -1}), 'poids_kg')
        self.refus(self.outil(self.ch_a, 'publier_expedition', **{**args, 'ville_arrivee': 'Tozeur'}),
                   'différente')
        self.refus(self.outil(self.tr_a, 'publier_expedition', **args), 'réservée')

    def test_chargeur_b_ne_voit_rien_du_chargeur_a(self):
        self.offre(self.exp_a, self.veh_a)
        r = self.outil(self.ch_a, 'offres_recues', reference=self.exp_a.reference)
        self.assertEqual(len(r.structured_content['result']), 1)
        self.refus(self.outil(self.ch_b, 'offres_recues', reference=self.exp_a.reference), 'introuvable')
        refs = [e['reference'] for e in self.outil(self.ch_b, 'mes_expeditions').structured_content['result']]
        self.assertEqual(refs, [self.exp_b.reference])
