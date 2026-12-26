# Exigences des workshops

## Validées (exécutées dans l'environnement de réalisation : Linux, Python 3.14, mcp 2.4.1, a2a-sdk 1.4.1)
- API A et B : serializers, ModelCleanMixin, APIView (conservées, non routées), ViewSets, router, filtres, recherche, tri, pagination, action offres.
- Sécurité : Basic, Session, Token, JWT, permissions, get_queryset, perform_create, expiration, renouvellement, falsification.
- MCP : aiguillage ASGI, JWT, outils, ressources, prompts, correction de changer_disponibilite, mini-projet chargeur et retirer_offre.
- A2A : carte, compétence, exécuteur, les cinq scénarios, clé Bearer, contrôle du devis, appel d'offres multiple.
- 43 tests Django et le test de bout en bout des agents.

## Non validées
- Branches, commits et tags Git : l'archive reçue ne contient pas de dépôt.
- Captures d'écran : remplacées par les sorties texte du dossier `captures/`.
- Tests dans l'interface graphique d'Inspector : faits par client automatisé et trois commandes `--cli`.
- Windows / PowerShell et Python 3.13 : non testés.
- Validation et fusion par l'enseignant.

## Facultatif, non réalisé
accepter_offre, LLM réel (Claude, Ollama), comparaison Legacy/Modern, stockage des tâches en base, liaison HTTP+JSON, annuaire d'agents.

## Points restants à connaître
- Un chargeur peut modifier le statut de sa propre expédition (question 3 de la sécurité).
- Les pages web des expéditions, véhicules et entreprises restent publiques comme avant.
- Les pages web n'interdisent pas une date passée ni des villes identiques (règles ajoutées à l'API et au MCP).
- En formulaire (et non en JSON), l'API lit un booléen absent comme `False` : envoyer `disponible` explicitement.
- Le modèle existant limite la création à 100 utilisateurs par an (compteur à deux chiffres).
