"""Mission 9 — rapprocher un registre de décès. Socle : trous 1 à 6.     python -m pytest ateliers/tests/test_mission_9.py"""
import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import average_precision_score

from vigie.mes_modeles import rapprochement
from vigie.mes_modeles.donnees import charger

SIMILARITES = ["sim_nom", "sim_prenom", "sim_date"]


@pytest.fixture(scope="module")
def ref(reference):
    """Les paires relues, telles que le corrigé les prépare, les compare, les découpe et les note."""
    return reference("mission_9", parse_dates=["date_naissance_acte", "date_naissance"])


def table(prefixe: str, dates: list) -> pd.DataFrame:
    """Une petite table d'actes (« A ») ou de personnes (« P ») : A1, A2… avec leur date de naissance."""
    identifiant = "id_acte" if prefixe == "A" else "id_personne"
    return pd.DataFrame({identifiant: [f"{prefixe}{i + 1}" for i in range(len(dates))], "date_naissance": pd.to_datetime(dates)})


def en_paires(resultat: pd.DataFrame) -> list[tuple]:
    return sorted(zip(resultat.id_acte, resultat.id_personne))


# ---------------------------------------------------------------- trou 1 : une écriture unique par personne
@pytest.mark.parametrize("a, b, pourquoi", [
    ("Aïcha", "AICHA", "accents et majuscules"),
    ("Lahcène", "lahcene", "accents et majuscules"),
    ("AL-OUARDI", "El Ouardi", "ponctuation et particule"),
    ("EL IDRISSI", "IDRISSI", "particule ajoutée ou oubliée"),
    ("El Mehdi", "Mehdi", "particule ajoutée ou oubliée"),
    ("BEN JELLOUN", "BENJELLOUN", "particule collée"),
    ("AIT TALEB", "AYT-TALEB", "Y et I"),
    ("QETTANI", "KETTANI", "Q et K"),
    ("BENNANI", "BENANI", "lettre doublée"),
    ("OUAZZZANI", "OUAZANI", "lettre triplée"),
    ("Sarra", "Sara", "lettre doublée"),
])
def test_trou_1_deux_graphies_de_la_meme_personne_deviennent_identiques(a, b, pourquoi):
    assert rapprochement.normaliser(a) == rapprochement.normaliser(b), f"« {a} » et « {b} » doivent devenir identiques ({pourquoi})"


@pytest.mark.parametrize("a, b, mauvaise_reponse", [
    ("Said", "Saadia", "retirer les voyelles"),
    ("Rachid", "Rachida", "retirer la dernière lettre"),
    ("Samira", "Salma", "ne garder que le début"),
    ("BENJELLOUN", "BENKIRANE", "ne garder que le début"),
    ("RAMI", "AMRANI", "retirer les voyelles ou trier les lettres"),
    ("SLAOUI", "ALAOUI", "retirer la première lettre"),
    ("ALAOUI", "AOUI", "retirer « AL » au milieu d'un mot : une particule est un mot entier"),
    ("NOURI", "MANSOURI", "ne garder que la fin"),
])
def test_trou_1_deux_noms_differents_restent_distincts(a, b, mauvaise_reponse):
    assert rapprochement.normaliser(a) != rapprochement.normaliser(b), \
        f"« {a} » et « {b} » sont deux noms différents : la normalisation va trop loin ({mauvaise_reponse})"


def test_trou_1_les_exemples_de_la_docstring_et_le_gain_sur_les_paires_relues():
    assert rapprochement.normaliser("El-Idrissi") == "IDRISI" and rapprochement.normaliser(" Ben  Jelloun ") == "BENJELOUN"
    paires = (charger("paires_etiquetees").merge(charger("registre_etat_civil"), on="id_acte", validate="many_to_one")
              .merge(charger("personnes_caisse"), on="id_personne", suffixes=("_acte", ""), validate="many_to_one"))
    identiques = pd.Series(True, index=paires.index)
    for colonne in ("nom", "prenom"):
        identiques &= paires[f"{colonne}_acte"].map(rapprochement.normaliser) == paires[colonne].map(rapprochement.normaliser)
    part_vraies, part_fausses = identiques[paires.meme_personne == 1].mean(), identiques[paires.meme_personne == 0].mean()
    # mesuré avec le corrigé : 66,3 % des vraies paires deviennent identiques (46,7 % avec normaliser_nom du projet) et 7,3 % des fausses.
    # Sans voyelles : 85 % des vraies, mais 9,5 % des fausses. Coupé à quatre lettres : 80 % et 9,2 %.
    assert part_vraies > 0.62, f"{part_vraies:.1%} des vraies paires ont un nom et un prénom identiques après normalisation : il manque une étape"
    assert part_fausses < 0.085, f"{part_fausses:.1%} des FAUSSES paires deviennent identiques : la normalisation confond des personnes différentes"


