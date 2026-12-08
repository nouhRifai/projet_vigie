"""Mission 7 — d'une publication à une table vérifiée.

    python -m vigie.mes_modeles.publication        extrait les tableaux du bulletin fictif et vérifie leurs totaux

Un tableau extrait d'un PDF n'est pas encore une donnée : une ligne décalée ou un chiffre mal lu ne se voient pas
à l'œil. Avant de s'en servir, on lui fait passer un contrôle simple : la somme des lignes redonne-t-elle le total
publié ? Les fonctions marquées « FOURNI » sont prêtes. Données fictives, seuils pédagogiques.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from vigie.collecte.publications import extraire_tables, nettoyer_table

BULLETIN = Path(__file__).resolve().parents[2] / "donnees" / "publications" / "bulletin_statistique_fictif.pdf"
LIGNE_TOTAL = "Ensemble"                     # le libellé de la ligne de total, dans ce bulletin
UNITES_ADDITIVES = ("milliers", "MDH")       # pédagogique : les unités de quantité de CE bulletin, à relire pour un autre
TOLERANCE = 0.001                            # pédagogique : écart relatif admis (0,1 %), pour les arrondis de publication


# ====================================================================================================== FOURNI
def tables_du_bulletin(chemin: Path | str = BULLETIN) -> list[pd.DataFrame]:
    """FOURNI. Les tableaux d'une publication, extraits puis nettoyés (en-têtes en première ligne, nombres convertis)."""
    return [nettoyer_table(brute) for brute in extraire_tables(chemin)]


def separer_le_total(table: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """FOURNI. Sépare les lignes de détail et la ligne de total, repérée par son libellé dans la première colonne.

        lignes, total = separer_le_total(table)      # lignes : un DataFrame ; total : une seule ligne (pd.Series)

    Lève une erreur s'il n'y a pas exactement une ligne « Ensemble » : sans total publié, il n'y a rien à vérifier.
    """
    est_total = table.iloc[:, 0].astype("string").str.strip() == LIGNE_TOTAL
    if est_total.sum() != 1:
        raise ValueError(f"{int(est_total.sum())} ligne(s) « {LIGNE_TOTAL} » dans ce tableau : il en faut exactement une")
    return table[~est_total], table[est_total].iloc[0]


def colonnes_additives(table: pd.DataFrame) -> list[str]:
    """FOURNI. Colonnes numériques dont l'en-tête porte une unité de quantité : « Cotisants (milliers) », « Cotisations (MDH) ».

    Des effectifs ou des montants s'additionnent d'un régime à l'autre. Un rapport, un taux ou une moyenne ne
    s'additionnent pas : leurs en-têtes ne portent pas d'unité de quantité. Cette règle vaut pour ce bulletin.
    """
    numeriques = table.select_dtypes("number").columns
    return [c for c in numeriques if str(c).strip().endswith(tuple(f"({unite})" for unite in UNITES_ADDITIVES))]


# ====================================================================================================== À COMPLÉTER
def verifier_totaux(table: pd.DataFrame, tolerance: float = TOLERANCE) -> pd.DataFrame:
    """La somme des lignes redonne-t-elle la ligne « Ensemble » ? Une ligne de résultat par colonne ADDITIVE.

    Colonnes renvoyées, dans cet ordre :
    - colonne            le nom de la colonne vérifiée
    - somme_des_lignes   la somme des lignes de détail (la ligne « Ensemble » n'en fait pas partie)
    - total_publie       la valeur de la ligne « Ensemble »
    - ecart              somme_des_lignes - total_publie
    - conforme           True si la valeur absolue de l'écart ne dépasse pas tolerance × valeur absolue du total publié

    Les colonnes qui ne s'additionnent pas (rapports, taux) ne figurent pas dans le résultat : les vérifier ainsi
    donnerait une fausse alerte. La tolérance couvre les arrondis de publication ; elle est pédagogique.
    """
    raise NotImplementedError("Mission 7, trou 1 : separer_le_total(table), colonnes_additives(table), puis une somme par colonne comparée au total, à la tolérance près")


if __name__ == "__main__":
    for numero, table in enumerate(tables_du_bulletin(), start=1):
        print(f"\nTableau {numero} — colonnes : {', '.join(table.columns)}")
        try:
            print(verifier_totaux(table).to_string(index=False))
        except ValueError as erreur:
            print(f"  pas de vérification possible : {erreur}")
