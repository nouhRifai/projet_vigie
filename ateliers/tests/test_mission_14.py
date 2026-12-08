"""Mission 14 — mortalité observée et engagements. Tout est du socle : trous 1 à 5.     python -m pytest ateliers/tests/test_mission_14.py"""
import numpy as np
import pandas as pd
import pytest

from vigie.domaines.prevoyance import actuariat
from vigie.mes_modeles import mortalite

DEBUT, FIN = pd.Timestamp("2025-10-01"), pd.Timestamp("2026-09-29")


def petits_pensionnes() -> pd.DataFrame:
    return pd.DataFrame({
        "id_pensionne": ["P1", "P2", "P3", "P4", "P5", "P6", "P7"],
        "date_naissance": pd.to_datetime(["1950-10-01", "1950-10-02", "1960-01-01", "1940-05-05", "1935-06-15", "1965-09-30", "1945-03-03"]),
        "date_liquidation": pd.to_datetime(["2010-10-01", "2011-01-01", "2026-01-15", "2000-06-01", "1995-07-01", "2025-10-01", "2005-04-01"]),
    })


def petit_registre() -> pd.DataFrame:
    return pd.DataFrame({
        "id_acte": ["D1", "D2", "D3", "D4", "D5", "D6", "D7"],
        "id_pensionne": ["P2", "P3", "P4", "P5", "P7", None, None],                    # D6 et D7 : actes sans identifiant
        "date_deces": pd.to_datetime(["2026-09-29", "2026-06-01", "2025-09-30", "2026-09-30", "2025-10-01", "2026-02-02", "2026-03-03"]),
    })


def petite_table() -> pd.DataFrame:
    """Une table de mortalité inventée pour le calcul de tête : à l'âge x, qx vaut x millièmes."""
    return pd.DataFrame({"age": range(60, 96), "qx": [age / 1000 for age in range(60, 96)]})


# ---------------------------------------------------------------- trou 1 : qui est exposé, qui est décédé
def test_trou_1_exposes_et_deces_sur_sept_pensionnes():
    e = mortalite.exposes_et_deces(petits_pensionnes(), petit_registre(), DEBUT, FIN)
    assert e.index.name == "id_pensionne" and list(e.columns) == ["age", "decede"]
    # P3 : pension liquidée en janvier 2026, après le début. P4 : décédé le 30 septembre 2025, la veille du début.
    assert "P3" not in e.index, "P3 est entré pendant la période : il n'était pas présent au début, ni lui ni son décès ne comptent"
    assert "P4" not in e.index, "P4 est décédé avant le début de la période : il n'était plus exposé"
    assert "P1" in e.index, "un pensionné vivant doit rester dans le tableau : une jointure interne ne garde que les décédés"
    assert list(e.index) == ["P1", "P2", "P5", "P6", "P7"], "P6, liquidé le jour même du début, est présent au début"
    # P1 a 75 ans le jour du début (né un 1er octobre) ; P2, né le lendemain, n'a encore que 74 ans.
    assert e.age.to_dict() == {"P1": 75, "P2": 74, "P5": 90, "P6": 60, "P7": 80}, "âge révolu au DÉBUT de la période"
    # P2 décède le dernier jour, P7 le premier : les deux bornes comptent. P5 décède le lendemain de la fin : pas dans la période.
    assert e.decede.to_dict() == {"P1": False, "P2": True, "P5": False, "P6": False, "P7": True}


def test_trou_1_deux_actes_pour_le_meme_pensionne_se_voient():
    registre = pd.concat([petit_registre(), pd.DataFrame({"id_acte": ["D8"], "id_pensionne": ["P2"], "date_deces": pd.to_datetime(["2026-01-01"])})])
    try:
        mortalite.exposes_et_deces(petits_pensionnes(), registre, DEBUT, FIN)
    except NotImplementedError:
        raise                                      # trou pas encore écrit
    except Exception:                              # pd.errors.MergeError si la jointure porte validate="one_to_one"
        return
    pytest.fail("deux actes de décès sont rattachés à P2 et aucune erreur n'apparaît : P2 est compté deux fois parmi les exposés, "
                "ou l'un des actes est ignoré en silence. Ajoutez validate='one_to_one' à la jointure.", pytrace=False)


def test_trou_1_sur_les_donnees_du_projet(jeu):
    registre = jeu["registre_deces_fictif"]
    debut, fin = mortalite.periode_du_registre(registre)
    assert (debut, fin) == (DEBUT, FIN)
    e = mortalite.exposes_et_deces(jeu["pensionnes"], registre, debut, fin)
    # 9 330 pensionnés ; 1 266 pensions liquidées après le 1er octobre 2025 ; restent 8 064 présents au début.
    assert len(e) == 8064, "9 330 lignes : les pensions liquidées pendant la période ont été comptées comme exposées"
    # 404 actes : 70 sans identifiant, 334 rattachés. 10 des 334 concernent une pension liquidée pendant la période : 324.
    assert e.decede.sum() == 324, "334 : des décès de pensionnés absents au début sont comptés ; les décès et les exposés ne viennent plus de la même population"
    assert (e.age.min(), e.age.max()) == (60, 107)


