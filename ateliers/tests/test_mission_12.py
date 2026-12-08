"""Mission 12 — réclamations : des mots-clés au transformeur. Socle : trous 1 à 6.

    python -m pytest ateliers/tests/test_mission_12.py

Les tests des trous 3 et 4 ont besoin de PyTorch (ils sont sautés s'il est absent : faites-les dans Colab). Ils
n'emploient ni téléchargement ni carte graphique : un faux découpeur et un tout petit réseau suffisent à vérifier votre code.
"""
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from vigie.mes_modeles import textes


@pytest.fixture(scope="module")
def rec():
    return textes.reclamations()


def jeux_des_tests(rec) -> pd.Series:
    """Un découpage par formulation propre aux tests (par numéro de formulation), pour ne pas dépendre du trou 1."""
    numero = rec.id_formulation.str[-3:].astype(int) % 20
    return pd.Series(np.where(numero < 11, "entrainement", np.where(numero < 14, "validation", "test")), index=rec.index)


# ---------------------------------------------------------------- trou 1 : une formulation, un seul jeu
def test_trou_1_aucune_formulation_dans_deux_jeux(rec):
    jeu = textes.decouper_par_formulation(rec)
    assert jeu.index.equals(rec.index) and set(jeu.unique()) == {"entrainement", "validation", "test"}
    nb_jeux = jeu.groupby(rec.id_formulation).nunique()
    assert nb_jeux.max() == 1, (f"{int((nb_jeux > 1).sum())} formulations se retrouvent dans plusieurs jeux : un découpage ligne par ligne "
                               "laisse le modèle reconnaître des phrases déjà lues")


def test_trou_1_proportions_et_graine(rec):
    jeu = textes.decouper_par_formulation(rec, parts=(0.55, 0.15, 0.30), graine=0)
    part = rec.id_formulation.groupby(jeu).nunique() / rec.id_formulation.nunique()
    assert part["entrainement"] == pytest.approx(0.55, abs=0.01) and part["validation"] == pytest.approx(0.15, abs=0.01)
    assert textes.decouper_par_formulation(rec, graine=0).equals(jeu), "même graine, même découpage"
    assert not textes.decouper_par_formulation(rec, graine=1).equals(jeu), "une autre graine doit donner un autre découpage"
    assert textes.decouper_par_formulation(rec, parts=(0.8, 0.1, 0.1)).eq("entrainement").mean() > 0.7, "les proportions sont un paramètre"


# ---------------------------------------------------------------- trou 2 : la ligne de base
def test_trou_2_tfidf_fait_mieux_que_les_mots_cles_mais_plafonne(rec):
    jeu = jeux_des_tests(rec)
    e, v = rec[jeu == "entrainement"], rec[jeu == "validation"]
    modele = textes.entrainer_tfidf(e.texte, e.categorie)
    assert [type(etape).__name__ for _, etape in modele.steps] == ["TfidfVectorizer", "LogisticRegression"]
    obtenu = textes.exactitude(v.categorie, modele.predict(v.texte))
    reference = textes.exactitude(v.categorie, textes.mots_cles(v.texte))
    # mesuré avec le corrigé : TF-IDF 0,72 sur ces formulations jamais vues, mots-clés 0,31
    assert obtenu > reference + 0.15, f"TF-IDF {obtenu:.2f}, mots-clés {reference:.2f}"
    assert 0.55 < obtenu < 0.90, f"exactitude de {obtenu:.2f} : attendu autour de 0,72"


# ---------------------------------------------------------------- trou 3 : présenter les textes à PyTorch
class FauxDecoupeur:
    """Remplace le découpeur du modèle : un numéro par mot, complété par des zéros. Aucun téléchargement."""

    def __call__(self, textes_, truncation, max_length, padding, return_tensors):
        import torch
        assert truncation is True and padding == "max_length" and return_tensors == "pt", "arguments du découpeur à revoir (voir la docstring)"
        ids = torch.zeros((len(textes_), max_length), dtype=torch.long)
        for i, t in enumerate(textes_):
            mots = [1 + len(m) % 50 for m in t.split()][:max_length]
            ids[i, :len(mots)] = torch.tensor(mots)
        return {"input_ids": ids, "attention_mask": (ids > 0).long()}


