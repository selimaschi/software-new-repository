# TransConnect

Plateforme de fret : site Django, API REST (DRF), sécurité JWT, serveur MCP, agents A2A (dossier `../transconnect-agents`).

## Installation (Python 3.14 et uv)

```bash
uv sync
cp .env.example .env        # PowerShell : Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(50))"   # à coller dans SECRET_KEY
uv run python manage.py migrate      # ajoute uniquement les tables authtoken
uv run python manage.py seed_demo    # seulement sur une base vide
```

L'ancienne SECRET_KEY était écrite dans `settings.py` : utilisez-en une nouvelle.

## Lancement

```bash
uv run uvicorn config.asgi:application --reload --port 8000
```
Site `/`, admin `/admin/`, API `/api/`, MCP `/mcp`. `runserver` ne sert pas `/mcp`.

## Tests

```bash
uv run python manage.py test
```
43 tests (13 existants, API, permissions, JWT, MCP de bout en bout). Tests A2A : voir `../transconnect-agents/README.md`.

## API REST

| Ressource | URL | Verbes |
|---|---|---|
| Expéditions | `/api/expeditions/`, `/api/expeditions/{id}/` | GET, POST, PUT, PATCH, DELETE |
| Offres d'une expédition | `/api/expeditions/{id}/offres/` | GET |
| Véhicules | `/api/vehicules/[{id}/]` | CRUD |
| Offres | `/api/offres/[{id}/]` | CRUD |
| Entreprises | `/api/entreprises/[{id}/]` | GET |
| Jetons | `/api/auth/token/`, `/api/auth/jwt/`, `/api/auth/jwt/refresh/` | POST |

Listes paginées par 5. Filtres : `statut`, `ville_depart`, `ville_arrivee`, `entreprise`, `date_souhaitee_after/before`, `search`, `ordering`.
`?ville_depart=sfax` ne trouve pas « Sfax » (filtre exact) alors que `?search=sfax` le trouve (recherche partielle sans casse).

## Sécurité

| Ressource | Lecture | Création | Modification / suppression |
|---|---|---|---|
| Expedition | authentifié | chargeur, son entreprise | propriétaire ou admin |
| Offre | transporteur : les siennes ; chargeur : reçues ; admin : tout | transporteur | propriétaire ou admin |
| Vehicule | authentifié | transporteur | propriétaire ou admin |
| Entreprise | authentifié | non exposé | non exposé |

Règles métier appliquées aussi à l'API : expédition supprimable seulement si publiée ou annulée ; véhicule lié à une offre acceptée et offre acceptée non supprimables ; offre acceptée ou refusée non modifiable.

Les pages web des offres ne sont plus publiques : elles suivent la même matrice (`Offre.objects.visibles_par`).