# ---------------------------------------------------------------- trou 2 : le blocage, et ce qu'il perd
def test_trou_2_blocage_sur_des_dates_ecrites_a_la_main():
    actes = table("A", ["1950-03-05", "1960-07-07", None, "1970-01-31"])
    personnes = table("P", ["1950-03-05",       # P1 : la date de A1                                    -> candidate
                            "1951-03-05",       # P2 : un an d'écart avec A1                            -> candidate
                            "1950-05-03",       # P3 : jour et mois de A1 échangés                      -> candidate
                            "1952-03-05",       # P4 : deux ans d'écart                                 -> non
                            "1950-03-06",       # P5 : le lendemain                                     -> non
                            "1951-05-03",       # P6 : deux erreurs à la fois (échange et année)        -> non
                            "1960-07-07",       # P7 : la date de A2, et 7 juillet reste 7 juillet      -> candidate, une seule fois
                            None,               # P8 : pas de date, comme A3                            -> non
                            "1969-01-31"])      # P9 : un an avant A4                                   -> candidate
    resultat = rapprochement.blocage(actes, personnes)
    assert list(resultat.columns) == ["id_acte", "id_personne"]
    assert not resultat.duplicated().any(), "la paire (A2, P7) répond aux deux règles : elle ne doit figurer qu'une fois"
    paires = en_paires(resultat)
    assert {("A1", "P2"), ("A1", "P3"), ("A4", "P9")} <= set(paires), \
        "le blocage sur la date exacte perd l'année décalée d'un an et le jour et le mois échangés"
    assert ("A3", "P8") not in paires, "deux dates manquantes ne font pas une date commune"
    assert paires == [("A1", "P1"), ("A1", "P2"), ("A1", "P3"), ("A2", "P7"), ("A4", "P9")]
    # le paramètre : sans tolérance sur l'année, il reste la date exacte et l'échange ; avec deux ans, P4 entre
    assert en_paires(rapprochement.blocage(actes, personnes, ecart_annees=0)) == [("A1", "P1"), ("A1", "P3"), ("A2", "P7")]
    assert ("A1", "P4") in en_paires(rapprochement.blocage(actes, personnes, ecart_annees=2))


def test_trou_2_blocage_volume_raisonnable_et_dates_fautives_gardees():
    actes, personnes = charger("registre_etat_civil"), charger("personnes_caisse")
    # d'abord sur un échantillon, pour ne pas saturer la mémoire : 300 actes x 2 000 personnes = 600 000 paires possibles.
    # Mesuré avec le corrigé : 142 paires. Avec la seule année de naissance à un an près : 46 191.
    essai = rapprochement.blocage(actes.sample(300, random_state=0), personnes.sample(2000, random_state=0))
    assert len(essai) < 2000, f"{len(essai)} paires pour 300 actes et 2 000 personnes : ce blocage ne bloque presque rien"
    candidates = rapprochement.blocage(actes, personnes)
    # mesuré avec le corrigé : 14 913 paires (5 par acte) en 0,02 seconde ; la date exacte en donne 4 964
    assert 6000 < len(candidates) < 30_000, f"{len(candidates)} paires candidates ; attendu environ 15 000"
    paires = set(zip(candidates.id_acte, candidates.id_personne))
    # six vraies paires relues dont la date a été mal recopiée : année décalée d'un an, puis jour et mois échangés
    annee_decalee = {("EC00742", "PC10692"), ("EC02170", "PC08182"), ("EC02621", "PC09625")}
    jour_mois_echanges = {("EC02369", "PC09356"), ("EC02032", "PC09120"), ("EC00626", "PC10923")}
    assert annee_decalee <= paires, "le blocage perd des personnes dont l'année de naissance est décalée d'un an"
    assert jour_mois_echanges <= paires, "le blocage perd des personnes dont le jour et le mois de naissance sont échangés"


