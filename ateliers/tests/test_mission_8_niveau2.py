"""Mission 8, niveau 2 : l'onglet « Priorisation » enrichi (fiche du modèle, règles, filtre, téléchargement)."""
import json
import shutil
from pathlib import Path

import pandas as pd
import pytest

from vigie.__main__ import main
from vigie.restitution import tableaux

RACINE = Path(__file__).resolve().parents[2]
APPLICATION = RACINE / "vigie" / "restitution" / "app.py"
FICHIERS = ("priorisation_dossiers.csv", "fiche_modele.json")


@pytest.fixture(scope="module")
def dossier_du_score(tmp_path_factory) -> Path:
    """Ce que « python -m vigie score » écrit, dans un dossier temporaire : 200 dossiers et la fiche du modèle."""
    dossier = tmp_path_factory.mktemp("score")
    assert main(["score", "--sortie", str(dossier)]) == 0
    return dossier


@pytest.fixture(scope="module")
def resultats(dossier_du_score) -> Path:
    """Le dossier resultats/ que lit l'application. Un fichier absent y est déposé ; un fichier présent n'est jamais remplacé."""
    dossier = RACINE / "resultats"
    dossier.mkdir(exist_ok=True)
    for nom in FICHIERS:
        if not (dossier / nom).exists():
            shutil.copy(dossier_du_score / nom, dossier / nom)
    return dossier


def petite_file() -> pd.DataFrame:
    return pd.DataFrame({"id_dossier": ["a", "b", "c", "d"], "code_mutuelle": ["M01", "M02", "M01", "M03"], "score": [0.9, 0.8, 0.7, 0.6]})


def texte_de(onglet) -> str:
    """Tout le texte affiché dans un onglet, quel que soit l'élément choisi (markdown, caption, texte, json, encadré)."""
    morceaux = []
    for genre in ("markdown", "caption", "text", "json", "info", "code"):
        morceaux += [str(element.value) for element in onglet.get(genre)]
    return "\n".join(morceaux)


# ---------------------------------------------------------------- trou 2 : la file et les règles
def test_trou_2_file_avec_regles_sur_quatre_dossiers():
    # MUT-04 signale a et c. MUT-05 signale c, et z qui n'est pas dans la file. Le dossier c est donc signalé deux fois.
    anomalies = {"MUT-04": pd.DataFrame({"id_dossier": ["a", "c"], "trop_verse_dh": [10.0, 20.0]}),
                 "MUT-05": pd.DataFrame({"id_dossier": ["c", "z"]})}
    f = tableaux.file_avec_regles(petite_file(), anomalies)
    assert f.id_dossier.tolist() == ["a", "b", "c", "d"], \
        "même nombre de lignes et même ordre que la file : c, signalé par deux règles, ne doit pas apparaître deux fois, et b et d doivent rester"
    assert f.signale_par_regle.tolist() == [True, False, True, False]
    assert f.regles.tolist() == ["MUT-04", "", "MUT-04, MUT-05", ""], "la colonne « regles » dit quelles règles signalent le dossier"
    assert f.score.tolist() == [0.9, 0.8, 0.7, 0.6] and "trop_verse_dh" not in f.columns, "on n'ajoute que les deux colonnes demandées"


def test_trou_2_un_dossier_en_double_dans_la_file_se_voit():
    double = pd.concat([petite_file(), petite_file().iloc[[0]]])
    try:
        tableaux.file_avec_regles(double, {"MUT-04": pd.DataFrame({"id_dossier": ["a"]})})
    except NotImplementedError:
        raise                                      # trou pas encore écrit
    except Exception:                              # pd.errors.MergeError si la jointure porte validate="one_to_one"
        return
    pytest.fail("le dossier « a » figure deux fois dans la file et aucune erreur n'apparaît : ajoutez validate='one_to_one' à la jointure.",
                pytrace=False)


