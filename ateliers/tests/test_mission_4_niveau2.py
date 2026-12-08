"""Mission 4, niveau 2 : à quel rythme les réserves de chaque mutuelle évoluent, et quand le seuil serait franchi.

    python -m pytest ateliers/tests/test_mission_4_niveau2.py
"""
import pandas as pd
import pytest

from vigie.domaines.prevoyance import mes_controles

EXERCICES = [2022, 2023, 2024, 2025]


def comptes(reserves: dict) -> pd.DataFrame:
    """comptes({"A": [2700, 2500, 2300, 2100]}) : réserves en kDH de 2022 à 2025. Prestations : 1 200 kDH par an, soit 100 par mois."""
    lignes = [(mutuelle, exercice, float(montant)) for mutuelle, montants in reserves.items() for exercice, montant in zip(EXERCICES, montants)]
    t = pd.DataFrame(lignes, columns=["code_mutuelle", "exercice", "reserves_kdh"])
    return t.assign(cotisations_kdh=1300.0, prestations_kdh=1200.0, frais_gestion_kdh=100.0, produits_financiers_kdh=0.0)


def trois_mutuelles() -> pd.DataFrame:
    return comptes({"A": [2700, 2500, 2300, 2100],          # 27, 25, 23 puis 21 mois de prestations : -2 mois par an
                    "B": [1300, 1400, 1500, 1600],          # 13, 14, 15 puis 16 mois : +1 mois par an
                    "C": [1400, 1250, 1100, 950]})          # 14, 12,5, 11 puis 9,5 mois : -1,5 mois par an, déjà sous 12 mois


def test_trajectoire_une_pente_par_mutuelle():
    t = mes_controles.trajectoire(trois_mutuelles()).set_index("code_mutuelle")
    assert len(t) == 3, "une ligne par mutuelle"
    # toutes mutuelles confondues, la pente serait de -0,83 mois par an pour tout le monde, y compris pour B qui s'améliore
    assert t.pente_mois_par_an.to_dict() == pytest.approx({"A": -2.0, "B": 1.0, "C": -1.5}, abs=0.01), \
        "la pente se calcule mutuelle par mutuelle, pas sur toutes les mutuelles confondues"
    assert t.dernier_exercice.to_dict() == {"A": 2025, "B": 2025, "C": 2025}
    assert t.reserves_en_mois_de_prestations.to_dict() == pytest.approx({"A": 21.0, "B": 16.0, "C": 9.5})


def test_trajectoire_exercice_de_franchissement():
    t = mes_controles.trajectoire(trois_mutuelles()).set_index("code_mutuelle")
    # A : 21 mois en 2025, -2 par an : 13 mois en 2029 (encore au-dessus de 12), 11 mois en 2030 : franchi en 2030
    assert t.exercice_franchissement["A"] == 2030
    assert pd.isna(t.exercice_franchissement["B"]), "les réserves de B augmentent : à ce rythme, le seuil n'est jamais franchi"
    assert t.exercice_franchissement["C"] == 2025, "C est déjà sous le seuil au dernier exercice : c'est celui-là qu'on renvoie"


def test_trajectoire_le_seuil_est_un_parametre():
    t = mes_controles.trajectoire(trois_mutuelles(), mois_min=20.0).set_index("code_mutuelle")
    # A : 21 mois en 2025, 19 mois en 2026. B est sous 20 mois mais s'améliore : pas de franchissement à venir.
    assert t.exercice_franchissement["A"] == 2026 and pd.isna(t.exercice_franchissement["B"]) and t.exercice_franchissement["C"] == 2025


def test_trajectoire_sur_les_donnees_du_projet(jeu):
    t = mes_controles.trajectoire(jeu["comptes_mutuelles"]).set_index("code_mutuelle")
    assert len(t) == 10 and set(t.dernier_exercice) == {2025}
    # trois mutuelles ont des réserves stables ou en hausse de 2021 à 2025 : M02 (+0,05 mois par an), M06 (+0,27), M08 (+0,32).
    # Toutes mutuelles confondues, la pente serait de -1,0 mois par an pour les dix.
    assert sorted(t.index[t.exercice_franchissement.isna()]) == ["M02", "M06", "M08"]
    # M04 : 25,5 - 24,0 - 21,5 - 18,7 - 13,7 mois. Droite d'ajustement : -2,89 mois par an. De 13,7 à 12 mois : moins d'un an, donc 2026.
    assert t.pente_mois_par_an["M04"] == pytest.approx(-2.89, abs=0.02) and t.exercice_franchissement["M04"] == 2026
    # M07 : 37,5 - 36,9 - 35,9 - 34,9 - 24,1 mois. Droite d'ajustement : -2,88 mois par an (entre le premier et le dernier
    # point seulement, on trouverait -3,35). De 24,1 à 12 mois : 4,2 ans, donc 2030.
    assert t.pente_mois_par_an["M07"] == pytest.approx(-2.88, abs=0.02) and t.exercice_franchissement["M07"] == 2030
    # M09 est la mutuelle de MUT-09 : 8,0 mois en 2025, déjà sous le seuil, et la pente reste négative (-1,41)
    assert t.exercice_franchissement["M09"] == 2025 and t.pente_mois_par_an["M09"] < 0