# ---------------------------------------------------------------- trou 2 : décès observés et attendus par tranche
def test_trou_2_observes_et_attendus_sur_cinq_personnes():
    exposes = pd.DataFrame({"age": [64, 66, 66, 69, 92], "decede": [False, True, False, False, True]},
                           index=pd.Index(list("abcde"), name="id_pensionne"))
    t = mortalite.observes_et_attendus(exposes, petite_table())
    assert list(t.columns) == ["exposes", "deces_observes", "deces_attendus"] and t.index.name == "tranche_age"
    assert list(t.index) == ["moins de 65 ans", "65 à 69 ans", "70 à 74 ans", "75 à 79 ans", "80 à 84 ans", "85 à 89 ans", "90 ans et plus"], \
        "toutes les tranches doivent figurer, même vides"
    assert t.exposes.tolist() == [1, 3, 0, 0, 0, 0, 1] and t.deces_observes.tolist() == [0, 1, 0, 0, 0, 0, 1]
    # qx = âge / 1000. Tranche 65 à 69 ans : 0,066 + 0,066 + 0,069 = 0,201. Avec le qx de 65 ans pour tous : 0,195.
    assert t.deces_attendus.tolist() == pytest.approx([0.064, 0.201, 0, 0, 0, 0, 0.092]), \
        "chaque personne garde le qx de son âge ; on ne prend pas un qx unique pour la tranche"


def test_trou_2_la_duree_et_les_bornes_sont_des_parametres():
    exposes = pd.DataFrame({"age": [64, 66, 66, 69, 92], "decede": [False, True, False, False, True]})
    # Sur une année : 0,064 + 0,066 + 0,066 + 0,069 + 0,092 = 0,357 décès attendus. Sur une demi-année : la moitié.
    assert mortalite.observes_et_attendus(exposes, petite_table(), duree_annees=0.5).deces_attendus.sum() == pytest.approx(0.1785), \
        "qx est une probabilité ANNUELLE : il faut la ramener à la durée de la période"
    t = mortalite.observes_et_attendus(exposes, petite_table(), bornes=(66, 90))
    assert list(t.index) == ["moins de 66 ans", "66 à 89 ans", "90 ans et plus"] and t.exposes.tolist() == [1, 3, 1]


def test_trou_2_un_age_en_double_dans_la_table_se_voit():
    exposes = pd.DataFrame({"age": [64, 66], "decede": [False, True]})
    table = pd.concat([petite_table(), pd.DataFrame({"age": [66], "qx": [0.5]})])
    try:
        mortalite.observes_et_attendus(exposes, table)
    except NotImplementedError:
        raise                                      # trou pas encore écrit
    except Exception:                              # pd.errors.MergeError si la jointure porte validate="many_to_one"
        return
    pytest.fail("la table contient deux lignes pour 66 ans et aucune erreur n'apparaît : la même personne est comptée deux fois, "
                "ou un qx est pris au hasard. Ajoutez validate='many_to_one' à la jointure.", pytrace=False)


# ---------------------------------------------------------------- trou 3 : un rapport et son intervalle
def test_trou_3_rapport_et_intervalle_calcules_de_tete():
    observes, attendus = pd.Series([100, 400, 1], index=list("abc")), pd.Series([100.0, 500.0, 2.0], index=list("abc"))
    r = mortalite.rapport_observe_attendu(observes, attendus, z=2)
    assert list(r.columns) == ["rapport", "bas", "haut"] and list(r.index) == list("abc")
    assert r.rapport.tolist() == pytest.approx([1.0, 0.8, 0.5])
    # a : 100 ± 2 × 10, divisé par 100.   b : 400 ± 2 × 20, divisé par 500.   c : 1 ± 2 × 1 donne −1, ramené à 0.
    assert r.bas.tolist() == pytest.approx([0.8, 0.72, 0.0]), "la marge vient de la racine des décès OBSERVÉS ; une borne négative est ramenée à 0"
    assert r.haut.tolist() == pytest.approx([1.2, 0.88, 1.5])
    largeur_relative = (r.haut - r.bas) / r.rapport
    assert largeur_relative["b"] == pytest.approx(largeur_relative["a"] / 2), "quatre fois plus de décès : un intervalle deux fois plus étroit"


def test_trou_3_le_niveau_de_l_intervalle_est_un_parametre():
    observes, attendus = pd.Series([100]), pd.Series([100.0])
    a_90 = mortalite.rapport_observe_attendu(observes, attendus)
    # Par défaut, 90 % : 100 ± 1,645 × 10.   À 95 % : 100 ± 1,960 × 10.
    assert (a_90.bas[0], a_90.haut[0]) == pytest.approx((0.8355, 1.1645))
    a_95 = mortalite.rapport_observe_attendu(observes, attendus, z=mortalite.Z_95)
    assert (a_95.bas[0], a_95.haut[0]) == pytest.approx((0.804, 1.196)), "un intervalle à 95 % est plus large qu'un intervalle à 90 %"


