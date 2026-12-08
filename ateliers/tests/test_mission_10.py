"""Mission 10 — construire un score de risque. Socle : trous 1 à 7.     python -m pytest ateliers/tests/test_mission_10.py"""
import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import average_precision_score, roc_auc_score

from vigie.mes_modeles import score
from vigie.mes_modeles.donnees import charger


@pytest.fixture(scope="module")
def ref(reference):
    r = reference("mission_10", index_col="id_dossier", parse_dates=["date_soins"])
    r["type_acte"] = r.type_acte.astype("category")
    return r


HORS_VARIABLES = ["date_soins", "irregulier", "score_regles", "jeu"]
VARIABLES_DU_TROU_5 = ["montant_engage_dh", "montant_vs_mediane_type", "montant_rond", "ecart_bareme_dh", "delai_depot_j", "type_acte",
                       "actes_adherent_30j", "meme_couple_90j", "anciennete_prestataire_j"]


def jeux_de_reference(ref) -> pd.Series:
    """Le découpage de référence, lu dans le fichier fourni : les tests suivants ne dépendent pas du trou 2."""
    return ref.jeu


def petits_dossiers() -> pd.DataFrame:
    jours = [1, 10, 35, 36, 36, 200, 5, 20]
    return pd.DataFrame({"id_adherent": ["A", "A", "A", "A", "A", "A", "B", "B"], "id_prestataire": ["P1", "P2", "P1", "P1", "P2", "P1", "P2", "P2"],
                         "date_soins": pd.Timestamp("2025-01-01") + pd.to_timedelta(jours, unit="D")},
                        index=pd.Index(list("abcdefgh"), name="id_dossier"))


# ---------------------------------------------------------------- trou 1 : des variables qui ne regardent que le passé
def test_trou_1_valeurs_calculables_a_la_main():
    x = score.variables_du_passe(petits_dossiers())
    assert list(x.index) == list("abcdefgh"), "le résultat doit garder l'index des dossiers"
    # adhérent A : soins aux jours 1, 10, 35, 36, 36 et 200. Au jour 35, seul le jour 10 est dans les 30 jours précédents.
    assert x.actes_adherent_30j.to_dict() == {"a": 0, "b": 1, "c": 1, "d": 2, "e": 2, "f": 0, "g": 0, "h": 1}
    # couple (A, P1) : jours 1, 35, 36 et 200. Au jour 36, les jours 1 et 35 sont dans les 90 jours précédents.
    assert x.meme_couple_90j.to_dict() == {"a": 0, "b": 0, "c": 1, "d": 2, "e": 1, "f": 0, "g": 0, "h": 1}
    # prestataire P1 : premier acte au jour 1 ; prestataire P2 : premier acte au jour 5
    assert x.anciennete_prestataire_j.to_dict() == {"a": 0, "b": 5, "c": 34, "d": 35, "e": 31, "f": 199, "g": 0, "h": 15}


def test_trou_1_un_dossier_futur_ne_change_rien_au_passe():
    d = charger("dossiers_grand")
    d = d[d.statut == "Remboursé"].set_index("id_dossier").sort_values("date_soins", kind="stable").head(30_000)
    passe = d.head(20_000)
    avec_le_futur, sans_le_futur = score.variables_du_passe(d).loc[passe.index], score.variables_du_passe(passe)
    assert avec_le_futur.equals(sans_le_futur[avec_le_futur.columns]), \
        "une variable change quand on ajoute des dossiers POSTÉRIEURS : elle regarde donc le futur"


# ---------------------------------------------------------------- trou 2 : découper dans le temps
def test_trou_2_trois_jeux_ordonnes_dans_le_temps(ref):
    jeux = score.decouper_en_trois(ref.date_soins)
    assert set(jeux.unique()) == {"entrainement", "validation", "test"} and jeux.index.equals(ref.index)
    fin = ref.date_soins.groupby(jeux).agg(["min", "max"])
    assert fin.loc["entrainement", "max"] < fin.loc["validation", "min"] and fin.loc["validation", "max"] < fin.loc["test", "min"]


def test_trou_2_les_bornes_et_les_parametres():
    dates = pd.Series(pd.to_datetime(["2024-12-31", "2025-01-01", "2025-09-30", "2025-10-01"]))
    assert list(score.decouper_en_trois(dates)) == ["entrainement", "validation", "validation", "test"]
    assert list(score.decouper_en_trois(dates, "2025-10-01", "2025-10-02")) == ["entrainement"] * 3 + ["validation"]


# ---------------------------------------------------------------- trou 3 : la ligne de base, ce sont les règles
def test_trou_3_score_des_regles():
    dossiers = pd.DataFrame({"id_prestataire": ["P1", "P2", "P9", "P9"]}, index=pd.Index(["a", "b", "c", "d"], name="id_dossier"))
    anomalies = {"MUT-04": pd.DataFrame({"id_dossier": ["a"]}), "MUT-05": pd.DataFrame({"id_dossier": ["d"]}),
                 "MUT-06": pd.DataFrame({"id_prestataire": ["P9"]})}
    assert score.score_des_regles(dossiers, anomalies).to_dict() == {"a": 1.0, "b": 0.0, "c": 0.5, "d": 1.0}