def test_trou_2_le_blocage_garde_presque_toutes_les_vraies_paires():
    candidates = rapprochement.blocage(charger("registre_etat_civil"), charger("personnes_caisse"))
    rappel = rapprochement.rappel_du_blocage(candidates, charger("paires_etiquetees"))          # fonction fournie
    # mesuré avec le corrigé : 584 vraies paires gardées sur 600, soit 97,3 %. Le blocage sur la date exacte : 534, soit 89,0 %.
    assert rappel > 0.95, f"le blocage ne garde que {rappel:.1%} des vraies paires : il perd les dates mal recopiées"


# ---------------------------------------------------------------- trou 3 : trois similarités, pas une seule
def test_trou_3_comparer_sur_cinq_paires_ecrites_a_la_main():
    jour = pd.Timestamp("1950-03-05")
    paires = pd.DataFrame({
        "nom_acte":            ["ALAOUI", "ALAOUI", "BRAHIM", "TAZI", "SARA"],
        "prenom_acte":         ["KARIM", "KARIM", "OUBAHA", "SAID", "RAMI"],
        "date_naissance_acte": [jour, jour, pd.NaT, jour, jour],
        "nom":                 ["ALAOUI", "ALAOUI", "OUBAHA", "SAIDI", "RAMI"],
        "prenom":              ["KARIM", "HIND", "BRAHIM", "SAID", "SALMA"],
        "date_naissance":      [jour, pd.Timestamp("1951-03-05"), jour, pd.Timestamp("1950-05-03"), pd.Timestamp("1971-12-25")],
    }, index=list("abcde"))
    s = rapprochement.comparer(paires)
    assert list(s.columns) == SIMILARITES and list(s.index) == list("abcde"), "trois colonnes, et l'index des paires"
    # a : tout est identique
    assert s.loc["a"].tolist() == pytest.approx([1, 1, 1])
    # b : même nom, autre prénom (KARIM et HIND n'ont que le I en commun : 2 x 1 / 9), année décalée (2 éléments sur 3)
    assert s.sim_nom["b"] == pytest.approx(1) and s.sim_prenom["b"] == pytest.approx(2 / 9), \
        "une seule similarité sur le nom complet cache qu'ici le nom est identique et le prénom tout autre"
    assert s.sim_date["b"] == pytest.approx(2 / 3)
    # c : nom et prénom inversés sur l'acte, et pas de date sur l'acte
    assert s.sim_nom["c"] == pytest.approx(1) and s.sim_prenom["c"] == pytest.approx(1), "l'acte a inversé le nom et le prénom : il faut essayer les deux sens"
    assert s.sim_date["c"] == pytest.approx(rapprochement.SIMILARITE_DATE_INCONNUE), "date manquante : ni pour ni contre"
    # d : à l'endroit, TAZI/SAIDI = 4/9 et SAID/SAID = 1 (somme 1,44) ; à l'envers, SAID/SAIDI = 8/9 et TAZI/SAID = 1/2 (somme 1,39)
    assert s.sim_nom["d"] == pytest.approx(4 / 9) and s.sim_prenom["d"] == pytest.approx(1), \
        "le sens se choisit pour les deux colonnes à la fois : le prénom de l'acte ne peut pas servir deux fois"
    assert s.sim_date["d"] == pytest.approx(2 / 3)
    # e : inversion et prénom approchant (SARA/SALMA = 6/9), aucune date en commun
    assert s.loc["e"].tolist() == pytest.approx([1, 6 / 9, 0])


def test_trou_3_comparer_sur_les_paires_relues(ref):
    s = rapprochement.comparer(ref[["nom_acte", "prenom_acte", "date_naissance_acte", "nom", "prenom", "date_naissance"]])
    assert not s.isna().any().any(), "aucune similarité ne doit manquer : le modèle ne sait pas lire une valeur manquante"
    for colonne in SIMILARITES:
        ecart = (s[colonne] - ref[colonne]).abs()
        assert ecart.max() < 1e-4, f"{colonne} : {int((ecart >= 1e-4).sum())} paires sur {len(ref)} s'écartent de la valeur attendue"


