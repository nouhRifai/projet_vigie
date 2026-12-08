"""Mission 8 — un onglet « Employeurs » au tableau de bord. Socle : trou 1 et l'onglet.     python -m pytest ateliers/tests/test_mission_8.py

Le premier lancement de l'application par le test prend quelques secondes : elle exécute toute la campagne.
"""
from pathlib import Path

import pandas as pd
import pytest

from vigie.restitution import tableaux

APPLICATION = Path(__file__).resolve().parents[2] / "vigie" / "restitution" / "app.py"
# Les dix premiers du projet, par impayé cumulé : voir test_trou_1_les_dix_employeurs_du_projet.
DIX_PREMIERS = ["EMP0162", "EMP0353", "EMP0259", "EMP0250", "EMP0137", "EMP0136", "EMP0481", "EMP0072", "EMP0407", "EMP0018"]


def petites_anomalies() -> pd.DataFrame:
    """Quatre employeurs signalés par RET-06. E1 l'est sur deux exercices : 300 + 300 = 600 au total."""
    return pd.DataFrame({"id_employeur": ["E1", "E2", "E3", "E1", "E4"], "exercice": [2024, 2025, 2025, 2025, 2025],
                         "impaye_dh": [300.0, 500.0, 400.0, 300.0, 100.0]})


def petits_employeurs() -> pd.DataFrame:
    """E3 manque volontairement : un employeur signalé peut être absent du fichier des employeurs."""
    return pd.DataFrame({"id_employeur": ["E1", "E2", "E4", "E9"], "raison_sociale": ["Alpha", "Bravo", "Delta", "India"],
                         "secteur": ["BTP", "Services", "BTP", "Industrie"], "ville": ["Rabat", "Fès", "Rabat", "Agadir"],
                         "effectif_declare": [10, 20, 30, 40]})


# ---------------------------------------------------------------- trou 1 : les plus gros impayés, par employeur
def test_trou_1_un_employeur_signale_deux_fois_ne_compte_qu_une_fois():
    t = tableaux.dix_plus_gros_impayes(petites_anomalies(), petits_employeurs(), nombre=2)
    assert list(t.columns) == ["id_employeur", "raison_sociale", "secteur", "ville", "nb_exercices", "impaye_dh"]
    # Par employeur : E1 600 (deux exercices), E2 500, E3 400, E4 100. Les deux premiers sont E1 puis E2.
    # En prenant les deux plus grosses LIGNES, on aurait E2 (500) puis E3 (400), et E1 disparaîtrait.
    assert t.id_employeur.tolist() == ["E1", "E2"], "classez les EMPLOYEURS, pas les lignes : additionnez d'abord les impayés de chaque employeur"
    assert t.impaye_dh.tolist() == [600.0, 500.0] and t.nb_exercices.tolist() == [2, 1]
    assert t.raison_sociale.tolist() == ["Alpha", "Bravo"] and t.ville.tolist() == ["Rabat", "Fès"]


def test_trou_1_un_employeur_inconnu_reste_dans_le_classement():
    t = tableaux.dix_plus_gros_impayes(petites_anomalies(), petits_employeurs(), nombre=3)
    # E3 (400 DH) est troisième et n'existe pas dans le fichier des employeurs : il doit rester, sans raison sociale.
    assert t.id_employeur.tolist() == ["E1", "E2", "E3"], "une jointure interne fait disparaître E3, alors que c'est lui qu'il faut regarder"
    assert pd.isna(t.raison_sociale.iloc[2]) and t.impaye_dh.iloc[2] == 400.0
    # Par défaut : dix employeurs au plus. Il n'y en a que quatre ici.
    assert len(tableaux.dix_plus_gros_impayes(petites_anomalies(), petits_employeurs())) == 4


