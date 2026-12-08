"""Mission 13 — écrire ses tests avec méthode. Ce fichier vérifie VOS tests.

    python -m pytest ateliers/tests/test_mission_13.py

Partie A : vos tests de RET-12 (ateliers/mes_tests/test_ret_12.py) doivent passer sur votre contrôle, ET échouer
quand on abîme ce contrôle de quatre façons. Partie B : vos trois tests de modèle (ateliers/mes_tests/test_mon_score.py),
fuite, découpage et reproductibilité, doivent eux aussi repérer un modèle abîmé.
"""
import ast
import os
import subprocess
import sys
from pathlib import Path

import pytest

from mutants import MUTANTS_RET_12, MUTANTS_SCORE

RACINE = Path(__file__).resolve().parents[2]
MES_TESTS = RACINE / "ateliers" / "mes_tests"


def nb_tests(fichier: Path) -> int:
    arbre = ast.parse(fichier.read_text(encoding="utf-8"))
    return sum(isinstance(n, ast.FunctionDef) and n.name.startswith("test_") for n in arbre.body)


def lancer_mes_tests(fichier: Path, mutant: str = "") -> int:
    """Lance vos tests dans un Python à part ; renvoie 0 s'ils passent tous, 1 si l'un échoue, 5 s'il n'y en a aucun."""
    env = {**os.environ, "VIGIE_MUTANT": mutant}
    return subprocess.run([sys.executable, "-m", "pytest", str(fichier), "-q", "-x", "-p", "no:cacheprovider"], cwd=RACINE, env=env, capture_output=True).returncode


@pytest.fixture(scope="module")
def tests_ret_12_verts():
    fichier = MES_TESTS / "test_ret_12.py"
    return fichier, lancer_mes_tests(fichier) == 0


# ---------------------------------------------------------------- partie A : RET-12, les tests d'abord
def test_partie_a_au_moins_quatre_tests(tests_ret_12_verts):
    fichier, _ = tests_ret_12_verts
    assert nb_tests(fichier) >= 4, f"{nb_tests(fichier)} test(s) dans {fichier.name} : il en faut au moins quatre, un par cas listé"


def test_partie_a_vos_tests_passent_sur_votre_controle(tests_ret_12_verts):
    assert tests_ret_12_verts[1], "vos tests de RET-12 ne passent pas (ou n'existent pas encore) : python -m pytest ateliers/mes_tests/test_ret_12.py"


@pytest.mark.parametrize("mutant", list(MUTANTS_RET_12))
def test_partie_a_vos_tests_reperent_un_controle_abime(tests_ret_12_verts, mutant):
    fichier, verts = tests_ret_12_verts
    assert verts, "vos tests doivent d'abord passer sur votre contrôle"
    assert lancer_mes_tests(fichier, f"ret12:{mutant}") == 1, \
        f"aucun de vos tests n'échoue quand {MUTANTS_RET_12[mutant]} : il manque un cas"


def test_partie_a_resultat_sur_les_donnees_du_projet(lancer, jeu):
    resultat = lancer("RET-12")
    # 18 pensions de droit propre liquidées de 3 à 20 jours avant les 60 ans de leur titulaire
    assert resultat.nb == 18 and set(jeu["pensionnes"].set_index("id_pensionne").type_pension.loc[resultat.anomalies.id_pensionne]) == {"Droit propre"}
    assert lancer("RET-12", age_min=58).nb == 0 and lancer("RET-12", age_min=61).nb > 18, "l'âge est un paramètre"
    assert resultat.anomalies.detail.str.len().min() > 0, "chaque anomalie est expliquée par detail()"


# ---------------------------------------------------------------- partie B : trois tests de modèle
@pytest.fixture(scope="module")
def tests_du_score_verts():
    fichier = MES_TESTS / "test_mon_score.py"
    return fichier, lancer_mes_tests(fichier) == 0


def test_partie_b_au_moins_trois_tests_de_modele(tests_du_score_verts):
    fichier, verts = tests_du_score_verts
    assert nb_tests(fichier) >= 3, f"{nb_tests(fichier)} test(s) dans {fichier.name} : il en faut au moins trois"
    assert verts, "vos tests du score ne passent pas : python -m pytest ateliers/mes_tests/test_mon_score.py"


@pytest.mark.parametrize("mutant", list(MUTANTS_SCORE))
def test_partie_b_vos_tests_reperent_un_modele_abime(tests_du_score_verts, mutant):
    fichier, verts = tests_du_score_verts
    assert verts, "vos tests doivent d'abord passer"
    if "vigie.mes_modeles" not in fichier.read_text(encoding="utf-8"):
        pytest.skip("vos tests portent sur la classe ScoreRisque fournie : pas de vérification automatique des défauts")
    assert lancer_mes_tests(fichier, f"score:{mutant}") == 1, f"aucun de vos tests n'échoue quand {MUTANTS_SCORE[mutant]}"
