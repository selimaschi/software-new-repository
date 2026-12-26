"""Test de bout en bout : Django (uvicorn) + MCP + deux agents transporteurs + chargeurs.

Utilise une base TEMPORAIRE : la base du projet n'est jamais touchée.
Lancement (les deux environnements doivent être installés avec « uv sync ») :
    uv run python test_e2e.py [--captures dossier]
"""
import os
import re
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from datetime import date, timedelta
from pathlib import Path

import httpx

AGENTS = Path(__file__).resolve().parent
DJANGO = AGENTS.parent / "dossier de travail1"
CAPTURES = Path(sys.argv[sys.argv.index("--captures") + 1]) if "--captures" in sys.argv else None
processus = []


def port_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def lancer(commande, dossier, env, url):
    p = subprocess.Popen(commande, cwd=dossier, env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    processus.append(p)
    for _ in range(200):
        try:
            httpx.get(url, timeout=1)
            return p
        except httpx.HTTPError:
            if p.poll() is not None:
                raise RuntimeError(f"Processus arrêté : {commande}")
            time.sleep(0.1)
    raise RuntimeError(f"Pas de réponse : {url}")


def verifier(condition, libelle):
    print(("OK    " if condition else "ÉCHEC ") + libelle)
    if not condition:
        raise AssertionError(libelle)


def main(tmp: str):
    port_dj, port_a, port_b = port_libre(), port_libre(), port_libre()
    url_dj = f"http://127.0.0.1:{port_dj}"
    url_a, url_b = f"http://127.0.0.1:{port_a}", f"http://127.0.0.1:{port_b}"
    cle = secrets.token_urlsafe(32)

    env_dj = {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT")}
    env_dj.update(DATABASE_PATH=f"{tmp}/e2e.sqlite3", SITE_URL=url_dj,
                  SECRET_KEY=secrets.token_urlsafe(50), DEBUG="True")
    if "DJANGO_PYTHON" in os.environ:
        python_dj = [os.environ["DJANGO_PYTHON"]]
    else:
        python_dj = ["uv", "run", "python"]
    for commande in (["migrate", "-v0"], ["seed_demo"]):
        subprocess.run([*python_dj, "manage.py", *commande], cwd=DJANGO, env=env_dj, check=True,
                       capture_output=True)
    django_cmd = [*python_dj, "-m", "uvicorn", "config.asgi:application", "--port", str(port_dj)]
    django = lancer(django_cmd, DJANGO, env_dj, url_dj + "/api/")

    def jetons(utilisateur):  # mot de passe des comptes créés par seed_demo
        r = httpx.post(f"{url_dj}/api/auth/jwt/",
                       json={"username": utilisateur, "password": "Passw0rd!2026"})
        r.raise_for_status()
        return r.json()

    chargeur = {"Authorization": f"Bearer {jetons('carthage')['access']}"}

    def expedition(poids=7500):
        r = httpx.post(f"{url_dj}/api/expeditions/", headers=chargeur, json={
            "ville_depart": "Tozeur", "ville_arrivee": "Sfax", "poids_kg": poids,
            "date_souhaitee": (date.today() + timedelta(days=15)).isoformat(),
            "description": "Dattes"})
        r.raise_for_status()
        return r.json()["reference"], r.json()["id"]

    def env_agent(nom, port, utilisateur, tarif, fixe="80"):
        return dict(os.environ, TRANSCONNECT_URL=url_dj, AGENT_CLE=cle, AGENT_NOM=nom,
                    AGENT_PORT=str(port), AGENT_TARIF_KG=tarif, AGENT_TARIF_FIXE=fixe,
                    TRANSCONNECT_REFRESH_TOKEN=jetons(utilisateur)["refresh"])

    env_a = env_agent("Sfax Transport Express", port_a, "sfaxexpress", "0.09")
    env_b = env_agent("Sahel Logistique", port_b, "sahellog", "0.08")
    carte = "/.well-known/agent-card.json"
    agent_cmd = [sys.executable, "agent_transporteur.py"]
    agent_a = lancer(agent_cmd, AGENTS, env_a, url_a + carte)
    lancer(agent_cmd, AGENTS, env_b, url_b + carte)
    env_chargeur = dict(os.environ, AGENT_CLE=cle)

    def executer(nom, script, *args, env=env_chargeur):
        r = subprocess.run([sys.executable, script, *args], cwd=AGENTS, env=env,
                           capture_output=True, text=True, timeout=90)
        sortie = r.stdout + r.stderr
        if CAPTURES:
            CAPTURES.mkdir(parents=True, exist_ok=True)
            commande = " ".join([script, *args])
            (CAPTURES / f"{nom}.txt").write_text(f"$ uv run python {commande}\n{sortie}", encoding="utf-8")
        return sortie

    def chargeur_simple(nom, reference, budget):
        return executer(nom, "agent_chargeur.py", reference, "--budget", str(budget), "--agent", url_a)

    def offres(pk):
        return httpx.get(f"{url_dj}/api/expeditions/{pk}/offres/", headers=chargeur).json()

    sortie = executer("connexion_mcp", "test_connexion.py", env=env_a)
    verifier("Sfax Transport Express" in sortie and "véhicule" in sortie, "connexion MCP de l'agent")

    verifier(httpx.get(url_a + carte).status_code == 200, "carte publique sans clé")
    requete = {"jsonrpc": "2.0", "id": 1, "method": "SendMessage", "params": {"message": {
        "role": "ROLE_USER", "messageId": "m-1", "parts": [{"text": "bonjour"}]}}}
    entetes = {"A2A-Version": "1.0"}
    for libelle, auth in (("sans clé", {}), ("mauvaise clé", {"Authorization": "Bearer faux"})):
        r = httpx.post(url_a + "/a2a", json=requete, headers={**entetes, **auth})
        verifier(r.status_code == 401, f"/a2a {libelle} : 401")
    r = httpx.post(url_a + "/a2a", json=requete,
                   headers={**entetes, "Authorization": f"Bearer {cle}"})
    verifier("TASK_STATE_REJECTED" in r.text, "demande sans référence : rejected")

    ref, pk = expedition()
    s = chargeur_simple("1_devis_accepte", ref, 900)
    verifier("TASK_STATE_COMPLETED" in s and "artefact « offre »" in s and len(offres(pk)) == 1,
             "scénario 1 : completed, offre réellement enregistrée")
    s = chargeur_simple("3_deja_proposee", ref, 900)
    verifier("TASK_STATE_FAILED" in s and "déjà une offre" in s, "scénario 3 : failed (déjà proposée)")
    ref, pk = expedition()
    s = chargeur_simple("2_trop_cher", ref, 50)
    verifier("TASK_STATE_CANCELED" in s and offres(pk) == [], "scénario 2 : canceled, aucune offre")
    s = chargeur_simple("4_inconnue", "EXP-26-09999", 300)
    verifier("TASK_STATE_REJECTED" in s, "scénario 4 : rejected (inconnue)")
    ref, _ = expedition(30000)
    s = chargeur_simple("5_flotte_trop_petite", ref, 5000)
    verifier("TASK_STATE_REJECTED" in s and "Aucun véhicule" in s, "scénario 5 : rejected (flotte)")

    ref, pk = expedition()
    s = executer("appel_offres", "agent_chargeur_multi.py", ref, "--budget", "900",
                 "--agents", url_a, url_b)
    recues = offres(pk)
    verifier("Retenu : Agent Sahel Logistique" in s and "TASK_STATE_CANCELED" in s
             and len(recues) == 1 and recues[0]["prix"] == "680.00",
             "appel d'offres : le moins cher retenu, l'autre tâche canceled")
    ref, pk = expedition()
    s = executer("appel_offres_hors_budget", "agent_chargeur_multi.py", ref, "--budget", "100",
                 "--agents", url_a, url_b)
    verifier("aucun transporteur dans le budget" in s and len(re.findall("CANCELED", s)) == 2
             and offres(pk) == [], "appel d'offres hors budget : deux tâches canceled")

    port_c = port_libre()
    url_c = f"http://127.0.0.1:{port_c}"
    lancer(agent_cmd, AGENTS, env_agent("Agent défaillant", port_c, "sahellog", "0", "-1"), url_c + carte)
    s = executer("devis_incoherent", "agent_chargeur.py", ref, "--budget", "900", "--agent", url_c)
    verifier("Devis incohérent" in s and offres(pk) == [], "devis à prix négatif refusé")

    # Django arrêté entre le devis et l'acceptation
    import asyncio

    sys.path.insert(0, str(AGENTS))
    os.environ["AGENT_CLE"] = cle
    import agent_chargeur_multi as multi

    async def django_arrete():
        offre = await multi.demander_devis(url_a, ref)
        django.terminate()
        django.wait()
        etat = await multi.repondre(offre, "oui")
        await offre["client"].close()
        return etat

    verifier(asyncio.run(django_arrete()) == "TASK_STATE_FAILED", "Django arrêté au dépôt : failed")

    # Redémarrage de l'agent pendant une tâche en input-required
    lancer(django_cmd, DJANGO, env_dj, url_dj + "/api/")

    async def agent_redemarre():
        nonlocal agent_a
        offre = await multi.demander_devis(url_a, ref)
        agent_a.terminate()
        agent_a.wait()
        agent_a = lancer(agent_cmd, AGENTS, env_a, url_a + carte)
        etat = await multi.repondre(offre, "oui")
        await offre["client"].close()
        return etat

    etat = asyncio.run(agent_redemarre())
    print("      observé après redémarrage :", etat)
    verifier(etat.startswith("erreur"), "tâche perdue après redémarrage de l'agent")
    print("Tous les scénarios passent.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        try:
            main(tmp)
        finally:
            for p in processus:
                p.terminate()
            for p in processus:
                p.wait(timeout=10)
