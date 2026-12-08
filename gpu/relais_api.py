"""Relais d'API pour la formation : donner aux participants un accès au modèle SANS leur donner votre clé.

    Participants ──(jeton de formation)──▶ relais (ce script) ──(votre clé)──▶ point d'accès du modèle

Le relais vérifie le jeton, plafonne la longueur des réponses et le nombre d'appels par jeton, puis transmet la
requête telle quelle. Il n'enregistre aucun contenu, seulement des compteurs. Bibliothèque standard uniquement.

    export RELAIS_CIBLE_URL="https://api.runpod.ai/v2/<ENDPOINT_ID>/openai/v1"
    export RELAIS_CIBLE_CLE="<votre clé>"
    export RELAIS_JETONS="groupe-a-7f3k,groupe-b-9x2m"        # un jeton par participant ou par groupe
    python gpu/relais_api.py --port 8080

Côté participant :  VIGIE_LLM_URL=http://<machine-du-relais>:8080/v1   VIGIE_LLM_CLE=<son jeton>
À arrêter à la fin de la formation. Ne l'exposez pas sur Internet sans HTTPS.
"""
from __future__ import annotations

import argparse
import json
import os
import threading
import urllib.error
import urllib.request
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MAX_JETONS_REPONSE = 400
MAX_APPELS_PAR_JETON = 500
MAX_OCTETS = 20_000


class Relais(BaseHTTPRequestHandler):
    cible_url = cible_cle = ""
    jetons: set[str] = set()
    compteur: Counter = Counter()
    verrou = threading.Lock()

    def _repondre(self, statut: int, corps: bytes, type_contenu: str = "application/json"):
        self.send_response(statut)
        self.send_header("Content-Type", type_contenu)
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def _erreur(self, statut: int, message: str):
        self._repondre(statut, json.dumps({"error": {"message": message}}, ensure_ascii=False).encode())

    def _jeton(self) -> str | None:
        jeton = self.headers.get("Authorization", "").removeprefix("Bearer ").strip()
        return jeton if jeton in self.jetons else None

    def _transmettre(self, methode: str, chemin: str, corps: bytes | None):
        requete = urllib.request.Request(self.cible_url + chemin, data=corps, method=methode,
                                         headers={"Authorization": f"Bearer {self.cible_cle}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(requete, timeout=180) as r:
                self._repondre(r.status, r.read())
        except urllib.error.HTTPError as e:
            self._repondre(e.code, e.read())
        except (urllib.error.URLError, TimeoutError) as e:
            self._erreur(502, f"le modèle ne répond pas : {e}")

    def do_GET(self):
        if self._jeton() is None:
            return self._erreur(401, "jeton de formation absent ou inconnu")
        if self.path.rstrip("/") != "/v1/models":
            return self._erreur(404, "seuls /v1/models et /v1/chat/completions sont relayés")
        self._transmettre("GET", "/models", None)

    def do_POST(self):
        jeton = self._jeton()
        if jeton is None:
            return self._erreur(401, "jeton de formation absent ou inconnu")
        if self.path.rstrip("/") != "/v1/chat/completions":
            return self._erreur(404, "seuls /v1/models et /v1/chat/completions sont relayés")
        taille = int(self.headers.get("Content-Length", 0))
        if taille > MAX_OCTETS:
            return self._erreur(413, f"requête trop longue ({taille} octets, maximum {MAX_OCTETS})")
        try:
            charge = json.loads(self.rfile.read(taille))
        except json.JSONDecodeError:
            return self._erreur(400, "le corps de la requête n'est pas du JSON")
        with self.verrou:
            if self.compteur[jeton] >= MAX_APPELS_PAR_JETON:
                return self._erreur(429, f"quota de {MAX_APPELS_PAR_JETON} appels atteint pour ce jeton")
            self.compteur[jeton] += 1
        charge["max_tokens"] = min(int(charge.get("max_tokens") or MAX_JETONS_REPONSE), MAX_JETONS_REPONSE)
        charge["stream"] = False
        self._transmettre("POST", "/chat/completions", json.dumps(charge).encode())

    def log_message(self, format, *args):               # une ligne par appel, sans contenu
        print(f"{self.address_string()} {args[0] if args else ''} {args[1] if len(args) > 1 else ''} appels={dict(self.compteur)}")


def demarrer(port: int, cible_url: str, cible_cle: str, jetons: set[str]) -> ThreadingHTTPServer:
    if not cible_url or not jetons:
        raise SystemExit("Définissez RELAIS_CIBLE_URL, RELAIS_CIBLE_CLE et RELAIS_JETONS (voir l'en-tête de ce fichier).")
    Relais.cible_url, Relais.cible_cle, Relais.jetons, Relais.compteur = cible_url.rstrip("/"), cible_cle, jetons, Counter()
    return ThreadingHTTPServer(("0.0.0.0", port), Relais)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--port", type=int, default=8080)
    a = p.parse_args()
    serveur = demarrer(a.port, os.environ.get("RELAIS_CIBLE_URL", ""), os.environ.get("RELAIS_CIBLE_CLE", ""),
                       {j.strip() for j in os.environ.get("RELAIS_JETONS", "").split(",") if j.strip()})
    print(f"Relais en écoute sur le port {a.port} — {len(Relais.jetons)} jeton(s) — Ctrl+C pour arrêter")
    serveur.serve_forever()
