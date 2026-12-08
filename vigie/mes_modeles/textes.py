"""Mission 12 — classer des réclamations en texte libre : des mots-clés au transformeur ajusté.

Quatre approches sur les mêmes réclamations fictives : mots-clés, comptage de mots (TF-IDF), transformeur pré-entraîné
puis ajusté, et modèle de langage par API. La question de la mission : laquelle comprend une tournure qu'elle n'a
jamais vue ?

Les parties qui emploient un réseau ont besoin de PyTorch et de transformers : elles se font dans le cahier
gpu/mission_12_textes.ipynb (Colab). Le reste fonctionne sans.
Les réclamations sont FICTIVES. Un modèle téléchargé ou un service en ligne ne doit jamais recevoir de texte réel.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline, make_pipeline

from vigie.mes_modeles.donnees import charger

try:
    import torch
    from torch.utils.data import DataLoader, Dataset
except ImportError:                      # PyTorch absent : seules les fonctions sans réseau sont utilisables
    torch, DataLoader, Dataset = None, None, object

MODELE = "almanach/camembert-base"       # un modèle de langue français, pré-entraîné sur de grands volumes de texte
LONGUEUR_MAX, TAILLE_LOT, PAS_APPRENTISSAGE = 128, 32, 3e-5
PARTS = (0.55, 0.15, 0.30)               # entraînement, validation, test — pédagogique
CATEGORIES = ["Défaut d'information", "Délai de remboursement", "Montant de pension contesté", "Montant remboursé contesté",
              "Pension suspendue", "Refus de prise en charge", "Retard de liquidation de pension"]


# ====================================================================================================== FOURNI
def reclamations() -> pd.DataFrame:
    """FOURNI. Les réclamations fictives : texte, catégorie, formulation d'origine, registre, difficulté."""
    return charger("reclamations_longues")


def mots_cles(textes: pd.Series) -> pd.Series:
    """FOURNI. Première approche : les mots-clés du projet (aucun apprentissage). Renvoie la catégorie prédite."""
    from vigie.modeles.client_llm import ClassifieurMotsCles
    return ClassifieurMotsCles().classer(textes).categorie


def exactitude(vrai: pd.Series, predit) -> float:
    """FOURNI. Part des réclamations bien classées."""
    return float((np.asarray(vrai) == np.asarray(predit)).mean())


def appareil() -> str:
    """FOURNI. « cuda » sur une carte graphique (Colab), « mps » sur un Mac récent, « cpu » sinon."""
    if torch.cuda.is_available():
        return "cuda"
    return "mps" if torch.backends.mps.is_available() else "cpu"


def charger_transformeur(nom: str = MODELE):
    """FOURNI. Télécharge le découpeur en jetons et le modèle pré-entraîné, avec une couche de sortie neuve à 7 catégories."""
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    return AutoTokenizer.from_pretrained(nom), AutoModelForSequenceClassification.from_pretrained(nom, num_labels=len(CATEGORIES))


def predire(modele, jeu, cible: str | None = None) -> pd.Series:
    """FOURNI. Catégorie prédite par le réseau pour chaque texte d'un JeuDeTextes."""
    cible = cible or appareil()
    modele.to(cible).eval()
    sorties = []
    with torch.no_grad():
        for lot in DataLoader(jeu, batch_size=4 * TAILLE_LOT):
            sorties.append(modele(input_ids=lot["input_ids"].to(cible), attention_mask=lot["attention_mask"].to(cible)).logits.argmax(1).cpu())
    return pd.Series(np.array(CATEGORIES)[torch.cat(sorties).numpy()], index=jeu.index)


# ====================================================================================================== À COMPLÉTER
def decouper_par_formulation(rec: pd.DataFrame, parts: tuple[float, float, float] = PARTS, graine: int = 0) -> pd.Series:
    """Renvoie, pour chaque réclamation, « entrainement », « validation » ou « test » (même index que `rec`).

    Toutes les réclamations issues d'une même formulation (colonne id_formulation) vont dans le MÊME jeu : on veut
    savoir si un modèle comprend une tournure qu'il n'a jamais vue, pas s'il reconnaît une phrase déjà lue.
    Méthode : mélanger la liste des formulations distinctes (np.random.default_rng(graine).permutation), en donner
    les premières à l'entraînement, les suivantes à la validation, le reste au test, puis reporter sur les lignes.
    """
    raise NotImplementedError("Mission 12, trou 1 : découper la liste des formulations distinctes, puis rec.id_formulation.map(...)")


def entrainer_tfidf(textes: pd.Series, categories: pd.Series) -> Pipeline:
    """Deuxième approche : compter les mots (et les paires de mots), les pondérer, puis une régression logistique.

    Renvoie le pipeline entraîné : TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, strip_accents="unicode", min_df=2)
    suivi de LogisticRegression(max_iter=3000, C=10). C'est la ligne de base : tout réseau doit lui être comparé.
    """
    raise NotImplementedError("Mission 12, trou 2 : make_pipeline(vectoriseur, modele).fit(textes, categories)")


