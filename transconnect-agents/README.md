# Agents A2A — TransConnect

## Installation et lancement
Django doit tourner (port 8000), voir `../dossier de travail1/README.md`.

```bash
uv sync
cp .env.example .env
```
1. Obtenir un jeton : `POST http://127.0.0.1:8000/api/auth/jwt/` avec `{"username": "sfaxexpress", "password": "..."}` ; copier `refresh` dans `.env` (valable 1 jour).
2. Renseigner `AGENT_CLE` avec une valeur longue et aléatoire.
3. Vérifier : `uv run python test_connexion.py`.

Terminal 1 : `uv run python agent_transporteur.py` (port 9101).

Terminal 2, second transporteur (jeton du compte `sahellog`) :
```bash
AGENT_NOM="Sahel Logistique" AGENT_PORT=9102 AGENT_TARIF_KG=0.08 TRANSCONNECT_REFRESH_TOKEN=<jeton> uv run python agent_transporteur.py
```
```powershell
$env:AGENT_NOM="Sahel Logistique"; $env:AGENT_PORT="9102"; $env:AGENT_TARIF_KG="0.08"
$env:TRANSCONNECT_REFRESH_TOKEN="<jeton>"; uv run python agent_transporteur.py
```
Terminal 3 (publiez d’abord une expédition neuve par l’API ou l’admin : celles de démonstration ont déjà des offres) :
```bash
uv run python agent_chargeur.py <référence> --budget 900
uv run python agent_chargeur_multi.py <référence> --budget 900 --agents http://127.0.0.1:9101 http://127.0.0.1:9102
```
Message brut : `curl -X POST http://127.0.0.1:9101/a2a -H "Content-Type: application/json" -H "A2A-Version: 1.0" -H "Authorization: Bearer <clé>" --data @demande.json`

## Test de bout en bout
`uv run python test_e2e.py` (après `uv sync` dans les deux dossiers). Il utilise une base temporaire.

## Réponses, partie 1
1. L'agent ne reçoit qu'un jeton refresh, limité dans le temps ; jamais le mot de passe.
2. Les tâches et devis sont en mémoire : après redémarrage, répondre donne « Task … not found » (observé).
3. `lire_reference` ; le protocole A2A ne change pas.
4. `failed` (observé) : « TransConnect est injoignable ».

## Réponses, partie 2
1. La carte sert à découvrir l'agent, y compris la façon de s'authentifier.
2. Non, la clé partagée n'identifie pas le chargeur. Il faudrait une clé (ou un jeton OAuth) par partenaire et lier chaque tâche à cet identifiant.
3. Le middleware refuse la requête avant toute création de tâche ou lecture du message par le SDK.

Limite connue : tout détenteur de la clé qui connaît l'identifiant d'une tâche peut y répondre.
