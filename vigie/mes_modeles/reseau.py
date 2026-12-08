"""Mission 11 — un premier réseau de neurones : quels employeurs vont cesser de verser leurs cotisations ?

    python -m vigie.mes_modeles.reseau        enchaîne toutes les étapes et affiche le bilan (demande PyTorch)

Les fonctions marquées « FOURNI » sont prêtes. Les autres sont à compléter, dans l'ordre : fenêtres, découpage,
calcul du réseau, pas d'entraînement, arrêt précoce. PyTorch n'est pas installé avec le projet : cette mission se
fait dans le cahier gpu/mission_11_reseau.ipynb. Les trous 1 et 2 n'ont besoin que de numpy.
Données fictives, seuils pédagogiques. Un score ordonne une file d'attente : il ne prouve rien et ne décide rien.
"""
from __future__ import annotations

import copy
import time
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score

from vigie.mes_modeles.donnees import charger

try:                                             # PyTorch est facultatif : sans lui, ce fichier reste lisible et importable
    import torch
    from torch import nn
    ModuleTorch = nn.Module
except ModuleNotFoundError:
    torch, nn, ModuleTorch = None, None, object

LONGUEUR, HORIZON = 12, 6                        # pédagogique : 12 mois observés, défaut cherché dans les 6 mois suivants
PART_VERSEE_MINIMALE, MOIS_DE_SUITE = 0.5, 3     # pédagogique : « défaut » = moins de la moitié du dû, trois mois de suite
JAMAIS = 10 ** 6                                 # numéro de mois donné aux employeurs qui ne font jamais défaut
SERIES = ("taux_de_versement", "retard", "effectif")
ECHELLE_RETARD_J = 100                           # les retards sont divisés par 100 : un réseau apprend mal sur de grands nombres
FIN_ENTRAINEMENT, FIN_VALIDATION = "2023-10", "2024-10"
JEUX, PARTS_DES_EMPLOYEURS = ("entrainement", "validation", "test"), (0.5, 0.2, 0.3)
GRAINE_DU_DECOUPAGE = 0
NEURONES_1, NEURONES_2 = 64, 32                  # taille des deux couches cachées
TAILLE_LOT, PAS_D_APPRENTISSAGE = 256, 1e-3
EPOQUES_MAX, PATIENCE = 40, 4                    # pédagogique
REGLAGES_DU_BOOSTING = {"max_iter": 300, "learning_rate": 0.05}


# ====================================================================================================== FOURNI
def exiger_torch() -> None:
    """FOURNI. Message clair si PyTorch manque, au lieu d'une erreur obscure."""
    if torch is None:
        raise ModuleNotFoundError("PyTorch n'est pas installé ici : ouvrez gpu/mission_11_reseau.ipynb dans Colab, "
                                  "ou installez requirements-dl.txt dans un environnement à part.")


def series_par_employeur() -> tuple[np.ndarray, np.ndarray, list[str]]:
    """FOURNI. Les historiques en tableaux : `series` (nb_employeurs, nb_mois, 3), `debut_defaut` (nb_employeurs,), `mois`.

    series[e, m] contient, pour l'employeur numéro e et le mois numéro m : la part des cotisations dues qui a été
    versée, le retard (divisé par 100) et l'effectif. debut_defaut[e] est le numéro du premier mois d'une suite de
    trois mois sous la moitié du dû, ou JAMAIS. `mois` donne le nom de chaque numéro de mois : mois[0] == "2020-10".
    """
    c = charger("cotisations_mensuelles")
    c["taux_de_versement"] = c.cotisations_versees_dh / c.cotisations_dues_dh
    c["retard"] = c.retard_j / ECHELLE_RETARD_J
    tableaux = [c.pivot(index="id_employeur", columns="mois", values=colonne) for colonne in SERIES]
    series = np.stack([t.to_numpy() for t in tableaux], axis=2).astype("float32")
    sous_la_moitie = tableaux[0].to_numpy() < PART_VERSEE_MINIMALE
    de_suite = np.lib.stride_tricks.sliding_window_view(sous_la_moitie, MOIS_DE_SUITE, axis=1).all(axis=2)
    debut_defaut = np.where(de_suite.any(axis=1), de_suite.argmax(axis=1), JAMAIS)
    return series, debut_defaut, list(tableaux[0].columns)


def rapporter_l_effectif_au_debut(X: np.ndarray) -> np.ndarray:
    """FOURNI. Dans chaque fenêtre, l'effectif est divisé par celui du premier mois : 1,0 = stable, 0,8 = un cinquième en moins."""
    X = X.copy()
    effectif = SERIES.index("effectif")
    X[:, :, effectif] = X[:, :, effectif] / X[:, :1, effectif]
    return X


