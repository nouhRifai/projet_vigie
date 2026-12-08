"""Mission 8 — les tableaux que le tableau de bord affiche.

L'application (app.py) affiche ; elle ne calcule pas. Les tableaux se préparent ici, dans de petites fonctions qui
reçoivent des tableaux et en renvoient un : on peut les tester sans ouvrir de navigateur ni simuler de clic.
Un tableau de bord montre ; il ne conclut pas. Données fictives.
"""
from __future__ import annotations

import pandas as pd

NOMBRE_EMPLOYEURS_AFFICHES = 10                  # choix de présentation
REGLES_SUR_DOSSIERS = ("MUT-04", "MUT-05")       # les contrôles dont chaque anomalie est un dossier maladie
SEPARATEUR_DE_REGLES = ", "


def dix_plus_gros_impayes(anomalies: pd.DataFrame, employeurs: pd.DataFrame, nombre: int = NOMBRE_EMPLOYEURS_AFFICHES) -> pd.DataFrame:
    """Les `nombre` employeurs dont l'impayé cumulé est le plus élevé, du plus gros au plus petit.

    `anomalies` : les anomalies de RET-06, une ligne par employeur ET par exercice (id_employeur, exercice, impaye_dh).
    `employeurs` : la table du même nom (id_employeur, raison_sociale, secteur, ville).
    Un employeur signalé sur plusieurs exercices ne compte qu'une fois : on additionne ses impayés signalés
    (choix de présentation, à écrire au-dessus du graphique).
    Colonnes renvoyées, dans cet ordre : id_employeur, raison_sociale, secteur, ville, nb_exercices, impaye_dh.
    Un employeur absent de la table `employeurs` reste dans le classement, sans raison sociale : c'est une anomalie de plus.
    """
    raise NotImplementedError("Mission 8, trou 1 : groupby('id_employeur').agg(...) ; nlargest(nombre, 'impaye_dh') ; merge(how='left', validate='one_to_one')")


def file_avec_regles(file: pd.DataFrame, anomalies: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Niveau 2. La file des dossiers à vérifier, avec deux colonnes qui disent si une règle les signale déjà.

    `file` : une ligne par dossier (colonne id_dossier), dans l'ordre du score.
    `anomalies` : pour chaque code de contrôle, ses anomalies (colonne id_dossier) : {"MUT-04": ..., "MUT-05": ...}.
    - regles              les codes des contrôles qui signalent le dossier, séparés par « , » ; chaîne vide sinon
    - signale_par_regle   True si au moins un contrôle signale le dossier
    Même nombre de lignes et même ordre que `file` : un dossier signalé par deux règles n'apparaît qu'une fois.
    """
    raise NotImplementedError("Mission 8, trou 2 : pd.concat des id_dossier avec leur code ; groupby('id_dossier') pour une ligne par dossier ; merge(how='left', validate='one_to_one')")


def filtrer_par_mutuelle(file: pd.DataFrame, mutuelles: list[str]) -> pd.DataFrame:
    """Niveau 2. Les lignes de la file qui concernent les mutuelles choisies (colonne code_mutuelle), dans le même ordre.

    Une sélection vide veut dire « pas de filtre » : on renvoie toute la file, pas un tableau vide.
    """
    raise NotImplementedError("Mission 8, trou 3 : si la liste est vide, renvoyer la file ; sinon un filtre avec .isin(mutuelles)")