# ---------------------------------------------------------------- trou 4 : la table ajustée
def test_trou_4_table_ajustee():
    table = pd.DataFrame({"age": [60, 80, 100, 110], "qx": [0.01, 0.1, 0.6, 1.0]})
    moitie = mortalite.table_ajustee(table, 0.5)
    assert list(moitie.columns) == ["age", "qx"] and moitie.age.tolist() == [60, 80, 100, 110]
    assert moitie.qx.tolist() == pytest.approx([0.005, 0.05, 0.3, 0.5])
    assert mortalite.table_ajustee(table, 2).qx.tolist() == pytest.approx([0.02, 0.2, 1.0, 1.0]), "une probabilité ne dépasse jamais 1"
    assert table.qx.tolist() == [0.01, 0.1, 0.6, 1.0], "la table reçue a été modifiée : la comparaison avant / après n'est plus possible"


# ---------------------------------------------------------------- trou 5 : ce que la table fait dire au bilan
@pytest.fixture(scope="module")
def structure(jeu):
    return actuariat.structure_par_age(jeu["affilies"], jeu["pensionnes"], jeu.date_arrete)


def test_trou_5_mesures_avec_la_table_du_projet(jeu, structure):
    m = mortalite.mesures_du_regime(structure, jeu["table_mortalite_fictive"], jeu.parametres)
    assert set(m) == {"engagements_mdh", "prefinancement_pct", "premier_deficit", "horizon_viabilite"}
    # 18 135,7 MDH d'engagements ; 8 000 MDH de réserves, soit 44,1 %. 2035 et 2049 : les années de tests/test_prevoyance.py.
    assert m["engagements_mdh"] == pytest.approx(18135.7) and m["prefinancement_pct"] == pytest.approx(44.1)
    assert (m["premier_deficit"], m["horizon_viabilite"]) == (2035, 2049), "ne confondez pas premier déficit (2035) et épuisement des réserves (2049)"


def test_trou_5_la_table_recue_et_l_horizon_comptent(jeu, structure):
    # Une table inventée, bien plus dure : 5 % de décès par an à tout âge. Moins d'années de pension à payer :
    # les engagements tombent de 18 135,7 à 13 466,5 MDH (valeur mesurée avec le corrigé).
    dure = pd.DataFrame({"age": range(111), "qx": [0.05] * 110 + [1.0]})
    m = mortalite.mesures_du_regime(structure, dure, jeu.parametres)
    assert m["engagements_mdh"] == pytest.approx(13466.5, rel=1e-3), "les mesures doivent être calculées avec la table REÇUE"
    # Sur 10 ans de projection, les réserves ne s'épuisent pas (elles tiennent jusqu'en 2049) : None.
    court = mortalite.mesures_du_regime(structure, jeu["table_mortalite_fictive"], jeu.parametres, horizon=10)
    assert court["horizon_viabilite"] is None and court["premier_deficit"] == 2035


# ---------------------------------------------------------------- l'ensemble, sur les données du projet
def test_l_ensemble_un_rapport_un_intervalle_et_un_effet_mesure():
    r = mortalite.chaine_complete()
    ensemble, grands_ages = r["tranches"].loc["Ensemble"], r["tranches"].loc["90 ans et plus"]
    # 8 064 exposés, 324 décès observés, 354,8 attendus : rapport 0,913. Racine de 324 = 18 : 324 ± 1,645 × 18, soit de 0,830 à 0,997.
    assert (ensemble.exposes, ensemble.deces_observes) == (8064, 324) and ensemble.deces_attendus == pytest.approx(354.8, abs=0.1)
    assert (ensemble.rapport, ensemble.bas, ensemble.haut) == pytest.approx((0.913, 0.830, 0.997), abs=0.001)
    # 90 ans et plus : 265 exposés, 44 décès pour 72,1 attendus. L'écart le plus net du tableau, et une question de contrôle.
    assert (grands_ages.exposes, grands_ages.deces_observes) == (265, 44) and grands_ages.deces_attendus == pytest.approx(72.1, abs=0.1)
    regime = r["regime"]
    # Table inchangée : 18 135,7 MDH. Avec le coefficient 0,913 : 18 699,2 MDH, soit 3,1 % de plus. Réserves épuisées en 2049 dans tous les cas.
    assert regime.engagements_mdh.tolist() == pytest.approx([18135.7, 19289.7, 18699.2, 18157.3], rel=1e-3)
    assert regime.horizon_viabilite.tolist() == [2049] * 4
    # À 95 %, la borne haute passe à 1,013 : la conclusion ne doit pas dépendre d'un niveau choisi par convention.
    assert mortalite.chaine_complete(z=mortalite.Z_95)["tranches"].loc["Ensemble", "haut"] == pytest.approx(1.013, abs=0.001)
