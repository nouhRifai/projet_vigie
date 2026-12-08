"""Mission 1, niveau 2 : ce que MUT-08 n'a pas pu évaluer, et la part de dépôts tardifs par mutuelle.

    python -m pytest ateliers/tests/test_mission_1_niveau2.py
"""
import pandas as pd
import pytest

from vigie.domaines.prevoyance import mes_controles

NORMAL, TARDIF = ("2025-01-01", "2025-01-10"), ("2025-01-01", "2025-06-01")          # déposé 9 jours, puis 151 jours après les soins


def dossiers(*lignes) -> pd.DataFrame:
    """dossiers(("M1", "Remboursé", "2025-01-01", "2025-01-10"), ...) : mutuelle, statut, date des soins, date de dépôt."""
    t = pd.DataFrame(lignes, columns=["code_mutuelle", "statut", "date_soins", "date_depot"])
    t.insert(0, "id_dossier", [f"D{numero}" for numero in range(1, len(t) + 1)])
    return t.assign(date_soins=pd.to_datetime(t.date_soins), date_depot=pd.to_datetime(t.date_depot), montant_rembourse_dh=100.0)


def huit_dossiers() -> pd.DataFrame:
    return dossiers(("M1", "Remboursé", *NORMAL),                         # évaluable
                    ("M1", "Remboursé", *TARDIF),                         # évaluable (tardif, mais on sait le dire)
                    ("M1", "Remboursé", None, "2025-01-10"),              # date des soins manquante
                    ("M1", "Remboursé", "2025-01-01", None),              # date de dépôt manquante
                    ("M1", "Remboursé", None, None),                      # les deux dates manquent : UN dossier écarté, pas deux
                    ("M1", "Remboursé", "2025-03-01", "2025-02-01"),      # déposé avant les soins : incohérent
                    ("M1", "Rejeté", None, None),                         # pas remboursé : hors du champ de MUT-08
                    ("M1", "En cours", "2025-03-01", "2025-02-01"))       # pas remboursé non plus


# ---------------------------------------------------------------- bilan_des_dates
def test_bilan_des_dates_chaque_dossier_rembourse_est_compte_une_fois():
    bilan = mes_controles.bilan_des_dates(huit_dossiers())
    # 6 dossiers remboursés : 2 évaluables, 3 où il manque au moins une date, 1 déposé avant les soins
    assert bilan["rembourses"] == 6, "le bilan porte sur les dossiers remboursés, comme MUT-08 : ni les rejetés, ni les dossiers en cours"
    assert bilan["date_manquante"] == 3, "un dossier où les DEUX dates manquent est un seul dossier écarté"
    assert bilan["depot_avant_soins"] == 1 and bilan["evaluables"] == 2
    assert bilan["evaluables"] + bilan["date_manquante"] + bilan["depot_avant_soins"] == bilan["rembourses"], \
        "le total ne se réconcilie pas : un dossier est compté deux fois, ou pas du tout"


def test_bilan_des_dates_sur_les_donnees_du_projet(jeu):
    bilan = mes_controles.bilan_des_dates(jeu["dossiers_maladie"])
    # 45 906 dossiers : 42 743 remboursés, 1 718 rejetés, 1 445 en cours. Les deux dates sont toujours remplies et
    # aucun dépôt ne précède les soins : les 192 anomalies de MUT-08 se lisent donc « 192 sur 42 743 », rien n'est écarté.
    assert (bilan["rembourses"], bilan["evaluables"], bilan["date_manquante"], bilan["depot_avant_soins"]) == (42_743, 42_743, 0, 0)


# ---------------------------------------------------------------- taux_par_mutuelle
def trois_mutuelles() -> pd.DataFrame:
    return dossiers(*[("M1", "Remboursé", *NORMAL)] * 9, ("M1", "Remboursé", *TARDIF),        # M1 : 1 tardif sur 10 remboursés
                    *[("M1", "Rejeté", *TARDIF)] * 10,                                        # ... et 10 rejetés, qui ne comptent pas
                    ("M2", "Remboursé", *NORMAL), ("M2", "Remboursé", *TARDIF),               # M2 : 1 sur 2
                    *[("M3", "Remboursé", *NORMAL)] * 3, ("M3", "En cours", *TARDIF))         # M3 : 0 sur 3


def test_taux_par_mutuelle_parmi_les_dossiers_rembourses():
    t = mes_controles.taux_par_mutuelle(trois_mutuelles()).set_index("code_mutuelle")
    assert t.nb_rembourses.to_dict() == {"M1": 10, "M2": 2, "M3": 3} and t.nb_tardifs.to_dict() == {"M1": 1, "M2": 1, "M3": 0}
    # M1 : 1 / 10 = 10 %. Avec les 10 dossiers rejetés au dénominateur, on trouverait 5 % (ou 55 % en les comptant aussi en haut).
    assert t.taux_tardifs_pct.to_dict() == pytest.approx({"M1": 10.0, "M2": 50.0, "M3": 0.0}), \
        "le taux se calcule parmi les dossiers REMBOURSÉS de la mutuelle, pas parmi tous ses dossiers"


def test_taux_par_mutuelle_ecart_a_la_mediane_des_mutuelles():
    t = mes_controles.taux_par_mutuelle(trois_mutuelles())
    assert t.code_mutuelle.tolist() == ["M2", "M1", "M3"], "du taux le plus fort au plus faible"
    # taux : 0 %, 10 % et 50 %. Médiane des trois mutuelles : 10 %. (Leur moyenne vaut 20 % ; le taux d'ensemble, 2 / 15 = 13 %.)
    assert t.set_index("code_mutuelle").ecart_mediane_pts.to_dict() == pytest.approx({"M1": 0.0, "M2": 40.0, "M3": -10.0}), \
        "l'écart se mesure à la MÉDIANE des taux des mutuelles : ni à leur moyenne, ni au taux tous dossiers confondus"


def test_taux_par_mutuelle_le_delai_est_un_parametre():
    t = mes_controles.taux_par_mutuelle(trois_mutuelles(), delai_max_j=5).set_index("code_mutuelle")
    assert t.taux_tardifs_pct.to_dict() == pytest.approx({"M1": 100.0, "M2": 100.0, "M3": 100.0}), "avec un délai de 5 jours, un dépôt à 9 jours est tardif"


def test_taux_par_mutuelle_sur_les_donnees_du_projet(jeu):
    t = mes_controles.taux_par_mutuelle(jeu["dossiers_maladie"]).set_index("code_mutuelle")
    # les 192 anomalies de MUT-08, réparties sur les 10 mutuelles et rapportées à leurs 42 743 dossiers remboursés
    assert len(t) == 10 and t.nb_tardifs.sum() == 192 and t.nb_rembourses.sum() == 42_743
    # M08 a le plus de dépôts tardifs (28 sur 5 038 remboursés, soit 0,556 %), mais M10 a le taux le plus fort :
    # 22 sur 3 905, soit 0,563 %. Avec tous les dossiers de M10 au dénominateur (4 174), on trouverait 0,527 %.
    assert t.nb_tardifs.idxmax() == "M08" and t.index[0] == "M10"
    assert t.taux_tardifs_pct["M10"] == pytest.approx(100 * 22 / 3905), "taux calculé sur tous les dossiers au lieu des seuls remboursés ?"
    # médiane des dix taux : 0,432 % (milieu entre M06, 0,393 %, et M04, 0,471 %). M10 est 0,132 point au-dessus.
    assert t.ecart_mediane_pts["M10"] == pytest.approx(0.132, abs=0.001)
