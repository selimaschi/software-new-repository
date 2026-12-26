"""Agent A2A d'une entreprise de transport inscrite sur TransConnect.

Il reçoit des demandes de devis d'agents chargeurs (A2A), étudie l'expédition et la
flotte de l'entreprise grâce au serveur MCP, puis dépose l'offre après accord.

Lancement : uv run python agent_transporteur.py
"""
import hmac
import json
import logging
import os
import re

import httpx2
import uvicorn
from a2a.helpers import get_data_parts, new_data_part, new_task_from_user_message, new_text_part
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
from a2a.types import (
    AgentCapabilities,
    AgentCard,
    AgentInterface,
    AgentSkill,
    HTTPAuthSecurityScheme,
    SecurityRequirement,
    SecurityScheme,
    StringList,
)
from mcp.shared.exceptions import MCPError
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from transconnect import connexion_mcp  # charge aussi le fichier .env

NOM = os.environ.get("AGENT_NOM", "Sfax Transport Express")
PORT = int(os.environ.get("AGENT_PORT", "9101"))
URL = f"http://127.0.0.1:{PORT}"
TARIF_FIXE_TND = float(os.environ.get("AGENT_TARIF_FIXE", "80"))  # prise en charge
TARIF_KG_TND = float(os.environ.get("AGENT_TARIF_KG", "0.09"))  # par kilogramme
DELAI_JOURS = 2
CLE_AGENT = os.environ["AGENT_CLE"]  # clé remise aux chargeurs partenaires

CARTE = AgentCard(
    name=f"Agent {NOM}",
    description=f"Agent de l'entreprise {NOM} (TransConnect) : établit des devis de "
    "transport et dépose les offres acceptées.",
    version="1.0.0",
    supported_interfaces=[
        AgentInterface(protocol_binding="JSONRPC", protocol_version="1.0", url=f"{URL}/a2a"),
    ],
    capabilities=AgentCapabilities(streaming=True),
    security_schemes={
        "cle_agent": SecurityScheme(
            http_auth_security_scheme=HTTPAuthSecurityScheme(
                scheme="bearer",
                description="Clé remise par le transporteur à ses partenaires.",
            )
        )
    },
    security_requirements=[SecurityRequirement(schemes={"cle_agent": StringList()})],
    default_input_modes=["application/json", "text/plain"],
    default_output_modes=["application/json", "text/plain"],
    skills=[
        AgentSkill(
            id="devis_transport",
            name="Devis de transport",
            description='Étudie une expédition publiée sur TransConnect ({"reference": ...}), '
            "propose un devis, puis dépose l'offre si le chargeur l'accepte.",
            tags=["transport", "devis", "transconnect"],
            examples=['{"reference": "EXP-26-00001"}'],
        ),
    ],
)


def lire_reference(context: RequestContext) -> str | None:
    """Référence d'expédition : partie données {"reference": ...} ou texte libre."""
    motif = r"EXP-\d{2}-\d{5}"
    for donnees in get_data_parts(context.message.parts):
        if isinstance(donnees, dict) and "reference" in donnees:
            reference = str(donnees["reference"])
            # Donnée d'un autre agent : on la valide avant de l'insérer dans une URI
            return reference if re.fullmatch(motif, reference) else None
    trouve = re.search(motif, context.get_user_input())
    return trouve.group() if trouve else None


def calculer_devis(expedition: dict, vehicules: list[dict]) -> dict | None:
    """Règle commerciale : le plus petit véhicule disponible qui convient."""
    poids = float(expedition["poids_kg"])
    adaptes = [v for v in vehicules if v["disponible"] and float(v["capacite_kg"]) >= poids]
    if not adaptes:
        return None
    vehicule = min(adaptes, key=lambda v: float(v["capacite_kg"]))
    return {
        "reference": expedition["reference"],
        "trajet": f"{expedition['ville_depart']} → {expedition['ville_arrivee']}",
        "vehicule_id": vehicule["id"],
        "immatriculation": vehicule["immatriculation"],
        "prix_tnd": round(TARIF_FIXE_TND + TARIF_KG_TND * poids, 2),
        "delai_jours": DELAI_JOURS,
    }


