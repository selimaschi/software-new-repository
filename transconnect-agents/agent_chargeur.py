"""Agent d'un chargeur : demande un devis à un agent transporteur (client A2A).

Lancement :
    uv run python agent_chargeur.py EXP-26-00001 --budget 300
    uv run python agent_chargeur.py EXP-26-00001 --budget 300 --agent http://127.0.0.1:9102
"""
import argparse
import asyncio
import math
import os

import httpx
from a2a.client import A2ACardResolver, ClientConfig, create_client
from a2a.helpers import get_data_parts, get_message_text, new_data_message, new_text_message
from a2a.types import Role, SendMessageRequest, TaskState
from dotenv import load_dotenv

load_dotenv()


def afficher(evenement) -> None:
    """Affiche un événement du flux : tâche, changement d'état ou artefact."""
    if evenement.HasField("task"):
        print(f"  tâche {evenement.task.id[:8]} créée : {TaskState.Name(evenement.task.status.state)}")
    elif evenement.HasField("status_update"):
        statut = evenement.status_update.status
        print(f"  {TaskState.Name(statut.state):28} {get_message_text(statut.message, delimiter=' ')}")
    elif evenement.HasField("artifact_update"):
        artefact = evenement.artifact_update.artifact
        print(f"  artefact « {artefact.name} » : {get_data_parts(artefact.parts)[0]}")


async def suivre(client, message, silencieux=False):
    """Envoie un message en streaming ; renvoie le dernier statut reçu."""
    dernier = None
    async for evenement in client.send_message(SendMessageRequest(message=message)):
        if not silencieux:
            afficher(evenement)
        if evenement.HasField("status_update"):
            dernier = evenement.status_update
    return dernier


async def ouvrir_client(url_agent: str):
    """Découvre l'agent, vérifie sa compétence et ouvre un client authentifié."""
    async with httpx.AsyncClient() as http:
        carte = await A2ACardResolver(http, url_agent).get_agent_card()
    if "devis_transport" not in {c.id for c in carte.skills}:
        raise ValueError(f"{carte.name} ne propose pas de devis de transport.")
    http = httpx.AsyncClient(
        headers={"Authorization": f"Bearer {os.environ['AGENT_CLE']}"}, timeout=30
    )
    client = await create_client(carte, client_config=ClientConfig(streaming=True, httpx_client=http))
    return carte, client


def verifier_devis(statut, reference: str) -> dict:
    """Ne jamais faire confiance aveuglément aux données d'un autre agent."""
    donnees = get_data_parts(statut.status.message.parts)
    devis = donnees[0] if donnees else None
    prix = devis.get("prix_tnd") if isinstance(devis, dict) else None
    if (
        not isinstance(prix, (int, float))
        or isinstance(prix, bool)
        or not math.isfinite(prix)
        or prix <= 0
        or devis.get("reference") != reference
    ):
        raise ValueError(f"Devis incohérent : {devis}")
    return devis


def reponse(statut, decision: str):
    """Message de décision, envoyé dans la même tâche."""
    return new_text_message(
        decision, role=Role.ROLE_USER, task_id=statut.task_id, context_id=statut.context_id
    )


async def main(reference: str, budget: float, url_agent: str) -> None:
    carte, client = await ouvrir_client(url_agent)
    try:
        print(f"Agent contacté : {carte.name}")
        statut = await suivre(client, new_data_message({"reference": reference}, role=Role.ROLE_USER))
        if statut and statut.status.state == TaskState.TASK_STATE_INPUT_REQUIRED:
            try:
                devis = verifier_devis(statut, reference)
            except ValueError as erreur:
                await suivre(client, reponse(statut, "non"))
                raise SystemExit(f"{erreur} (reçu de {carte.name})")
            decision = "oui" if devis["prix_tnd"] <= budget else "non"
            print(f"Décision du chargeur ({devis['prix_tnd']} TND, budget {budget} TND) : {decision}")
            await suivre(client, reponse(statut, decision))
    finally:
        await client.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Agent chargeur TransConnect (client A2A)")
    parser.add_argument("reference")
    parser.add_argument("--budget", type=float, required=True, help="Budget maximal en TND")
    parser.add_argument("--agent", default="http://127.0.0.1:9101", help="Adresse de l'agent transporteur")
    args = parser.parse_args()
    asyncio.run(main(args.reference, args.budget, args.agent))