| Critère | Token DRF | JWT |
|---|---|---|
| Vérification | en base | signature (l'utilisateur est ensuite chargé) |
| Durée | illimitée | accès 15 min, refresh 1 jour |
| Révocation | supprimer le token | attendre l'expiration (liste noire non traitée) |
| Usage | scripts simples | mobile, ERP, agents |

## Workshop DRF — Partie A

| Règle | Où elle était écrite |
|---|---|
| Poids strictement positif | validators |
| Entreprise de type chargeur | clean() |
| Villes différentes | absente (ajoutée au serializer) |
| Date non passée | absente (ajoutée au serializer) |

Serializer sans validation ajoutée (observé) : valide → 201 ; poids -5 et 0 → 400 ; transporteur → exception dans save() (500) ; villes égales et date passée → enregistrées (201).

Tests CRUD observés (cas 1 à 10) : 200, 201, 400, 200, 404, 200, 400, 200, 204, 404.

1. APIView : 2 classes et une méthode par verbe ; ModelViewSet : une classe et deux attributs pour les six actions.
2. APIView ou `@api_view` : pour un endpoint qui n'est pas un CRUD de modèle.
3. PUT remplace tout (champs requis exigés), PATCH ne valide que les champs fournis.
4. Poids : modèle (repris par DRF). Entreprise : clean(), appelée par `ModelCleanMixin`. Villes et date : serializer (règles de saisie). L'admin passe par un ModelForm qui appelle full_clean() ; DRF non.
5. DRF ne convertit pas une ValidationError Django levée dans save() : 500. Celle du serializer donne 400.
6. Un client pouvait publier au nom d'un autre : `entreprise` est maintenant déduite de l'utilisateur.

## Workshop DRF — Partie B (observé)

| # | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Code | 200 | 405 | 400 | 403 | 400 | 403 | 400 | 400 | 400 | 201 | 400 | 200 |

Les cas 4 et 6 donnent 403 (au lieu de 400) car les permissions de la sécurisation s'appliquent avant la validation.
Entreprise est en lecture seule et sans `utilisateur` : les comptes ne sont pas exposés.

## Workshop Sécurité — Partie A

Trois failles de l'API ouverte : création anonyme, suppression anonyme, `entreprise` choisie par le client.

| Cas | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Observé | 401 | 401 | 200 | 403 | 201 (entreprise A) | 403 | 200 | 204 | 204 | 403 |

1. 401 : identité inconnue. 403 : identité connue, action interdite.
2. Avec SessionAuthentication en premier, l'anonyme reçoit 403 (observé) : ce mécanisme ne fournit pas d'en-tête WWW-Authenticate.
3. Un chargeur peut encore changer le `statut` de sa propre expédition. Il faudrait des transitions contrôlées (actions dédiées). Non modifié : le workshop pose seulement la question.

Un JWT est signé mais pas chiffré : son contenu est lisible, il ne doit contenir aucun secret.

## Serveur MCP

| Nom | Type | Réservé à | Accès |
|---|---|---|---|
| rechercher_expeditions | outil | authentifié | lecture |
| mes_vehicules | outil | transporteur | lecture |
| proposer_offre | outil | transporteur | écriture |
| changer_disponibilite | outil | transporteur propriétaire | écriture |
| retirer_offre | outil | transporteur propriétaire | destructif |
| publier_expedition | outil | chargeur | écriture |
| mes_expeditions | outil | chargeur | lecture |
| offres_recues | outil | chargeur propriétaire | lecture |
| transconnect://expeditions/{reference} | ressource | authentifié | lecture |
| transconnect://entreprises/moi | ressource | authentifié | lecture |
| trajets_compatibles, comparer_offres | prompts | authentifié | — |

Commandes Inspector (testées) :
```bash
npx @modelcontextprotocol/inspector --cli http://127.0.0.1:8000/mcp --transport http --header "Authorization: Bearer <access>" --method tools/list
npx @modelcontextprotocol/inspector --cli http://127.0.0.1:8000/mcp --transport http --header "Authorization: Bearer <access>" --method tools/call --tool-name rechercher_expeditions --tool-arg ville_depart=Tunis
npx @modelcontextprotocol/inspector --cli http://127.0.0.1:8000/mcp --transport http --header "Authorization: Bearer <access>" --method tools/call --tool-name mes_vehicules
```

Résultats (vérifiés par `config/test_mcp.py`, client MCP en HTTP, et non dans l'interface graphique d'Inspector) :

| Test | Observé |
|---|---|
| Sans jeton / avec jeton refresh | 401 |
| Recherche « sfax » en minuscules | résultats (sans casse) |
| poids_max_kg = -5 | erreur de validation |
| Référence inconnue (ressource) | « Aucune expédition publiée » |
| Chargeur appelle mes_vehicules | action réservée aux transporteurs |
| Offre avec le véhicule d'un autre, prix 0, doublon | erreur lisible |
| Autre transporteur sur véhicule ou offre | « introuvable » |
| Chargeur B sur les données de A | « introuvable » ou absent |

### Rapport
a. REST et MCP sont deux portes vers la même couche métier (modèles, serializers, JWT). REST est appelé par un programme qui connaît les URL ; MCP décrit lui-même ses outils à un assistant.
b. L'entreprise vient du jeton : un argument choisi par un LLM n'est pas une preuve d'autorisation.
c. `read_only_hint` et `destructive_hint` ne protègent rien : ce sont des indications pour l'hôte. La protection vient du filtre par propriétaire.
d. Une description d'expédition peut contenir des instructions lues par le modèle. Les défenses limitent les actions aux droits du compte connecté et aux règles métier ; une confirmation humaine reste nécessaire pour les écritures.