def test_trou_1_un_employeur_en_double_dans_le_fichier_se_voit():
    doubles = pd.concat([petits_employeurs(), petits_employeurs().iloc[[0]].assign(ville="Oujda")])
    try:
        tableaux.dix_plus_gros_impayes(petites_anomalies(), doubles)
    except NotImplementedError:
        raise                                      # trou pas encore écrit
    except Exception:                              # pd.errors.MergeError si la jointure porte validate=
        return
    pytest.fail("E1 figure deux fois dans le fichier des employeurs et aucune erreur n'apparaît : il serait affiché deux fois. "
                "Ajoutez validate='one_to_one' (ou 'many_to_one') à la jointure.", pytrace=False)


def test_trou_1_les_dix_employeurs_du_projet(jeu, lancer):
    anomalies = lancer("RET-06").anomalies
    t = tableaux.dix_plus_gros_impayes(anomalies, jeu["employeurs"])
    # RET-06 signale 50 lignes : 25 employeurs, chacun sur les exercices 2024 et 2025.
    # Les dix plus grosses LIGNES ne concernent que 8 employeurs (EMP0162 et EMP0250 y figurent deux fois).
    assert len(t) == 10 and t.id_employeur.is_unique, "dix employeurs différents sont attendus"
    assert t.id_employeur.tolist() == DIX_PREMIERS, "classement attendu par impayé cumulé, du plus gros au plus petit"
    # Premier : EMP0162, 1 220 514 DH en 2025 et 729 596 DH en 2024, soit 1 950 110 DH. Dixième : EMP0018, 1 007 758 DH.
    assert t.impaye_dh.iloc[0] == pytest.approx(1_950_110) and t.impaye_dh.iloc[-1] == pytest.approx(1_007_758)
    assert (t.nb_exercices == 2).all() and t.impaye_dh.is_monotonic_decreasing
    # À eux dix : 12 823 063 DH, sur les 22 348 583 DH d'impayés signalés par RET-06.
    assert t.impaye_dh.sum() == pytest.approx(12_823_063)
    assert t.raison_sociale.notna().all() and t.secteur.notna().all() and t.ville.notna().all()


# ---------------------------------------------------------------- l'onglet, dans l'application lancée par le test
def test_l_application_a_un_onglet_employeurs(jeu):
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(str(APPLICATION), default_timeout=120).run()
    assert not app.exception, f"l'application s'arrête sur une erreur : {[e.value for e in app.exception]}"
    onglets = {onglet.label: onglet for onglet in app.tabs}
    assert "Employeurs" in onglets, f"aucun onglet « Employeurs » ; onglets trouvés : {list(onglets)}"
    assert {"Synthèse", "Anomalies", "Mutuelles", "Délais de liquidation", "Priorisation"} <= set(onglets), "les onglets existants doivent rester"
    onglet = onglets["Employeurs"]
    assert len(onglet.get("plotly_chart")) >= 1, "l'onglet « Employeurs » doit contenir un graphique (st.plotly_chart)"
    assert len(onglet.dataframe) >= 1, "l'onglet « Employeurs » doit contenir un tableau (st.dataframe) sous le graphique"
    tableau = onglet.dataframe[0].value
    assert len(tableau) == 10, f"le tableau doit montrer les dix employeurs du graphique ; il a {len(tableau)} lignes"
    affiche = set(tableau.astype(str).to_numpy().ravel())
    attendus = jeu["employeurs"].set_index("id_employeur").loc[DIX_PREMIERS]
    for colonne in ("raison_sociale", "secteur", "ville"):
        manquants = set(attendus[colonne]) - affiche
        assert not manquants, f"le tableau doit donner la colonne {colonne} des dix employeurs ; valeurs absentes : {sorted(manquants)}"

    app.sidebar.selectbox[0].select("assurance").run()          # l'onglet ne concerne que la prévoyance
    assert not app.exception, "l'application s'arrête sur une erreur quand on choisit le domaine « assurance »"
    assert "Employeurs" not in [onglet.label for onglet in app.tabs], "l'onglet « Employeurs » n'a pas de sens pour le domaine assurance"
