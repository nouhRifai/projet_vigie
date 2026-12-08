"""Outils communs aux tests. Lancer :  python -m pytest -q"""
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from vigie import JeuDeDonnees, Moteur  # noqa: E402
from vigie.domaines import DOMAINES  # noqa: E402


@pytest.fixture(scope="session")
def jeu_ps() -> JeuDeDonnees:
    d = DOMAINES["prevoyance"]
    return JeuDeDonnees.charger(RACINE / "donnees" / d.dossier, d.contrat)


@pytest.fixture(scope="session")
def campagne_ps(jeu_ps):
    return Moteur(jeu_ps).lancer(domaine="prevoyance")


@pytest.fixture(scope="session")
def jeu_assurance() -> JeuDeDonnees:
    d = DOMAINES["assurance"]
    return JeuDeDonnees.charger(RACINE / "donnees" / d.dossier, d.contrat)
