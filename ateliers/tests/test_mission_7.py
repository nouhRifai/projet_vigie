"""Mission 7 — d'une publication à une table vérifiée. Socle : trou 1.     python -m pytest ateliers/tests/test_mission_7.py"""
import pandas as pd
import pytest

from vigie.mes_modeles import publication

COLONNES = ["colonne", "somme_des_lignes", "total_publie", "ecart", "conforme"]


def tableau() -> pd.DataFrame:
    return pd.DataFrame({"Caisse": ["Caisse A", "Caisse B", "Caisse C", "Ensemble"],
                         "Assurés (milliers)": [1.1, 2.2, 3.3, 6.6],                     # juste : 1,1 + 2,2 + 3,3 = 6,6
                         "Prestations (MDH)": [100.0, 200.0, 300.0, 610.0],              # FAUX : la somme vaut 600, le total publié 610
                         "Cotisations (MDH)": [1000.0, 2000.0, 3000.0, 6003.0],          # écart de 3 sur 6 003, soit 0,05 % : un arrondi
                         "Prestations / cotisations": [0.10, 0.10, 0.10, 0.10]})         # un rapport : 0,30 n'est pas 0,10, et c'est normal


def test_trou_1_une_ligne_par_colonne_additive():
    bilan = publication.verifier_totaux(tableau())
    assert list(bilan.columns) == COLONNES
    assert bilan.colonne.tolist() == ["Assurés (milliers)", "Prestations (MDH)", "Cotisations (MDH)"], \
        "un rapport ne s'additionne pas : « Prestations / cotisations » ne doit pas être vérifié (0,30 contre 0,10 serait une fausse alerte)"
    bilan = bilan.set_index("colonne")
    assert bilan.somme_des_lignes.to_dict() == pytest.approx({"Assurés (milliers)": 6.6, "Prestations (MDH)": 600.0, "Cotisations (MDH)": 6000.0}), \
        "la ligne « Ensemble » ne fait pas partie de la somme"
    assert bilan.total_publie.to_dict() == pytest.approx({"Assurés (milliers)": 6.6, "Prestations (MDH)": 610.0, "Cotisations (MDH)": 6003.0})
    assert bilan.ecart.to_dict() == pytest.approx({"Assurés (milliers)": 0.0, "Prestations (MDH)": -10.0, "Cotisations (MDH)": -3.0}, abs=1e-9)


def test_trou_1_conforme_a_la_tolerance_pres():
    bilan = publication.verifier_totaux(tableau()).set_index("colonne")
    # pour l'ordinateur, 1,1 + 2,2 + 3,3 vaut 6,6000000000000005 : une égalité stricte refuserait un total juste
    assert bilan.conforme["Assurés (milliers)"], "1,1 + 2,2 + 3,3 = 6,6 : comparer à une tolérance près, jamais avec =="
    assert not bilan.conforme["Prestations (MDH)"], "600 contre 610 publié : 1,6 % d'écart, bien au-delà de la tolérance de 0,1 %"
    assert bilan.conforme["Cotisations (MDH)"], "3 d'écart sur 6 003, soit 0,05 % : dans la tolérance de 0,1 %"


def test_trou_1_la_tolerance_est_un_parametre():
    stricte = publication.verifier_totaux(tableau(), tolerance=0.0001).set_index("colonne")
    large = publication.verifier_totaux(tableau(), tolerance=0.02).set_index("colonne")
    assert stricte.conforme.to_dict() == {"Assurés (milliers)": True, "Prestations (MDH)": False, "Cotisations (MDH)": False}, "0,05 % d'écart dépasse 0,01 %"
    assert large.conforme.all(), "1,6 % d'écart est dans une tolérance de 2 %"


def test_trou_1_le_bulletin_fictif():
    par_regime = publication.tables_du_bulletin()[0]
    bilan = publication.verifier_totaux(par_regime).set_index("colonne")
    # premier tableau du bulletin : quatre régimes et une ligne « Ensemble ». Quatre colonnes additives :
    # 1 245,3 + 3 880,1 + 512,6 + 96,4 = 5 734,4 milliers de cotisants ; 1 578,4 milliers de pensionnés ;
    # 74 575 MDH de cotisations ; 72 960 MDH de prestations. Les quatre totaux publiés sont exacts.
    assert list(bilan.index) == ["Cotisants (milliers)", "Pensionnés (milliers)", "Cotisations (MDH)", "Prestations (MDH)"], \
        "le rapport démographique ne se vérifie pas ainsi : 2,0 + 5,2 + 3,4 + 1,3 = 11,9, alors que le rapport d'ensemble vaut 3,6"
    assert bilan.conforme.all() and bilan.ecart.abs().max() < 0.01
    assert bilan.total_publie.to_dict() == pytest.approx({"Cotisants (milliers)": 5734.4, "Pensionnés (milliers)": 1578.4,
                                                          "Cotisations (MDH)": 74575.0, "Prestations (MDH)": 72960.0})


def test_trou_1_un_tableau_sans_ligne_ensemble_ne_se_verifie_pas():
    verifier_totaux = publication.verifier_totaux
    par_exercice = publication.tables_du_bulletin()[1]                 # une ligne par exercice, pas de ligne « Ensemble »
    try:
        verifier_totaux(par_exercice)
    except ValueError:
        return                                                         # attendu : sans total publié, il n'y a rien à vérifier
    pytest.fail("ce tableau n'a pas de ligne « Ensemble » : la fonction doit s'arrêter sur une erreur (ValueError), pas répondre « conforme »", pytrace=False)
