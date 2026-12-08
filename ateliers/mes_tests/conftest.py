"""FOURNI. Met à la disposition de VOS tests les outils des tests de mission : jeu, lancer, petit_jeu, lancer_sur.

    python -m pytest ateliers/mes_tests -q
"""
import importlib.util
import os
import sys
from pathlib import Path

TESTS = Path(__file__).resolve().parents[1] / "tests"
sys.path.insert(0, str(TESTS))
_spec = importlib.util.spec_from_file_location("outils_des_tests_de_mission", TESTS / "conftest.py")
_outils = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_outils)
jeu, lancer, petit_jeu, lancer_sur, reference = _outils.jeu, _outils.lancer, _outils.petit_jeu, _outils.lancer_sur, _outils.reference

if os.environ.get("VIGIE_MUTANT"):            # la mission 13 relance vos tests sur un code volontairement abîmé
    import mutants
    mutants.appliquer(os.environ["VIGIE_MUTANT"])