class TransporteurExecutor(AgentExecutor):
    def __init__(self) -> None:
        self.devis_en_attente: dict[str, dict] = {}  # tâche -> devis proposé

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        try:
            await self.traiter(context, event_queue)
        except Exception as erreur:  # une tâche doit toujours atteindre un état final
            logging.exception("Échec de la tâche %s", context.task_id)
            injoignable = isinstance(erreur, httpx2.HTTPError)
            texte = (
                "TransConnect est injoignable ou refuse le jeton, réessayez plus tard."
                if injoignable
                else "Erreur interne de l'agent."
            )
            tache = TaskUpdater(event_queue, context.task_id, context.context_id)
            await tache.failed(tache.new_agent_message(parts=[new_text_part(texte)]))

    async def traiter(self, context: RequestContext, event_queue: EventQueue) -> None:
        if context.current_task is None:
            await event_queue.enqueue_event(new_task_from_user_message(context.message))
        tache = TaskUpdater(event_queue, context.task_id, context.context_id)

        def message(texte, donnees=None):
            parts = [new_text_part(texte)] + ([new_data_part(donnees)] if donnees else [])
            return tache.new_agent_message(parts=parts)

        # Deuxième tour : la réponse du chargeur au devis
        devis = self.devis_en_attente.pop(context.task_id, None)
        if devis is not None:
            if context.get_user_input().strip().lower() not in ("oui", "accepte"):
                await tache.cancel(message("Devis refusé : aucune offre déposée."))
                return
            await tache.start_work(message("Dépôt de l'offre sur TransConnect..."))
            async with connexion_mcp() as mcp:
                resultat = await mcp.call_tool(
                    "proposer_offre",
                    {c: devis[c] for c in ("reference", "vehicule_id", "prix_tnd", "delai_jours")},
                )
            if resultat.is_error:
                await tache.failed(message(resultat.content[0].text))
                return
            offre = json.loads(resultat.content[0].text)
            await tache.add_artifact([new_data_part(offre)], name="offre")
            await tache.complete(message(f"Offre déposée sur TransConnect pour {devis['reference']}."))
            return

        # Premier tour : étude de la demande
        reference = lire_reference(context)
        if reference is None:
            await tache.reject(
                message('Indiquez une référence d\'expédition, ex. {"reference": "EXP-26-00001"}.')
            )
            return
        await tache.start_work(message(f"Étude de l'expédition {reference}..."))
        fiche = refus = None
        async with connexion_mcp() as mcp:
            try:
                fiche = await mcp.read_resource(f"transconnect://expeditions/{reference}")
                vehicules = (await mcp.call_tool("mes_vehicules", {})).structured_content["result"]
            except MCPError as erreur:  # expédition inconnue ou non publiée
                refus = str(erreur)
        if refus:
            await tache.reject(message(refus))
            return
        expedition = json.loads(fiche.contents[0].text)
        devis = calculer_devis(expedition, vehicules)
        if devis is None:
            await tache.reject(message(f"Aucun véhicule disponible pour {expedition['poids_kg']} kg."))
            return
        self.devis_en_attente[context.task_id] = devis
        await tache.requires_input(
            message(
                f"Devis {NOM} : {devis['prix_tnd']} TND, livraison en {devis['delai_jours']} jours "
                f"({devis['immatriculation']}). Acceptez-vous ? (oui/non)",
                devis,
            )
        )

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        self.devis_en_attente.pop(context.task_id, None)
        await TaskUpdater(event_queue, context.task_id, context.context_id).cancel()


class VerifierCle(BaseHTTPMiddleware):
    """La carte reste publique ; le point d'accès /a2a exige la clé."""

    async def dispatch(self, request, call_next):
        if request.url.path.startswith("/a2a"):
            recu = request.headers.get("authorization", "")
            if not hmac.compare_digest(recu.encode(), f"Bearer {CLE_AGENT}".encode()):
                return JSONResponse({"detail": "Clé d'agent absente ou invalide."}, status_code=401)
        return await call_next(request)


gestionnaire = DefaultRequestHandler(
    agent_executor=TransporteurExecutor(),
    task_store=InMemoryTaskStore(),
    agent_card=CARTE,
)
app = Starlette(
    routes=[
        *create_agent_card_routes(CARTE),
        *create_jsonrpc_routes(gestionnaire, rpc_url="/a2a"),
    ],
    middleware=[Middleware(VerifierCle)],
)

if __name__ == "__main__":
    if not CLE_AGENT:
        raise SystemExit("AGENT_CLE est vide.")
    uvicorn.run(app, host="127.0.0.1", port=PORT)
