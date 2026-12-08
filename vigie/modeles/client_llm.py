"""Classer des réclamations en texte libre avec un modèle de langage ouvert, appelé par une API. Fiche 07.

Le client parle le protocole « chat completions » compatible OpenAI : le même code fonctionne avec un point d'accès
RunPod (vLLM), un Ollama local ou sur Colab, ou tout serveur compatible. Seule la configuration change.

    VIGIE_LLM_URL     ex. https://api.runpod.ai/v2/<ENDPOINT_ID>/openai/v1   ou   http://localhost:11434/v1
    VIGIE_LLM_CLE     clé d'API (vide pour Ollama)
    VIGIE_LLM_MODELE  nom du modèle servi

RÈGLE : ces serveurs sont externes. On n'y envoie que des textes FICTIFS ; classer() exige de le confirmer.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import requests

CATEGORIES = ["Délai de remboursement", "Refus de prise en charge", "Montant remboursé contesté",
              "Retard de liquidation de pension", "Montant de pension contesté", "Pension suspendue", "Défaut d'information"]
URGENCES = ["Haute", "Normale"]
NON_CLASSE = "Non classé"


class ErreurLLM(RuntimeError):
    """Le serveur n'a pas répondu correctement."""


@dataclass
class ConfigLLM:
    url: str
    modele: str
    cle: str = ""
    delai_s: float = 120.0          # un point d'accès « serverless » peut mettre du temps à démarrer à froid
    essais: int = 3

    @classmethod
    def depuis_environnement(cls) -> "ConfigLLM":
        url, modele = os.environ.get("VIGIE_LLM_URL", ""), os.environ.get("VIGIE_LLM_MODELE", "")
        if not url or not modele:
            raise ErreurLLM("définissez VIGIE_LLM_URL et VIGIE_LLM_MODELE (voir gpu/LISEZMOI.md)")
        return cls(url=url.rstrip("/"), modele=modele, cle=os.environ.get("VIGIE_LLM_CLE", ""))


