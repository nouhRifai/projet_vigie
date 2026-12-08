"""Charger les tables d'apprentissage (donnees/apprentissage/). Fourni : rien à compléter ici.

    from vigie.mes_modeles.donnees import charger
    dossiers = charger("dossiers_grand")

Ces tables servent aux missions 9 à 12. Elles sont volontairement à part : la campagne de contrôle ne les lit pas.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

DOSSIER = Path(__file__).resolve().parents[2] / "donnees" / "apprentissage"

DATES = {
    "personnes_caisse": ["date_naissance"],
    "registre_etat_civil": ["date_naissance", "date_deces"],
    "paires_etiquetees": [],
    "dossiers_grand": ["date_soins", "date_depot", "date_remboursement", "date_derniere_modification"],
    "audits_grand": ["date_audit"],
    "cotisations_mensuelles": [],
    "reclamations_longues": ["date_reception"],
}


def tables() -> list[str]:
    """Noms des tables d'apprentissage disponibles."""
    return sorted(DATES)


def charger(nom: str) -> pd.DataFrame:
    """Lit une table d'apprentissage et convertit ses colonnes de dates."""
    if nom not in DATES:
        raise KeyError(f"table inconnue : {nom!r}. Tables disponibles : {', '.join(tables())}")
    chemin = DOSSIER / f"{nom}.csv.gz"
    if not chemin.exists():
        raise FileNotFoundError(f"{chemin} est absent : le dossier donnees/apprentissage/ fait partie du projet distribué")
    return pd.read_csv(chemin, parse_dates=DATES[nom], keep_default_na=nom != "reclamations_longues")
