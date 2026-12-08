"""Collecter une publication publique (PDF ou Excel) et en tirer des tables propres. Fiche 08.

    collecteur = CollecteurPublications("donnees/publications")
    pub = collecteur.telecharger(url, editeur="...", titre="...")
    tables = extraire_tables(pub.chemin)
    propre = nettoyer_table(tables[0])

Trois règles : ne collecter que ce qui est publié pour être lu, respecter robots.txt et le rythme du serveur,
garder la provenance (adresse, date, empreinte) de tout ce qui entre dans une analyse.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import pandas as pd
import requests

AGENT = "vigie-formation/1.0 (collecte pedagogique de publications publiques)"


class CollecteRefusee(PermissionError):
    """Le site demande aux robots de ne pas lire cette adresse."""


@dataclass
class Publication:
    url: str
    chemin: str
    editeur: str
    titre: str
    date_collecte: str
    sha256: str
    taille_octets: int


class CollecteurPublications:
    """Télécharge poliment des fichiers publics et tient un registre de provenance (provenance.json)."""

    def __init__(self, dossier, pause_s: float = 2.0, delai_s: float = 60.0):
        self.dossier = Path(dossier)
        self.dossier.mkdir(parents=True, exist_ok=True)
        self.pause_s, self.delai_s = pause_s, delai_s
        self._dernier_appel = 0.0
        self._robots: dict[str, RobotFileParser | None] = {}

    # ---------------------------------------------------------------- politesse
    def autorise(self, url: str) -> bool:
        """Lit robots.txt du site (une fois) et dit si notre robot peut lire cette adresse."""
        u = urlparse(url)
        base = f"{u.scheme}://{u.netloc}"
        if base not in self._robots:
            try:
                r = requests.get(base + "/robots.txt", headers={"User-Agent": AGENT}, timeout=self.delai_s)
                analyseur = None
                if r.status_code == 200:
                    analyseur = RobotFileParser()
                    analyseur.parse(r.text.splitlines())
                self._robots[base] = analyseur           # pas de robots.txt : rien n'est interdit
            except requests.RequestException:
                self._robots[base] = None
        analyseur = self._robots[base]
        return True if analyseur is None else analyseur.can_fetch(AGENT, url)

    def _attendre(self):
        reste = self.pause_s - (time.monotonic() - self._dernier_appel)
        if reste > 0:
            time.sleep(reste)
        self._dernier_appel = time.monotonic()

    # ---------------------------------------------------------------- collecte
    def telecharger(self, url: str, editeur: str = "", titre: str = "") -> Publication:
        if urlparse(url).scheme not in ("http", "https"):
            raise ValueError(f"adresse non prise en charge : {url}")
        if not self.autorise(url):
            raise CollecteRefusee(f"robots.txt interdit la lecture de {url}")
        nom = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(urlparse(url).path).name) or "publication"
        chemin = self.dossier / nom
        connues = {p.url: p for p in self.registre()}
        if url in connues and chemin.exists():               # déjà collectée : on ne sollicite pas le serveur
            return connues[url]
        self._attendre()
        r = requests.get(url, headers={"User-Agent": AGENT}, timeout=self.delai_s)
        r.raise_for_status()
        chemin.write_bytes(r.content)
        pub = Publication(url=url, chemin=str(chemin), editeur=editeur, titre=titre,
                          date_collecte=datetime.now().isoformat(timespec="seconds"),
                          sha256=hashlib.sha256(r.content).hexdigest(), taille_octets=len(r.content))
        self._inscrire(pub)
        return pub

    def registre(self) -> list[Publication]:
        f = self.dossier / "provenance.json"
        return [Publication(**p) for p in json.loads(f.read_text(encoding="utf-8"))] if f.exists() else []

    def _inscrire(self, pub: Publication):
        pubs = [p for p in self.registre() if p.url != pub.url] + [pub]
        (self.dossier / "provenance.json").write_text(json.dumps([asdict(p) for p in pubs], ensure_ascii=False, indent=2), encoding="utf-8")


# -------------------------------------------------------------------- extraction
def extraire_tables(chemin) -> list[pd.DataFrame]:
    """Tables brutes d'un PDF (une par tableau détecté) ou d'un classeur Excel (une par feuille). Tout est du texte."""
    chemin = Path(chemin)
    if chemin.suffix.lower() == ".pdf":
        import pdfplumber
        tables = []
        with pdfplumber.open(chemin) as pdf:
            for page in pdf.pages:
                for brut in page.extract_tables():
                    if brut and len(brut) > 1:
                        tables.append(pd.DataFrame(brut).astype("string"))
        return tables
    if chemin.suffix.lower() in (".xlsx", ".xls"):
        return [df.astype("string") for df in pd.read_excel(chemin, sheet_name=None, header=None).values()]
    raise ValueError(f"format non pris en charge : {chemin.suffix}")


def vers_nombre(valeur) -> float | None:
    """« 1 234,5 », « 12,3 % », « (45) », « - » → nombre. Renvoie None si ce n'est pas un nombre."""
    if valeur is None or pd.isna(valeur):
        return None
    t = str(valeur).replace(" ", " ").replace(" ", " ").strip()
    if t in ("", "-", "–", "n.d.", "nd", "ND"):
        return None
    negatif = t.startswith("(") and t.endswith(")")
    t = t.strip("()").replace("%", "").replace(" ", "")
    if "," in t and "." in t:                       # 1.234,5 → 1234.5
        t = t.replace(".", "").replace(",", ".")
    else:
        t = t.replace(",", ".")
    try:
        x = float(t)
    except ValueError:
        return None
    return -x if negatif else x


def nettoyer_table(brute: pd.DataFrame, part_numerique_min: float = 0.8) -> pd.DataFrame:
    """Première ligne non vide = en-têtes ; les colonnes presque entièrement numériques sont converties en nombres."""
    t = brute.dropna(how="all").dropna(how="all", axis=1).reset_index(drop=True)
    entetes = [re.sub(r"\s+", " ", str(c)).strip() if pd.notna(c) else f"colonne_{i + 1}" for i, c in enumerate(t.iloc[0])]
    t = t.iloc[1:].reset_index(drop=True)
    t.columns = entetes
    for c in t.columns:
        nombres = t[c].map(vers_nombre)
        if nombres.notna().mean() >= part_numerique_min:
            t[c] = nombres.astype(float)
        else:
            t[c] = t[c].str.replace(r"\s+", " ", regex=True).str.strip()
    return t