def score_de_la_regle_simple(X: np.ndarray) -> np.ndarray:
    """FOURNI. La ligne de base, sans modèle : au dernier mois de la fenêtre, plus le retard est long et le versement faible, plus le score est haut."""
    return X[:, -1, SERIES.index("retard")] - X[:, -1, SERIES.index("taux_de_versement")]


def perte_sur(reseau: "nn.Module", x: "torch.Tensor", y: "torch.Tensor") -> float:
    """FOURNI. La perte du réseau sur un jeu entier, sans rien apprendre (sert à mesurer la validation)."""
    reseau.eval()
    with torch.no_grad():
        return float(nn.BCEWithLogitsLoss()(reseau(x), y))


def scores(reseau: "nn.Module", X: np.ndarray) -> np.ndarray:
    """FOURNI. Le score du réseau pour chaque fenêtre, entre 0 et 1 (la sortie du réseau passée par une sigmoïde)."""
    reseau.eval()
    with torch.no_grad():
        return torch.sigmoid(reseau(torch.tensor(X))).numpy()


# ====================================================================================================== À COMPLÉTER
def fenetres(series: np.ndarray, debut_defaut: np.ndarray, longueur: int = LONGUEUR,
             horizon: int = HORIZON) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Découpe les historiques en exemples : ce qu'on a observé pendant `longueur` mois, et ce qui s'est passé APRÈS.

    `series` : (nb_employeurs, nb_mois, nb_series). `debut_defaut` : numéro du mois où le défaut commence, par employeur.
    Pour chaque mois de fin t, du premier possible au dernier possible :
    - la fenêtre va du mois t - longueur + 1 au mois t INCLUS, et pas plus loin ;
    - la cible vaut 1 si le défaut commence du mois t + 1 au mois t + horizon inclus, 0 sinon ;
    - on ne garde que les employeurs dont le défaut n'a pas encore commencé au mois t (debut_defaut > t) ;
    - on s'arrête au dernier t dont les `horizon` mois suivants sont tous connus : t + horizon <= nb_mois - 1.
    Renvoie quatre tableaux, une ligne par exemple : X (n, longueur, nb_series), y (n,) en 0 ou 1,
    employeur (n,) le numéro de l'employeur, fin (n,) le numéro t du dernier mois de la fenêtre.
    Le jour où l'on score un employeur, les mois suivants n'existent pas : une fenêtre qui les contient triche.
    """
    raise NotImplementedError("Mission 11, trou 1 : une boucle sur le mois de fin t ; fenêtre = series[garde, t - longueur + 1:t + 1] ; cible = debut_defaut[garde] <= t + horizon")


def decouper(employeur: np.ndarray, fin: np.ndarray, nb_employeurs: int, fin_entrainement: int, fin_validation: int,
             graine: int = GRAINE_DU_DECOUPAGE) -> np.ndarray:
    """Renvoie, pour chaque fenêtre, « entrainement », « validation », « test » ou « ecarte ».

    Deux précautions à la fois :
    - par EMPLOYEUR : chaque employeur est tiré au sort, une seule fois, dans un des trois groupes JEUX avec les
      proportions PARTS_DES_EMPLOYEURS. Toutes ses fenêtres suivent : deux fenêtres voisines du même employeur se
      ressemblent trop pour que l'une serve à apprendre et l'autre à juger ;
    - par DATE : une fenêtre est de la période « entrainement » si fin < fin_entrainement, « validation » si
      fin < fin_validation, « test » sinon. On prédit toujours l'avenir.
    Une fenêtre est gardée quand le groupe de son employeur et sa période sont les mêmes ; sinon elle est « ecarte ».
    `employeur` et `fin` viennent de fenetres(). Tirage : np.random.default_rng(graine).choice(JEUX, size=..., p=...).
    """
    raise NotImplementedError("Mission 11, trou 2 : un tirage par EMPLOYEUR (rng.choice(JEUX, size=nb_employeurs, p=PARTS_DES_EMPLOYEURS)), np.select sur les dates, puis np.where(groupe == periode, groupe, 'ecarte')")


class Reseau(ModuleTorch):
    """Un réseau dense à deux couches cachées : 36 nombres en entrée (12 mois × 3 séries), un seul nombre en sortie."""

    def __init__(self, nb_entrees: int = LONGUEUR * len(SERIES)) -> None:
        """FOURNI. Trois couches : chacune multiplie ses entrées par des poids et ajoute un biais. Les poids sont tirés au hasard."""
        exiger_torch()
        super().__init__()
        self.couche_1 = nn.Linear(nb_entrees, NEURONES_1)
        self.couche_2 = nn.Linear(NEURONES_1, NEURONES_2)
        self.sortie = nn.Linear(NEURONES_2, 1)

    def forward(self, x: "torch.Tensor") -> "torch.Tensor":
        """Le calcul du réseau, de l'entrée à la sortie. `x` : (nb_fenetres, 12, 3). Renvoie un tenseur (nb_fenetres,).

        1. mettre chaque fenêtre à plat : x.flatten(1) donne (nb_fenetres, 36) ;
        2. couche_1, puis torch.relu (qui remplace les valeurs négatives par 0) ;
        3. couche_2, puis torch.relu ;
        4. sortie, SANS relu ni sigmoïde : un nombre quelconque, que la perte se charge de lire ; puis .squeeze(1)
           pour passer de (nb_fenetres, 1) à (nb_fenetres,).
        Sans relu entre les couches, trois couches n'en valent qu'une : le réseau ne saurait tracer qu'une droite.
        """
        raise NotImplementedError("Mission 11, trou 3 : mettre à plat avec x.flatten(1), deux fois « une couche puis torch.relu », puis self.sortie(x).squeeze(1) sans relu")


def pas_d_entrainement(reseau: "nn.Module", optimiseur: "torch.optim.Optimizer", fonction_de_perte: Callable,
                       x: "torch.Tensor", y: "torch.Tensor") -> float:
    """Un pas d'entraînement sur un lot d'exemples : le réseau se corrige un peu. Renvoie la perte du lot (un float).

    Quatre gestes, toujours les mêmes, pour tous les réseaux. Ils sont donnés ici dans le DÉSORDRE : à vous de les ranger.
    - optimiseur.step()                            bouger chaque poids d'un petit pas, dans le sens que donne son gradient ;
    - perte = fonction_de_perte(reseau(x), y)      calculer la sortie du réseau et mesurer son erreur ;
    - optimiseur.zero_grad()                       effacer les gradients du pas précédent (sinon ils s'additionnent) ;
    - perte.backward()                             calculer le gradient de chaque poids à partir de la perte.
    Puis renvoyer perte.item() : la perte, en nombre ordinaire.
    """
    raise NotImplementedError("Mission 11, trou 4 : les quatre gestes de la docstring, dans le bon ordre (effacer, mesurer, calculer les gradients, bouger), puis return perte.item()")


def entrainer(reseau: "nn.Module", une_epoque: Callable[[], tuple[float, float]], epoques_max: int = EPOQUES_MAX,
              patience: int = PATIENCE) -> pd.DataFrame:
    """Enchaîne les époques et s'arrête quand la perte de VALIDATION ne progresse plus : c'est l'arrêt précoce.

    `une_epoque` est une fonction prête : chaque appel `une_epoque()` fait passer une fois tous les exemples
    d'entraînement dans le réseau et renvoie deux nombres, (perte d'entraînement, perte de validation).
    - À chaque époque, noter une ligne : epoque (1, 2, 3…), perte_entrainement, perte_validation.
    - Si la perte de validation est la plus basse vue jusqu'ici : garder une COPIE de l'état du réseau,
      copy.deepcopy(reseau.state_dict()), et remettre le compteur d'attente à zéro. Sinon : compteur + 1.
    - Arrêter dès que le compteur atteint `patience` (autant d'époques de suite sans progrès), ou après `epoques_max`.
    - À la fin, remettre le réseau dans son meilleur état : reseau.load_state_dict(meilleur_etat).
    Renvoie le journal : un DataFrame, une ligne par époque faite.
    La perte d'entraînement baisse presque toujours : elle ne dit pas si le réseau apprend ou s'il récite.
    """
    raise NotImplementedError("Mission 11, trou 5 : une boucle for sur les époques ; comparer perte_validation à la meilleure ; copy.deepcopy(reseau.state_dict()) ; break ; load_state_dict à la fin")


# ====================================================================================================== NIVEAU 2
def comparer_au_gradient_boosting(entrainement: tuple[np.ndarray, np.ndarray], test: tuple[np.ndarray, np.ndarray],
                                  score_du_reseau: np.ndarray, graine: int = 0) -> dict[str, float]:
    """Niveau 2. Le réseau fait-il mieux qu'un gradient boosting ? Renvoie {"reseau": ..., "gradient_boosting": ...}.

    `entrainement` et `test` sont des couples (X, y) ; `score_du_reseau` est le score du réseau sur les fenêtres du test.
    Les deux valeurs sont des précisions moyennes, average_precision_score(y, score), mesurées sur le MÊME jeu de test.
    Le boosting : HistGradientBoostingClassifier(**REGLAGES_DU_BOOSTING, random_state=graine), entraîné sur
    l'entraînement seulement. Il attend un tableau à deux dimensions : X.reshape(len(X), -1) met chaque fenêtre à plat.
    """
    raise NotImplementedError("Mission 11, trou 6 : fit sur l'entraînement mis à plat, predict_proba(...)[:, 1] sur le test, puis deux average_precision_score avec le même y de test")


# ====================================================================================================== FOURNI
def jeux_de_fenetres(graine: int = GRAINE_DU_DECOUPAGE) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """FOURNI. Enchaîne vos trous 1 et 2 sur les données : {"entrainement": (X, y), "validation": (X, y), "test": (X, y)}."""
    series, debut_defaut, mois = series_par_employeur()
    X, y, employeur, fin = fenetres(series, debut_defaut)
    X = rapporter_l_effectif_au_debut(X)
    jeu = decouper(employeur, fin, len(series), mois.index(FIN_ENTRAINEMENT), mois.index(FIN_VALIDATION), graine)
    return {nom: (X[jeu == nom], y[jeu == nom]) for nom in JEUX}


def une_epoque(reseau: "nn.Module", optimiseur: "torch.optim.Optimizer", entrainement: tuple, validation: tuple,
               hasard: "torch.Generator") -> tuple[float, float]:
    """FOURNI. Une époque : tous les exemples d'entraînement passent une fois, par lots tirés au hasard, un pas par lot.

    Renvoie (perte moyenne d'entraînement pendant l'époque, perte de validation à la fin de l'époque).
    """
    x, y = entrainement
    fonction_de_perte = nn.BCEWithLogitsLoss()
    reseau.train()
    pertes, tailles = [], []
    for lot in torch.randperm(len(x), generator=hasard).split(TAILLE_LOT):
        pertes.append(pas_d_entrainement(reseau, optimiseur, fonction_de_perte, x[lot], y[lot]))
        tailles.append(len(lot))
    return float(np.average(pertes, weights=tailles)), perte_sur(reseau, *validation)


def chaine_complete(graine: int = 0, sortie: Path | None = None, classe_du_reseau: type | None = None) -> dict:
    """FOURNI. Enchaîne vos fonctions : fenêtres, découpage, entraînement avec arrêt précoce, mesure sur le test.

    `graine` fixe le hasard du réseau (poids de départ, ordre des lots) ; le découpage, lui, ne change pas.
    `classe_du_reseau` sert à l'extension : une autre classe de réseau à entraîner à la place de Reseau.
    """
    exiger_torch()
    jeux = jeux_de_fenetres()
    tenseurs = {nom: (torch.tensor(X), torch.tensor(y, dtype=torch.float32)) for nom, (X, y) in jeux.items()}
    torch.manual_seed(graine)
    reseau = (classe_du_reseau or Reseau)()
    optimiseur = torch.optim.Adam(reseau.parameters(), lr=PAS_D_APPRENTISSAGE)
    hasard = torch.Generator().manual_seed(graine)

    def epoque_suivante() -> tuple[float, float]:
        return une_epoque(reseau, optimiseur, tenseurs["entrainement"], tenseurs["validation"], hasard)

    debut = time.perf_counter()
    journal = entrainer(reseau, epoque_suivante)
    secondes_par_epoque = (time.perf_counter() - debut) / len(journal)
    x_test, y_test = jeux["test"]
    score_du_reseau = scores(reseau, x_test)
    mesures = {"regle_simple": float(average_precision_score(y_test, score_de_la_regle_simple(x_test))),
               "reseau": float(average_precision_score(y_test, score_du_reseau))}
    try:
        mesures.update(comparer_au_gradient_boosting(jeux["entrainement"], jeux["test"], score_du_reseau, graine))
    except NotImplementedError:
        pass                                           # niveau 2 pas encore écrit : on s'en passe
    bilan = {"volumes": pd.DataFrame({nom: {"fenetres": len(y), "positives": int(y.sum())} for nom, (X, y) in jeux.items()}).T,
             "journal": journal, "meilleure_epoque": int(journal.epoque[journal.perte_validation.idxmin()]),
             "secondes_par_epoque": round(secondes_par_epoque, 2),
             "precision_moyenne_test": {nom: round(valeur, 3) for nom, valeur in mesures.items()}}
    if sortie is not None:
        sortie.mkdir(parents=True, exist_ok=True)
        journal.to_csv(sortie / "journal_mission_11.csv", index=False)
    return bilan


if __name__ == "__main__":
    resultat = chaine_complete(sortie=Path(__file__).resolve().parents[2] / "resultats")
    print(resultat["volumes"].to_string())
    print(f"\n{len(resultat['journal'])} époques, {resultat['secondes_par_epoque']} s par époque ; "
          f"meilleure époque sur la validation : {resultat['meilleure_epoque']}")
    print(resultat["journal"].round(4).to_string(index=False))
    print("\nPrécision moyenne sur le jeu de test (lu une seule fois) :")
    for nom, valeur in resultat["precision_moyenne_test"].items():
        print(f"  {nom:<20} {valeur}")