class JeuDeTextes(Dataset):
    """Ce que PyTorch attend pour lire des exemples un par un : une longueur, et l'exemple numéro i.

        jeu = JeuDeTextes(rec.texte, rec.categorie, jetons)
        jeu[0]      {"input_ids": ..., "attention_mask": ..., "labels": ...}

    `jetons` est le découpeur fourni avec le modèle : il transforme un texte en une suite de numéros de jetons.
    """

    def __init__(self, textes: pd.Series, categories: pd.Series, jetons, longueur_max: int = LONGUEUR_MAX):
        self.index = textes.index
        raise NotImplementedError("Mission 12, trou 3a : self.x = jetons(list(textes), truncation=True, max_length=..., padding='max_length', return_tensors='pt') ; self.y = numéros des catégories")

    def __len__(self) -> int:
        return len(self.index)

    def __getitem__(self, i: int) -> dict:
        """L'exemple numéro i : ses jetons, son masque (1 = vrai jeton, 0 = remplissage) et le numéro de sa catégorie."""
        raise NotImplementedError("Mission 12, trou 3b : un dictionnaire à trois clés, « input_ids », « attention_mask » et « labels »")


def une_epoque(modele, lots, optimiseur, cible: str = "cpu") -> float:
    """Fait passer une fois tous les lots dans le réseau en ajustant ses poids ; renvoie la perte moyenne de l'époque.

    Pour chaque lot (un dictionnaire comme ceux de JeuDeTextes, mais avec TAILLE_LOT exemples) :
      1. remettre les gradients à zéro ;
      2. calculer la perte : modele(input_ids=..., attention_mask=..., labels=...).loss, les tenseurs envoyés sur `cible` ;
      3. rétropropager ;
      4. faire un pas de l'optimiseur.
    C'est la boucle de la mission 11 : seul le réseau a changé.
    """
    raise NotImplementedError("Mission 12, trou 4 : la boucle de la mission 11 — zero_grad(), perte, backward(), step() — et la moyenne des pertes")


def courbe_tfidf(entrainement: pd.DataFrame, validation: pd.DataFrame, tailles: list[int], graine: int = 0) -> pd.DataFrame:
    """Combien d'exemples faut-il ? Pour chaque taille, entraîne le TF-IDF sur un échantillon et mesure sur la validation.

    Renvoie une ligne par taille : colonnes « taille » et « exactitude ». Échantillon : entrainement.sample(taille,
    random_state=graine). Une taille plus grande que le jeu d'entraînement est ramenée à sa longueur.
    """
    raise NotImplementedError("Mission 12, trou 5 : une boucle sur les tailles ; entrainer_tfidf sur l'échantillon, exactitude sur la validation")


def confusion(vrai: pd.Series, predit: pd.Series) -> pd.DataFrame:
    """Le tableau des erreurs : une ligne par vraie catégorie, une colonne par catégorie prédite, des effectifs dedans.

    La diagonale compte les réclamations bien classées. La somme d'une ligne est le nombre de réclamations de cette
    catégorie. C'est ce tableau qui dit QUELLES catégories le modèle confond.
    """
    raise NotImplementedError("Mission 12, trou 6 : pd.crosstab(vrai, predit), avec rownames et colnames")


# ====================================================================================================== NIVEAU 2
def exactitude_par(rec: pd.DataFrame, predit: pd.Series, colonne: str = "difficulte") -> pd.Series:
    """Niveau 2. Exactitude par valeur d'une colonne (difficulté, registre, catégorie…), triée de la plus faible à la plus forte.

    `predit` a le même index que `rec`. Sert à savoir OÙ une approche échoue : sur les négations ? les sous-entendus ?
    """
    raise NotImplementedError("Mission 12, trou 7 : comparer predit à rec.categorie, puis une moyenne par groupe")


# ====================================================================================================== FOURNI
def ajuster(modele, jeu_entrainement, jeu_validation, epoques_max: int = 3, patience: int = 1, graine: int = 0) -> list[dict]:
    """FOURNI. Ajuste le transformeur : des époques d'entraînement, et un arrêt dès que la validation ne progresse plus.

    Renvoie le journal : une ligne par époque (perte d'entraînement, exactitude sur la validation). Le meilleur état
    est restauré à la fin. Emploie votre fonction une_epoque.
    """
    cible = appareil()
    modele.to(cible)
    optimiseur = torch.optim.AdamW(modele.parameters(), lr=PAS_APPRENTISSAGE, weight_decay=0.01)
    vrai = pd.Series(np.array(CATEGORIES)[jeu_validation.y.numpy()], index=jeu_validation.index)
    journal, meilleure, etat, sans_progres = [], -1.0, None, 0
    for epoque in range(epoques_max):
        lots = DataLoader(jeu_entrainement, batch_size=TAILLE_LOT, shuffle=True, generator=torch.Generator().manual_seed(100 * graine + epoque))
        perte = une_epoque(modele, lots, optimiseur, cible)
        valeur = exactitude(vrai, predire(modele, jeu_validation, cible))
        journal.append({"epoque": epoque + 1, "perte_entrainement": round(perte, 4), "exactitude_validation": round(valeur, 4)})
        print(journal[-1])
        if valeur > meilleure:
            meilleure, sans_progres = valeur, 0
            etat = {nom: poids.detach().cpu().clone() for nom, poids in modele.state_dict().items()}
        else:
            sans_progres += 1
            if sans_progres >= patience:
                break
    modele.load_state_dict(etat)
    return journal