# ---------------------------------------------------------------- trou 4 : précision et rappel
def test_trou_4_precision_et_rappel_sur_dix_paires():
    scores = pd.Series([0.95, 0.90, 0.80, 0.70, 0.60, 0.50, 0.40, 0.30, 0.20, 0.10], index=list("abcdefghij"))
    verite = pd.Series([1, 1, 0, 1, 1, 0, 0, 1, 0, 0], index=list("abcdefghij"))
    # seuil 0,50 : six paires retenues (a à f), dont quatre vraies ; cinq vraies paires en tout
    m = rapprochement.precision_rappel(scores, verite, 0.50)
    assert set(m) == {"precision", "rappel"}
    assert (m["precision"], m["rappel"]) != pytest.approx((4 / 5, 4 / 6)), "précision et rappel sont inversés"
    assert m["precision"] == pytest.approx(4 / 6), "précision : parmi les paires RETENUES, part des vraies"
    assert m["rappel"] == pytest.approx(4 / 5), "rappel : parmi les VRAIES paires, part des retenues"
    # seuil 0,90 : la paire b, de score 0,90, est retenue (supérieur OU ÉGAL) ; deux retenues, deux vraies sur cinq
    m = rapprochement.precision_rappel(scores, verite, 0.90)
    assert m["precision"] == pytest.approx(1.0) and m["rappel"] == pytest.approx(2 / 5)


# ---------------------------------------------------------------- trou 5 : apprendre sur des personnes, juger sur d'autres
def test_trou_5a_aucune_personne_et_aucun_acte_des_deux_cotes(ref):
    jeux = rapprochement.decouper_par_personne(ref, part_jugement=0.3, graine=0)
    assert jeux.index.equals(ref.index) and set(jeux.unique()) == {"apprentissage", "jugement", "écartée"}
    juge, appris = jeux == "jugement", jeux == "apprentissage"
    des_deux_cotes = set(ref.id_personne[juge]) & set(ref.id_personne[~juge])
    assert not des_deux_cotes, (f"{len(des_deux_cotes)} personnes ont des paires dans le jugement et en dehors : c'est un découpage au hasard "
                                f"des paires, pas des personnes")
    actes_des_deux_cotes = set(ref.id_acte[juge]) & set(ref.id_acte[appris])
    assert not actes_des_deux_cotes, f"{len(actes_des_deux_cotes)} actes servent à la fois à apprendre et à juger : leurs paires d'apprentissage sont à écarter"
    # mesuré avec le corrigé : 1 774 paires pour apprendre, 1 076 pour juger (170 vraies), 750 écartées
    assert ref.id_personne[juge].nunique() == round(0.3 * ref.id_personne.nunique()), "on tire 30 % des PERSONNES"
    assert appris.sum() > 1400 and ref.meme_personne[juge].sum() > 120, "il doit rester de quoi apprendre et de quoi juger"


def test_trou_5a_la_graine_et_la_part():
    paires = pd.DataFrame({"id_acte": [f"A{i // 2}" for i in range(400)], "id_personne": [f"P{i % 100}" for i in range(400)]})
    jeux = rapprochement.decouper_par_personne(paires, part_jugement=0.25, graine=1)
    assert jeux.equals(rapprochement.decouper_par_personne(paires, part_jugement=0.25, graine=1)), "même graine, même découpage"
    assert not jeux.equals(rapprochement.decouper_par_personne(paires, part_jugement=0.25, graine=2)), "autre graine, autre tirage"
    # 100 personnes de 4 paires chacune : 25 personnes au jugement, donc 100 paires exactement
    assert (jeux == "jugement").sum() == 100
    assert paires.id_personne[jeux == "jugement"].nunique() == 25


def test_trou_5b_un_poids_par_similarite_sur_un_cas_evident():
    rng = np.random.default_rng(0)
    y = pd.Series([0, 1] * 100)
    x = pd.DataFrame({"utile": y * 0.8 + rng.random(200) * 0.2, "inutile": rng.random(200)})      # « utile » sépare les deux classes
    poids = rapprochement.apprendre_les_poids(x, y)
    assert list(poids.index) == ["utile", "inutile", "constante"], "un poids par colonne, dans l'ordre, puis la constante"
    assert poids["utile"] > 2 and abs(poids["inutile"]) < 1 and poids["constante"] < 0