# ---------------------------------------------------------------- trou 4 : chercher la fuite
def test_trou_4a_auc_par_variable():
    y = pd.Series([0, 0, 0, 1, 1], index=list("abcde"))
    x = pd.DataFrame({"parfaite": [1, 2, 3, 8, 9], "a_l_envers": [9, 8, 7, 2, 1], "inutile": [1, 1, 1, 1, 1], "texte": list("uvwxy")}, index=list("abcde"))
    auc = score.auc_par_variable(x, y)
    assert "texte" not in auc.index, "seules les variables numériques sont mesurées"
    assert auc.to_dict() == {"parfaite": 1.0, "a_l_envers": 1.0, "inutile": 0.5} and auc.iloc[-1] == 0.5


def test_trou_4b_la_fuite_est_ecartee_et_le_reste_est_garde(ref):
    x, y, jeux = ref.drop(columns=HORS_VARIABLES), ref.irregulier, jeux_de_reference(ref)
    gardees = score.ecarter_les_fuites(x, y[jeux == "entrainement"])
    assert len(gardees) >= len(x.columns) - 2, "on n'écarte que ce qui est suspect, pas les variables utiles"
    appris, valide = y[jeux == "entrainement"], y[jeux == "validation"]
    s = score.modele(0).fit(x.loc[appris.index, gardees], appris).predict_proba(x.loc[valide.index, gardees])[:, 1]
    auc = roc_auc_score(valide, s)
    assert auc < 0.96, f"AUC de {auc:.3f} sur la validation : trop beau pour être vrai, une variable contient encore la réponse"
    assert auc > 0.80, f"AUC de {auc:.3f} sur la validation : des variables utiles ont été écartées"


# ---------------------------------------------------------------- trou 5 : régler sur la validation, jamais sur le test
def test_trou_5_un_reglage_par_ligne_mesure_sur_la_validation(ref):
    x, y, jeux = ref[VARIABLES_DU_TROU_5], ref.irregulier, jeux_de_reference(ref)
    grille = [{"max_leaf_nodes": 7, "learning_rate": 0.05}, {"max_leaf_nodes": 31, "learning_rate": 0.05}]
    t = score.regler(x, y, jeux, grille)
    assert len(t) == 2 and {"max_leaf_nodes", "learning_rate", "precision_moyenne_validation"} <= set(t.columns)
    assert t.precision_moyenne_validation.is_monotonic_decreasing, "le meilleur réglage doit venir en premier"
    assert t.precision_moyenne_validation.between(0.45, 0.70).all(), "valeurs attendues autour de 0,55 à 0,59 sur la validation"

    brouille = y.copy()                                   # on renverse les étiquettes du TEST : le réglage ne doit pas bouger
    brouille[jeux == "test"] = 1 - brouille[jeux == "test"]
    assert score.regler(x, brouille, jeux, grille).equals(t), "le réglage change avec les étiquettes du test : le test a donc servi à régler"


# ---------------------------------------------------------------- trou 6 : un chiffre et son intervalle
def test_trou_6_precision_au_rang():
    scores = pd.Series(np.linspace(1, 0, 200), index=range(200))
    y = pd.Series(([1, 1, 1, 0] * 5 + [0] * 180), index=range(200))                 # 15 irréguliers parmi les 20 premiers
    m = score.precision_au_rang(scores, y, k=20, nb_tirages=200, graine=1)
    assert m["precision"] == pytest.approx(0.75) and m["bas"] <= m["precision"] <= m["haut"]
    assert m["haut"] - m["bas"] > 0.05, "l'intervalle doit refléter l'incertitude du rééchantillonnage"
    assert score.precision_au_rang(scores, y, k=20, nb_tirages=200, graine=1) == m, "même graine, même résultat"


# ---------------------------------------------------------------- trou 7 : le seuil vient de la capacité d'audit
def test_trou_7_seuil_par_capacite():
    scores = pd.Series([0.9, 0.1, 0.8, 0.4, 0.7, 0.2])
    seuil = score.seuil_par_capacite(scores, 3)
    assert seuil == pytest.approx(0.7) and (scores >= seuil).sum() == 3
    assert score.seuil_par_capacite(scores, 50) == pytest.approx(0.1), "moins de dossiers que la capacité : on les garde tous"


# ---------------------------------------------------------------- l'ensemble : le modèle doit battre les règles
def test_le_modele_bat_la_ligne_de_base_sur_la_validation(ref):
    x, y = ref.drop(columns=HORS_VARIABLES), ref.irregulier
    jeux = score.decouper_en_trois(ref.date_soins)
    x = x[score.ecarter_les_fuites(x, y[jeux == "entrainement"])]
    meilleur = score.regler(x, y, jeux).precision_moyenne_validation.iloc[0]
    valide = y[jeux == "validation"]
    regles = average_precision_score(valide, ref.score_regles.loc[valide.index])
    assert meilleur > 0.45 and meilleur > 3 * regles, f"modèle {meilleur:.3f}, règles {regles:.3f} sur la validation"
