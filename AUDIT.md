# Audit initial (avant toute modification)

Référence mesurée : Django 5.2, 13 tests existants réussis, aucune migration en attente.

| Fonctionnalité | État initial | Exigence des workshops | Action |
|---|---|---|---|
| Modèles Django | Complets (Utilisateur, Entreprise, Vehicule, Expedition, Offre), règles dans validators/clean()/save() | Réutiliser | Aucun changement de schéma |
| Serializers | Absents | 4 serializers + ModelCleanMixin | Créer |
| API REST | Absente (DRF non installé) | 4 ressources, APIView puis ModelViewSet, router | Créer |
| CRUD | Vues web FBV et CBV uniquement | CRUD API, Entreprise en lecture seule | Créer |
| Filtres / recherche / tri | Absents | django-filter, Search, Ordering | Créer |
| Pagination | Absente | PageNumberPagination, taille 5 | Créer |
| Authentification | Session (site web) | Basic, Session, Token, JWT | Ajouter pour l'API |
| Permissions | Mixins/décorateurs web par type d'entreprise et propriétaire | IsChargeur, IsTransporteur, IsOwnerEntrepriseOrAdmin, matrice | Créer |
| JWT | Absent | SimpleJWT, access 15 min, refresh 1 jour | Créer |
| Serveur MCP | Absent | /mcp dans asgi.py, outils, ressources, prompts, JWT | Créer |
| Agents A2A | Absents | Projet séparé, Transporteur, Chargeur, sécurisation, appel d'offres | Créer |
| Tests | 13 (EntrepriseApp) ; les 3 autres applications vides | API, sécurité, MCP, A2A | Ajouter |
| Documentation | README.md vide | README complet, réponses aux questions | Rédiger |

## Problèmes trouvés dans le projet initial
1. SECRET_KEY écrite dans settings.py, DEBUG=True en dur.
2. `templates/admin/health_check.html` absent : la page admin « health-check » plante.
3. `.gitignore` ne couvre ni `.env` ni la base SQLite.
4. Les pages web des offres sont publiques : un visiteur voit les prix de tous les transporteurs.
5. Aucune interdiction de date passée ni de villes identiques (règles demandées seulement pour l'API).

## Contradictions entre projet et workshops (le projet fait foi)
- Noms : EntrepriseApp, ExpeditionAPP, VehiculeAPP, OffreAPP (et non EntreprisesApp, etc.).
- Champ du gérant : `utilisateur` (et non `gerant`).
- Rôle administrateur : valeur `admin` (le PDF sécurité écrit aussi `administrateur`).
- Prix : 2 décimales (le PDF en évoque 3 mais demande de ne pas modifier le champ).
- Routes JWT : `/api/auth/jwt/` (les PDF MCP/A2A écrivent `/api/token/`).
- MCP `proposer_offre` passe `transporteur` dans les données, alors que la sécurité le met en lecture seule : il faut le transmettre côté serveur.
- Comptes de démonstration : sfaxexpress / sahellog / carthage (et non sahel / capbon).

## Plan
1. API : config/serializer_mixins.py, config/urls.py, {app}/serializers.py et api_views.py.
2. Sécurité : config/permissions.py, settings.py, .env.
3. MCP : config/mcp.py, mcp_auth.py, mcp_utils.py, asgi.py, mcp_tools.py.
4. A2A : dossier voisin transconnect-agents/.
5. Tests, documentation, archive.