class ClientLLM:
    """Client minimal d'une API compatible OpenAI, avec réessais et cache sur disque (une question déjà posée ne coûte rien)."""

    def __init__(self, config: ConfigLLM, cache: str | Path | None = None):
        self.config = config
        self.cache = Path(cache) if cache else None
        if self.cache:
            self.cache.mkdir(parents=True, exist_ok=True)
        self.nb_appels = 0

    def modeles(self) -> list[str]:
        """Noms des modèles servis : le moyen le plus simple de vérifier l'adresse, la clé et le nom du modèle."""
        entetes = {"Authorization": f"Bearer {self.config.cle}"} if self.config.cle else {}
        try:
            r = requests.get(f"{self.config.url}/models", headers=entetes, timeout=self.config.delai_s)
            r.raise_for_status()
            return [m["id"] for m in r.json().get("data", [])]
        except (requests.RequestException, ValueError, KeyError) as e:
            raise ErreurLLM(f"serveur injoignable ou réponse inattendue : {e}") from e

    def completer(self, systeme: str, utilisateur: str, max_jetons: int = 300) -> str:
        charge = {"model": self.config.modele, "temperature": 0, "max_tokens": max_jetons,
                  "messages": [{"role": "system", "content": systeme}, {"role": "user", "content": utilisateur}]}
        cle_cache = hashlib.sha256(json.dumps(charge, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        fichier = self.cache / f"{cle_cache}.json" if self.cache else None
        if fichier and fichier.exists():
            return json.loads(fichier.read_text(encoding="utf-8"))["reponse"]
        entetes = {"Authorization": f"Bearer {self.config.cle}"} if self.config.cle else {}
        derniere = None
        for essai in range(self.config.essais):
            try:
                r = requests.post(f"{self.config.url}/chat/completions", json=charge, headers=entetes, timeout=self.config.delai_s)
                if r.status_code >= 500 or r.status_code == 429:
                    raise ErreurLLM(f"HTTP {r.status_code}")
                if r.status_code != 200:
                    raise ErreurLLM(f"HTTP {r.status_code} : {r.text[:200]}") from None
                reponse = r.json()["choices"][0]["message"]["content"] or ""
                self.nb_appels += 1
                if fichier:
                    fichier.write_text(json.dumps({"modele": self.config.modele, "reponse": reponse}, ensure_ascii=False), encoding="utf-8")
                return reponse
            except (requests.RequestException, ErreurLLM, KeyError, ValueError) as e:
                derniere = e
                if isinstance(e, ErreurLLM) and "HTTP 4" in str(e) and "429" not in str(e):
                    break                                   # erreur de requête : réessayer ne sert à rien
                time.sleep(min(2 ** essai, 8))
        raise ErreurLLM(f"échec après {self.config.essais} essai(s) : {derniere}")


def extraire_json(texte: str) -> dict:
    """Retrouve l'objet JSON dans la réponse d'un modèle (raisonnement <think>, balises ```json, phrases autour...)."""
    texte = re.sub(r"<think>.*?</think>", "", texte, flags=re.S)
    m = re.search(r"\{.*\}", texte, flags=re.S)
    if not m:
        return {}
    try:
        objet = json.loads(m.group(0))
        return objet if isinstance(objet, dict) else {}
    except json.JSONDecodeError:
        return {}


class ClassifieurLLM:
    """Classement « zéro exemple » : le modèle n'a jamais vu nos réclamations, on lui décrit seulement les catégories."""

    SYSTEME = ("Tu classes des réclamations adressées à des organismes de prévoyance sociale (mutuelles, caisse de retraite). "
               "Réponds uniquement par un objet JSON, sans aucun autre texte.")

    def __init__(self, client: ClientLLM):
        self.client = client

    def invite(self, texte: str) -> str:
        return ("Catégories possibles (choisis-en exactement une, celle du motif PRINCIPAL) :\n"
                + "\n".join(f"- {c}" for c in CATEGORIES)
                + "\n\nUrgence : « Haute » si la personne est privée de ressources ou de soins, ou attend depuis 8 mois ou plus ; sinon « Normale »."
                + '\n\nFormat de réponse : {"categorie": "...", "urgence": "Haute|Normale", "resume": "une phrase"}'
                + f"\n\nRéclamation :\n\"\"\"{texte}\"\"\"")

    def classer_un(self, texte: str) -> dict:
        brut = extraire_json(self.client.completer(self.SYSTEME, self.invite(texte)))
        categorie = brut.get("categorie") if brut.get("categorie") in CATEGORIES else NON_CLASSE      # jamais de catégorie inventée
        urgence = brut.get("urgence") if brut.get("urgence") in URGENCES else "Normale"
        return {"categorie": categorie, "urgence": urgence, "resume": str(brut.get("resume", ""))[:300]}

    def classer(self, textes: pd.Series, donnees_fictives: bool = False) -> pd.DataFrame:
        if not donnees_fictives:
            raise PermissionError("Ce serveur est externe : n'y envoyez que des textes fictifs, puis confirmez avec "
                                  "donnees_fictives=True. Pour des réclamations réelles, il faut un modèle hébergé en interne.")
        return pd.DataFrame([self.classer_un(t) for t in textes], index=textes.index)


class ClassifieurMotsCles:
    """SIMULATEUR hors ligne : des mots-clés, pas un modèle. Sert à faire tourner l'atelier sans serveur, et de point de comparaison."""

    REGLES = [("Pension suspendue", r"suspendu|bloqu[ée]e|arr[êe]t[ée] de me verser|plus sa pension|pas [ée]t[ée] vers[ée]e|certificat de vie"),
              ("Retard de liquidation de pension", r"liquid|en instance|aucune pension|sans pension|dossier de retraite|demande de pension"),
              ("Montant de pension contesté", r"ann[ée]es|salaire de r[ée]f[ée]rence|recalcul|estimation"),
              ("Refus de prise en charge", r"refus|rejet"),
              ("Montant remboursé contesté", r"taux|bar[èe]me|seulement|montant vers[ée]|inf[ée]rieur"),
              ("Délai de remboursement", r"attend|toujours|tra[îi]ne|aucune nouvelle|rien re[çc]u"),
              ("Défaut d'information", r"joindre|information|expliqu|courriers|carte d'adh[ée]rent|site")]

    def classer(self, textes: pd.Series, donnees_fictives: bool = True) -> pd.DataFrame:
        def un(t: str) -> dict:
            bas = t.lower()
            cat = next((c for c, motif in self.REGLES if re.search(motif, bas)), NON_CLASSE)
            urgent = bool(re.search(r"sans ressources|hospitalis|emprunter|malade|urgent|plus de revenu", bas))
            return {"categorie": cat, "urgence": "Haute" if urgent else "Normale", "resume": ""}
        return pd.DataFrame([un(t) for t in textes], index=textes.index)


class ClassifieurAppris:
    """Référence supervisée classique : TF-IDF + régression logistique, entraînée sur des réclamations déjà classées.
    Sans GPU, rapide, explicable. Tout modèle de langage doit être comparé à cette référence."""

    def __init__(self):
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline
        self.pipeline = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, strip_accents="unicode", min_df=2),
                                      LogisticRegression(max_iter=1000, C=10))

    def entrainer(self, textes: pd.Series, categories: pd.Series) -> "ClassifieurAppris":
        self.pipeline.fit(textes, categories)
        return self

    def classer(self, textes: pd.Series, donnees_fictives: bool = True) -> pd.DataFrame:
        return pd.DataFrame({"categorie": self.pipeline.predict(textes), "urgence": "Normale", "resume": ""}, index=textes.index)


def evaluer_classement(vrai: pd.Series, predit: pd.Series) -> dict:
    """Exactitude globale, rappel par catégorie et matrice de confusion (lignes = vraie catégorie)."""
    vrai, predit = vrai.astype(str), predit.astype(str).reindex(vrai.index)
    matrice = pd.crosstab(vrai, predit, rownames=["vraie"], colnames=["prédite"])
    rappel = (predit == vrai).groupby(vrai).mean().round(3)
    return {"exactitude": float((predit == vrai).mean()), "rappel_par_categorie": rappel.to_dict(),
            "part_non_classee": float((predit == NON_CLASSE).mean()), "matrice": matrice}
