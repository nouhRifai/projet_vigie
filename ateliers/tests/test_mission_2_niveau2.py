"""Mission 2, niveau 2 : combien de noms sur un même compte, et ce que RET-09 trouve que RET-04 ne trouve pas.

    python -m pytest ateliers/tests/test_mission_2_niveau2.py
"""
import pandas as pd
import pytest

from vigie.domaines.prevoyance import mes_controles


# ---------------------------------------------------------------- nb_noms_distincts
def test_nb_noms_distincts_sur_un_petit_tableau(jeu, petit_jeu, lancer_sur):
    # sept pensions du projet, dont on réécrit le nom, le compte et le statut
    pensions = jeu["pensionnes"].head(7).assign(
        nom=["FIKRI", "FIKRI", "LOUAFI", "ZIANI", "ALAMI", "BENNANI", "CHRAIBI"],
        rib_masque=["COMPTE-A"] * 4 + ["COMPTE-B"] * 3,
        statut_paiement=["En paiement", "En paiement", "En paiement", "Clôturé", "En paiement", "En paiement", "En paiement"])
    anomalies = lancer_sur(petit_jeu(pensionnes=pensions), "RET-09").anomalies
    assert len(anomalies) == 6, "trois pensions en paiement sur chacun des deux comptes"
    # compte A : FIKRI, FIKRI et LOUAFI sont en paiement, soit 2 noms. ZIANI est clôturée : elle ne compte pas.
    assert anomalies.groupby("rib_masque").nb_noms_distincts.unique().map(list).to_dict() == {"COMPTE-A": [2], "COMPTE-B": [3]}, \
        "nb_noms_distincts compte les noms DIFFÉRENTS (pas les pensions), parmi les pensions en paiement du compte"


def test_nb_noms_distincts_sur_les_donnees_du_projet(lancer):
    anomalies = lancer("RET-09").anomalies
    noms = anomalies.groupby("rib_masque").nb_noms_distincts.first()
    # 5 comptes de 3 pensions. Quatre portent 3 noms de famille différents ; le compte BQ07-****-1448 en porte 2 :
    # deux FIKRI (nés en 1932 et en 1950) et un LOUAFI. Une piste de lecture, pas une preuve.
    assert len(anomalies) == 15 and noms.to_dict() == {**dict.fromkeys(noms.index, 3), "BQ07-****-1448": 2}


# ---------------------------------------------------------------- hors_ret04
def deux_controles() -> tuple[pd.DataFrame, pd.DataFrame]:
    ret09 = pd.DataFrame({"id_pensionne": ["P1", "P2", "P3", "P4", "P5"], "nom": list("ABCDE"),
                          "rib_masque": ["X", "X", "X", "Y", "Y"], "detail": "compte commun"})
    ret04 = pd.DataFrame({"id_pensionne": ["P2", "P3", "P9"], "nom": list("BCZ"), "rib_masque": ["X", "X", "W"], "detail": "double pension"})
    return ret09, ret04


def test_hors_ret04_garde_ce_que_ret04_n_a_pas_vu():
    ret09, ret04 = deux_controles()
    reste = mes_controles.hors_ret04(ret09, ret04)
    # P2 et P3 sont dans les deux contrôles ; P9 n'est que dans RET-04. Il reste P1, P4 et P5.
    assert sorted(reste.id_pensionne) == ["P1", "P4", "P5"], \
        "une jointure interne garde justement les pensions COMMUNES aux deux contrôles : on veut celles de RET-09 seul"
    assert list(reste.columns) == list(ret09.columns), "le résultat a les colonnes de ret09, sans colonne ajoutée ni renommée par la jointure"
    assert reste.set_index("id_pensionne").detail.eq("compte commun").all()


def test_hors_ret04_une_cle_en_double_provoque_une_erreur():
    hors_ret04 = mes_controles.hors_ret04
    ret09, ret04 = deux_controles()
    en_double = pd.concat([ret04, ret04.head(1)], ignore_index=True)                # P2 figure deux fois
    with pytest.raises(pd.errors.MergeError):                                       # c'est le rôle de validate= dans merge
        hors_ret04(ret09, en_double)


def test_hors_ret04_sur_les_donnees_du_projet(lancer):
    ret04 = lancer("RET-04").anomalies
    # avec nb_min = 3 : aucun des 5 comptes de RET-09 ne porte de double pension, les 15 pensions sont toutes nouvelles
    assert len(mes_controles.hors_ret04(lancer("RET-09").anomalies, ret04)) == 15
    # avec nb_min = 2 : 419 pensions partagent un compte. 60 d'entre elles sont les 30 paires de RET-04
    # (même compte ET même date de naissance). Il en reste 419 - 60 = 359 ; une jointure interne en rendrait 60.
    reste = mes_controles.hors_ret04(lancer("RET-09", nb_min=2).anomalies, ret04)
    assert len(reste) == 359 and not reste.id_pensionne.isin(ret04.id_pensionne).any()