def test_trou_2_sur_la_file_du_projet(dossier_du_score, lancer):
    file = pd.read_csv(dossier_du_score / "priorisation_dossiers.csv")
    f = tableaux.file_avec_regles(file, {code: lancer(code).anomalies for code in ("MUT-04", "MUT-05")})
    assert len(f) == 200 and f.id_dossier.tolist() == file.id_dossier.tolist(), "200 dossiers, dans l'ordre du score"
    # Mesuré avec le corrigé : 134 des 200 dossiers sont déjà signalés (133 par MUT-04, 1 par MUT-05, aucun par les deux).
    # Les deux tiers de la file redisent donc ce qu'une règle sait déjà ; les 66 autres sont l'apport propre du score.
    # Le score dépend un peu de la version de scikit-learn : on vérifie une fourchette, pas 134 exactement.
    assert 110 <= f.signale_par_regle.sum() <= 160, f"{f.signale_par_regle.sum()} dossiers signalés ; environ 134 attendus"
    assert (f.regles[f.signale_par_regle] != "").all() and (f.regles[~f.signale_par_regle] == "").all()
    assert f.regles.str.contains("MUT-04").sum() > f.regles.str.contains("MUT-05").sum(), "MUT-04 signale bien plus de dossiers de la file que MUT-05"


# ---------------------------------------------------------------- trou 3 : le filtre par mutuelle
def test_trou_3_filtrer_par_mutuelle():
    file = petite_file()
    assert tableaux.filtrer_par_mutuelle(file, ["M01"]).id_dossier.tolist() == ["a", "c"]
    assert tableaux.filtrer_par_mutuelle(file, ["M03", "M02"]).id_dossier.tolist() == ["b", "d"], "l'ordre de la file est conservé"
    assert tableaux.filtrer_par_mutuelle(file, []).id_dossier.tolist() == ["a", "b", "c", "d"], \
        "aucune mutuelle choisie veut dire « pas de filtre » : un écran vide ferait croire qu'il n'y a rien à vérifier"
    assert tableaux.filtrer_par_mutuelle(file, ["M99"]).empty


# ---------------------------------------------------------------- l'onglet, dans l'application lancée par le test
def test_l_onglet_priorisation_est_enrichi(resultats):
    from streamlit.testing.v1 import AppTest
    file, fiche = pd.read_csv(resultats / FICHIERS[0]), json.loads((resultats / FICHIERS[1]).read_text(encoding="utf-8"))
    app = AppTest.from_file(str(APPLICATION), default_timeout=120).run()
    assert not app.exception, f"l'application s'arrête sur une erreur : {[e.value for e in app.exception]}"
    onglet = {o.label: o for o in app.tabs}["Priorisation"]

    texte = texte_de(onglet)                                   # 1. la fiche du modèle : objet, période d'entraînement, limites
    assert fiche["objet"] in texte, "l'objet du modèle, lu dans fiche_modele.json, doit être affiché dans l'onglet"
    for date in fiche["entrainement"]["periode_soins"]:
        assert date in texte, f"la période d'entraînement doit être affichée telle qu'elle est dans la fiche ({date})"
    for limite in fiche["limites"]:
        assert limite in texte, f"chaque limite du modèle doit être affichée ; absente : « {limite} »"

    assert len(onglet.dataframe) >= 1                          # 2. la file, avec la colonne des règles
    tableau = onglet.dataframe[0].value
    assert len(tableau) == len(file) and "signale_par_regle" in tableau.columns, \
        "sans filtre, le tableau montre toute la file, avec la colonne signale_par_regle"

    filtres = [m for m in onglet.multiselect if "utuelle" in m.label]          # 3. le filtre par mutuelle
    assert filtres, "un filtre st.multiselect dont le libellé contient « Mutuelle » est attendu dans l'onglet"
    mutuelle = file.code_mutuelle.iloc[0]
    filtres[0].select(mutuelle).run()
    assert not app.exception, "l'application s'arrête sur une erreur quand on choisit une mutuelle"
    onglet = {o.label: o for o in app.tabs}["Priorisation"]
    tableau = onglet.dataframe[0].value
    assert set(tableau.code_mutuelle) == {mutuelle} and len(tableau) == (file.code_mutuelle == mutuelle).sum(), \
        f"après avoir choisi {mutuelle}, le tableau ne doit montrer que ses dossiers"

    assert len(onglet.get("download_button")) >= 1, "un bouton st.download_button est attendu dans l'onglet, pour la file affichée"