def test_trou_5b_les_poids_appris_sur_les_paires_relues(ref):
    appris, juge = ref.jeu == "apprentissage", ref.jeu == "jugement"            # le découpage de référence : ce test ne dépend pas du trou 5a
    poids = rapprochement.apprendre_les_poids(ref.loc[appris, SIMILARITES], ref.meme_personne[appris])
    assert (poids[SIMILARITES] > 0).all() and poids["constante"] < 0, "plus une paire se ressemble, plus son score doit monter"
    score = rapprochement.score_appris(ref[SIMILARITES], poids)                 # fonction fournie
    ecart = (score - ref.score).abs().max()
    assert ecart < 0.02, (f"le score tiré de vos poids s'écarte de {ecart:.2f} du score attendu : LogisticRegression() sans réglage, "
                          f"entraînée sur les seules paires reçues")
    y = ref.meme_personne[juge]
    du_score, de_la_somme = average_precision_score(y, score[juge]), average_precision_score(y, ref.loc[juge, SIMILARITES].sum(axis=1))
    # mesuré sur les paires de jugement : précision moyenne 0,9441 pour le score appris, 0,9442 pour la somme des trois similarités.
    # Sur six graines, l'écart va de -0,0003 à +0,0006. La marge de 0,01 vaut plus de dix fois le plus grand écart mesuré.
    assert du_score > 0.90 and du_score > de_la_somme - 0.01, f"score appris {du_score:.3f}, simple somme {de_la_somme:.3f}"


# ---------------------------------------------------------------- trou 6 : le seuil vient des coûts
def test_trou_6_le_seuil_suit_les_couts_sur_dix_paires():
    scores = pd.Series([0.95, 0.90, 0.80, 0.70, 0.60, 0.50, 0.40, 0.30, 0.20, 0.10], index=list("abcdefghij"))
    verite = pd.Series([1, 1, 0, 1, 1, 0, 0, 1, 0, 0], index=list("abcdefghij"))
    # coûts égaux : au seuil 0,60 on retient a à e, soit 1 fausse alerte (c) et 1 vraie paire manquée (h) : coût 2, le plus bas
    egal = rapprochement.choisir_seuil(scores, verite, cout_faux_positif=1, cout_faux_negatif=1)
    # un décès manqué coûte 10 : il faut descendre jusqu'à h (0,30) ; 3 fausses alertes, aucun manqué : coût 3
    manque_cher = rapprochement.choisir_seuil(scores, verite, cout_faux_positif=1, cout_faux_negatif=10)
    # une fausse alerte coûte 10 : on s'arrête avant c (0,90) ; aucune fausse alerte, 3 manqués : coût 3
    alerte_chere = rapprochement.choisir_seuil(scores, verite, cout_faux_positif=10, cout_faux_negatif=1)
    assert len({egal, manque_cher, alerte_chere}) == 3, "le seuil ne bouge pas quand les coûts changent : c'est un seuil fixe"
    assert manque_cher < egal < alerte_chere, "un décès manqué plus cher doit faire BAISSER le seuil ; une fausse alerte plus chère doit le faire monter"
    assert (egal, manque_cher, alerte_chere) == pytest.approx((0.60, 0.30, 0.90))


def test_trou_6_le_seuil_sur_les_paires_relues(ref, reference):
    appris = ref[ref.jeu == "apprentissage"]
    attendus = reference("mission_9_seuils")        # un seuil par couple de coûts, de la fausse alerte la plus chère au décès manqué le plus cher
    seuils = [rapprochement.choisir_seuil(appris.score, appris.meme_personne, ligne.cout_faux_positif, ligne.cout_faux_negatif)
              for ligne in attendus.itertuples()]
    assert seuils == sorted(seuils, reverse=True) and seuils[0] > seuils[-1], \
        f"plus un décès manqué coûte cher par rapport à une fausse alerte, plus le seuil doit baisser : {seuils}"
    assert all(seuil in set(appris.score) for seuil in seuils), "le seuil se choisit parmi les scores observés"
    assert seuils == pytest.approx(attendus.seuil.tolist(), abs=1e-6), "un autre seuil coûte moins cher que celui que vous rendez"


# ---------------------------------------------------------------- l'ensemble
def test_la_chaine_complete_mesure_ce_qu_elle_trouve():
    b = rapprochement.chaine_complete()
    # mesuré avec le corrigé : 14 913 candidates, rappel du blocage 97,3 % ; sur les paires de jugement, au seuil choisi :
    # précision 92 %, rappel 99 % ; 850 pistes, dont 583 confirmées par les relecteurs
    assert b["paires_candidates"] < 30_000 and b["rappel_du_blocage"] > 0.95
    assert b["paires_jugees"]["rappel"] > 0.96 and b["paires_jugees"]["precision"] > 0.82
    assert 700 <= b["pistes"]["total"] <= 1000 and b["pistes"]["relues_vraies"] >= 570, \
        f"{b['pistes']['total']} pistes dont {b['pistes']['relues_vraies']} confirmées ; attendu environ 850 et 583"