def test_trou_3_jeu_de_textes(rec):
    torch = pytest.importorskip("torch")
    petit = rec.head(6)
    jeu = textes.JeuDeTextes(petit.texte, petit.categorie, FauxDecoupeur(), longueur_max=16)
    assert len(jeu) == 6
    exemple = jeu[2]
    assert set(exemple) == {"input_ids", "attention_mask", "labels"}
    assert exemple["input_ids"].shape == (16,) and exemple["attention_mask"].shape == (16,)
    assert int(exemple["labels"]) == textes.CATEGORIES.index(petit.categorie.iloc[2]), "le numéro d'une catégorie est sa position dans CATEGORIES"
    lot = next(iter(torch.utils.data.DataLoader(jeu, batch_size=4)))
    assert lot["input_ids"].shape == (4, 16) and lot["labels"].shape == (4,)


# ---------------------------------------------------------------- trou 4 : une époque d'entraînement
def petit_reseau_et_lots():
    import torch

    class Petit(torch.nn.Module):                      # même interface qu'un transformeur : il renvoie .loss et .logits
        def __init__(self):
            super().__init__()
            self.plongement, self.sortie = torch.nn.Embedding(10, 8), torch.nn.Linear(8, 3)

        def forward(self, input_ids, attention_mask, labels=None):
            logits = self.sortie(self.plongement(input_ids[:, 0]))             # ici le premier jeton suffit à trouver la réponse
            return SimpleNamespace(logits=logits, loss=None if labels is None else torch.nn.functional.cross_entropy(logits, labels))

    torch.manual_seed(0)
    ids = torch.randint(0, 10, (96, 5))
    lots = [{"input_ids": ids[i:i + 16], "attention_mask": torch.ones_like(ids[i:i + 16]), "labels": ids[i:i + 16, 0] % 3} for i in range(0, 96, 16)]
    return Petit(), lots


def test_trou_4_la_perte_baisse_d_une_epoque_a_l_autre():
    torch = pytest.importorskip("torch")
    modele, lots = petit_reseau_et_lots()
    avant = [p.detach().clone() for p in modele.parameters()]
    optimiseur = torch.optim.Adam(modele.parameters(), lr=0.05)
    pertes = [textes.une_epoque(modele, lots, optimiseur) for _ in range(8)]
    assert all(isinstance(p, float) for p in pertes), "une_epoque renvoie la perte moyenne, un nombre"
    assert any(not torch.equal(a, p) for a, p in zip(avant, modele.parameters())), "les poids n'ont pas bougé : il manque le pas de l'optimiseur"
    assert pertes[-1] < 0.7 * pertes[0], f"la perte ne baisse pas assez : {pertes[0]:.2f} puis {pertes[-1]:.2f}"


def test_trou_4_les_gradients_sont_remis_a_zero_a_chaque_lot():
    torch = pytest.importorskip("torch")
    modele, lots = petit_reseau_et_lots()
    textes.une_epoque(modele, lots, torch.optim.SGD(modele.parameters(), lr=0.0))          # pas nul : les poids ne bougent pas
    obtenu = modele.sortie.weight.grad.clone()
    modele.zero_grad()
    modele(**lots[-1]).loss.backward()                                                     # le gradient du DERNIER lot seul
    assert torch.allclose(obtenu, modele.sortie.weight.grad, atol=1e-6), \
        "à la fin de l'époque, le gradient devrait être celui du dernier lot seul : les gradients s'accumulent, il manque zero_grad()"


# ---------------------------------------------------------------- trou 5 : combien d'exemples faut-il ?
def test_trou_5_courbe_d_apprentissage(rec):
    jeu = jeux_des_tests(rec)
    e, v = rec[jeu == "entrainement"], rec[jeu == "validation"]
    courbe = textes.courbe_tfidf(e, v, [200, 2000, 10 ** 6], graine=0)
    assert list(courbe.columns) == ["taille", "exactitude"] and list(courbe.taille) == [200, 2000, len(e)]
    assert courbe.exactitude.between(0, 1).all()
    assert courbe.exactitude.iloc[1] > courbe.exactitude.iloc[0] + 0.05, "avec dix fois plus d'exemples, l'exactitude doit nettement monter"
    assert textes.courbe_tfidf(e, v, [200], graine=0).equals(courbe.head(1)), "même graine, même échantillon"


# ---------------------------------------------------------------- trou 6 : quelles catégories sont confondues ?
def test_trou_6_tableau_des_erreurs():
    vrai = pd.Series(["A", "A", "A", "B", "B", "C"])
    predit = pd.Series(["A", "A", "B", "B", "C", "C"])
    t = textes.confusion(vrai, predit)
    assert t.loc["A", "A"] == 2 and t.loc["A", "B"] == 1 and t.loc["B", "C"] == 1 and t.loc["C", "C"] == 1
    assert t.sum(axis=1).to_dict() == {"A": 3, "B": 2, "C": 1}, "la somme d'une ligne est le nombre de réclamations de la vraie catégorie"
    assert int(t.to_numpy().sum()) == 6
