"""Mission 9, niveau 2 : appliquer la méthode aux actes sans identifiant du projet."""
import pandas as pd
import pytest

from vigie.mes_modeles import rapprochement

COLONNES = ["id_pensionne", "id_acte", "sim_nom", "sim_prenom", "sim_date", "score"]
# Des poids ÉGAUX, écrits pour le test : ce ne sont pas ceux que vous apprendrez. Avec eux, une paire passe le seuil de 0,5
# quand la somme de ses trois similarités atteint 2,5.
POIDS = pd.Series({"sim_nom": 5.0, "sim_prenom": 5.0, "sim_date": 5.0, "constante": -12.5})
SEUIL = 0.5


def test_trou_7_sur_un_registre_ecrit_a_la_main(petit_jeu):
    registre = pd.DataFrame({
        "id_acte": ["DC1", "DC2", "DC3", "DC4", "DC5"],
        "nom": ["QETTANI", "ALAOUI", "TAZI", "IDRISSI", "OUALI"],
        "prenom": ["Samira", "Omar", "Zahra", "Hamza", "Ahmed"],
        "date_naissance": pd.to_datetime(["1938-03-25", "1950-06-22", "1944-08-06", "1951-04-09", "1956-01-22"]),
        "date_deces": pd.to_datetime(["2026-01-10"] * 5),
        "id_pensionne": [None, "PN2", None, None, None]})
    pensionnes = pd.DataFrame({
        "id_pensionne": ["PN1", "PN2", "PN3", "PN4", "PN5"],
        "nom": ["KETTANI", "ALAOUI", "TAZI", "EL IDRISSI", "OUALI"],
        "prenom": ["Samira", "Omar", "Zahra", "Hamza", "Khadija"],
        "date_naissance": pd.to_datetime(["1938-03-25", "1950-06-22", "1944-08-06", "1952-04-09", "1956-01-22"]),
        "statut_paiement": ["En paiement", "En paiement", "Clôturé", "En paiement", "En paiement"]})
    pistes = rapprochement.appliquer_au_projet(petit_jeu(registre_deces_fictif=registre, pensionnes=pensionnes), POIDS, SEUIL)
    assert list(pistes.columns) == COLONNES, "les colonnes commencent par l'identifiant de l'objet contrôlé : le pensionné"
    trouvees = set(zip(pistes.id_pensionne, pistes.id_acte))
    assert ("PN2", "DC2") not in trouvees, "l'acte DC2 porte déjà un identifiant : il relève de RET-01, pas d'un rapprochement par nom"
    assert ("PN3", "DC3") not in trouvees, "la pension PN3 est clôturée : on ne cherche que parmi les pensions en paiement"
    # DC5 : même nom et même date, mais Ahmed n'est pas Khadija (similarités 1, 1/3 et 1 : somme 2,33, sous 2,5)
    assert ("PN5", "DC5") not in trouvees
    # DC1 : Q pour K, tout le reste identique (somme 3). DC4 : particule oubliée et année décalée d'un an (somme 2,67).
    assert pistes.id_pensionne.tolist() == ["PN1", "PN4"] and pistes.id_acte.tolist() == ["DC1", "DC4"], "deux pistes, la plus sûre d'abord"
    assert pistes.score.tolist() == pytest.approx([0.924, 0.697], abs=0.005)


def test_trou_7_sur_les_actes_du_projet(jeu):
    pistes = rapprochement.appliquer_au_projet(jeu, POIDS, SEUIL)
    assert list(pistes.columns) == COLONNES and pistes.score.between(SEUIL, 1).all() and pistes.score.is_monotonic_decreasing
    en_paiement = set(jeu["pensionnes"].loc[lambda p: p.statut_paiement == "En paiement", "id_pensionne"])
    assert set(pistes.id_pensionne) <= en_paiement, "on ne cherche que parmi les pensions en paiement"
    # mesuré avec le corrigé : le projet compte 70 actes sans identifiant ; le blocage leur trouve 189 candidates, dont 25 passent
    # le seuil avec les poids du test. En gardant aussi les actes qui portent un identifiant, on en trouverait 63.
    assert len(pistes) == 25, f"{len(pistes)} pistes au lieu de 25 : les actes qui portent déjà un identifiant ont-ils été écartés ?"
    assert not pistes.duplicated(["id_pensionne", "id_acte"]).any()


def test_trou_7_sans_poids_ni_seuil_la_methode_les_apprend(jeu):
    apprises, du_test = rapprochement.appliquer_au_projet(jeu), rapprochement.appliquer_au_projet(jeu, POIDS, SEUIL)
    # mesuré avec le corrigé : 26 pistes avec les poids et le seuil appris (coûts 1 et 20), dont les 25 du test précédent
    assert set(zip(du_test.id_pensionne, du_test.id_acte)) <= set(zip(apprises.id_pensionne, apprises.id_acte)), \
        "avec un seuil choisi pour ne manquer presque aucun décès, on doit retrouver au moins les pistes les plus sûres"
    assert len(apprises) <= 30, f"{len(apprises)} pistes pour 70 actes : le seuil appris laisse passer trop de paires"
