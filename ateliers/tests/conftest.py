import sys
from pathlib import Path

import pandas as pd
import pytest

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))

from vigie import REGISTRE, JeuDeDonnees  # noqa: E402
from vigie.domaines import DOMAINES  # noqa: E402

REFERENCE = Path(__file__).resolve().parent / "reference"


@pytest.fixture(scope="session")
def jeu():
    d = DOMAINES["prevoyance"]
    return JeuDeDonnees.charger(RACINE / "donnees" / d.dossier, d.contrat)


@pytest.fixture()
def lancer(jeu):
    """lancer("MUT-08") exécute votre contrôle ; lancer("MUT-08", delai_max_j=30) change un paramètre."""
    def _lancer(code, **parametres):
        if code not in REGISTRE:
            pytest.fail(f"Aucun contrôle de code {code} : écrivez-le dans vigie/domaines/prevoyance/mes_controles.py "
                        f"avec le décorateur @enregistrer.", pytrace=False)
        resultat = REGISTRE[code](**parametres).executer(jeu)
        if resultat.erreur:
            pytest.fail(f"{code} s'arrête sur une erreur : {resultat.erreur}", pytrace=False)
        return resultat
    return _lancer


@pytest.fixture()
def petit_jeu():
    """petit_jeu(nom_de_table=tableau, ...) fabrique un jeu de données à partir de petits tableaux écrits à la main."""
    def _petit_jeu(date_arrete: str = "2026-09-30", parametres: dict | None = None, **tables) -> JeuDeDonnees:
        return JeuDeDonnees(tables, parametres={"date_arrete": date_arrete, **(parametres or {})})
    return _petit_jeu


@pytest.fixture()
def lancer_sur():
    """lancer_sur(jeu, "RET-10", baisse_max_pct=30) exécute votre contrôle sur un jeu fabriqué à la main."""
    def _lancer_sur(jeu_fabrique, code, **parametres):
        if code not in REGISTRE:
            pytest.fail(f"Aucun contrôle de code {code} dans mes_controles.py.", pytrace=False)
        resultat = REGISTRE[code](**parametres).executer(jeu_fabrique)
        if resultat.erreur:
            pytest.fail(f"{code} s'arrête sur une erreur : {resultat.erreur}", pytrace=False)
        return resultat
    return _lancer_sur


@pytest.fixture(scope="session")
def reference():
    """reference("mission_10") lit un résultat de référence fourni : le test d'un trou ne dépend pas des trous précédents."""
    def _reference(nom: str, **options) -> pd.DataFrame:
        return pd.read_csv(REFERENCE / f"{nom}.csv.gz", **options)
    return _reference


@pytest.hookimpl(wrapper=True)
def pytest_pyfunc_call(pyfuncitem):
    """Un trou pas encore écrit donne un message court au lieu d'une longue trace."""
    try:
        return (yield)
    except NotImplementedError as erreur:
        pytest.fail(f"À écrire — {erreur}", pytrace=False)
