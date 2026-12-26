"""Agent Chargeur qui lance un appel d'offres auprès de plusieurs transporteurs.

uv run python agent_chargeur_multi.py EXP-26-00008 --budget 900 \
    --agents http://127.0.0.1:9101 http://127.0.0.1:9102
"""
import argparse
import asyncio

from a2a.helpers import get_message_text, new_data_message
from a2a.types import Role, TaskState

from agent_chargeur import ouvrir_client, reponse, suivre, verifier_devis


async def demander_devis(url: str, reference: str) -> dict:
    """Premier tour : la tâche reste en input-required si un devis est proposé."""
    offre = {"url": url, "nom": url, "client": None, "statut": None, "devis": None, "motif": None}
    try:
        carte, offre["client"] = await ouvrir_client(url)
        offre["nom"] = carte.name
        offre["statut"] = statut = await suivre(
            offre["client"],
            new_data_message({"reference": reference}, role=Role.ROLE_USER),
            silencieux=True,
        )
        if statut.status.state == TaskState.TASK_STATE_INPUT_REQUIRED:
            offre["devis"] = verifier_devis(statut, reference)
        else:
            offre["motif"] = get_message_text(statut.status.message)
    except Exception as erreur:  # un agent défaillant ne doit pas bloquer les autres
        offre["motif"] = str(erreur)
    return offre


async def repondre(offre: dict, decision: str) -> str:
    """Second tour, dans la même tâche. Renvoie l'état final."""
    try:
        statut = await suivre(offre["client"], reponse(offre["statut"], decision), silencieux=True)
        return TaskState.Name(statut.status.state)
    except Exception as erreur:
        return f"erreur ({erreur})"


async def main(reference: str, budget: float, urls: list[str]) -> None:
    offres = await asyncio.gather(*(demander_devis(url, reference) for url in urls))
    try:
        print(f"Appel d'offres pour {reference} (budget {budget} TND) :")
        for o in offres:
            if o["devis"]:
                print(f"  {o['nom']} : {o['devis']['prix_tnd']} TND en {int(o['devis']['delai_jours'])} jours")
            else:
                print(f"  {o['nom']} : écarté ({o['motif']})")

        eligibles = [o for o in offres if o["devis"] and o["devis"]["prix_tnd"] <= budget]
        retenu = min(eligibles, key=lambda o: o["devis"]["prix_tnd"], default=None)

        retenu_ok = False
        # Les refus d'abord, puis l'acceptation
        for o in sorted(offres, key=lambda o: o is retenu):
            statut = o["statut"]
            if statut is None:
                continue
            if statut.status.state != TaskState.TASK_STATE_INPUT_REQUIRED:
                print(f"  {o['nom']} : {TaskState.Name(statut.status.state)}")
                continue
            decision = "oui" if o is retenu else "non"
            etat = await repondre(o, decision)
            retenu_ok = retenu_ok or (o is retenu and etat == "TASK_STATE_COMPLETED")
            print(f"  {o['nom']} → {decision} : {etat}")

        if retenu is None:
            print("Résultat : aucun transporteur dans le budget")
        elif retenu_ok:
            print(f"Retenu : {retenu['nom']}")
        else:
            print(f"Résultat : le dépôt de l'offre par {retenu['nom']} a échoué")
    finally:
        for o in offres:
            if o["client"]:
                await o["client"].close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Appel d'offres A2A TransConnect")
    parser.add_argument("reference")
    parser.add_argument("--budget", type=float, required=True)
    parser.add_argument("--agents", nargs="+", required=True)
    args = parser.parse_args()
    asyncio.run(main(args.reference, args.budget, args.agents))
