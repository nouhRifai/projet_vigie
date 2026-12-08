"""Deux méthodes statistiques du contrôle en prévoyance sociale, écrites sans dépendance pour être lisibles.

- KaplanMeier : mesurer un délai quand des dossiers ne sont pas encore clos (durées censurées). Fiche 04.
- ChainLadder : estimer ce qu'il reste à payer à partir de la cadence de règlement observée. Fiche 05.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


class KaplanMeier:
    """Estimateur de Kaplan-Meier (1958) de la part des dossiers encore en attente au bout d'une durée donnée.

        km = KaplanMeier().ajuster(durees, clos)      # clos : 1 si le dossier est terminé, 0 s'il est encore en cours
        km.mediane(), km.part_au_dela(90)
    """

    def ajuster(self, durees, clos) -> "KaplanMeier":
        t = pd.DataFrame({"duree": np.asarray(durees, dtype=float), "clos": np.asarray(clos, dtype=int)})
        if len(t) == 0:
            raise ValueError("aucune durée fournie")
        if (t.duree < 0).any():
            raise ValueError("une durée ne peut pas être négative")
        g = t.sort_values("duree").groupby("duree").clos.agg(termines="sum", sortis="count")
        g["a_risque"] = len(t) - g.sortis.cumsum().shift(fill_value=0)
        g["encore_en_attente"] = (1 - g.termines / g.a_risque).cumprod()
        self.courbe = g.reset_index()
        return self

    def mediane(self) -> float:
        """Durée au bout de laquelle la moitié des dossiers sont clos (NaN si ce n'est jamais atteint)."""
        sous = self.courbe[self.courbe.encore_en_attente <= 0.5]
        return float(sous.duree.iloc[0]) if len(sous) else float("nan")

    def part_au_dela(self, duree: float) -> float:
        """Part des dossiers encore en attente après `duree`."""
        avant = self.courbe[self.courbe.duree <= duree]
        return float(avant.encore_en_attente.iloc[-1]) if len(avant) else 1.0


def triangle_liquidation(dossiers: pd.DataFrame, date_arrete, col_origine: str = "date_soins",
                         col_reglement: str = "date_remboursement", col_montant: str = "montant_rembourse_dh") -> pd.DataFrame:
    """Triangle CUMULÉ trimestriel : lignes = trimestre de soins, colonnes = trimestres écoulés jusqu'au règlement.
    Seul ce qui est connu à la date d'arrêté est utilisé ; la partie future du triangle vaut NaN."""
    da = pd.Timestamp(date_arrete)
    d = dossiers[dossiers[col_reglement].notna() & (dossiers[col_reglement] <= da) & (dossiers[col_origine] <= da)].copy()
    o, r = d[col_origine].dt.to_period("Q"), d[col_reglement].dt.to_period("Q")
    d["origine"] = o.astype(str)
    d["developpement"] = (r.dt.year - o.dt.year) * 4 + (r.dt.quarter - o.dt.quarter)
    cumul = d.pivot_table(index="origine", columns="developpement", values=col_montant, aggfunc="sum", fill_value=0.0).cumsum(axis=1)
    n = len(cumul)
    for i in range(n):
        cumul.iloc[i, [j for j in range(cumul.shape[1]) if cumul.columns[j] > n - 1 - i]] = np.nan
    return cumul


class ChainLadder:
    """Méthode Chain Ladder déterministe : facteurs de développement, charge ultime et provision par période d'origine.

        cl = ChainLadder().ajuster(triangle)
        cl.facteurs, cl.resultat, cl.provision_totale
    """

    def ajuster(self, triangle: pd.DataFrame) -> "ChainLadder":
        if triangle.shape[0] < 2 or triangle.shape[1] < 2:
            raise ValueError("un triangle d'au moins 2 périodes d'origine et 2 périodes de développement est nécessaire")
        t, cols = triangle.copy(), list(triangle.columns)
        facteurs = {}
        for a, b in zip(cols[:-1], cols[1:]):
            ok = t[a].notna() & t[b].notna()
            base = t.loc[ok, a].sum()
            facteurs[b] = float(t.loc[ok, b].sum() / base) if ok.any() and base > 0 else 1.0
        plein = t.copy()
        for a, b in zip(cols[:-1], cols[1:]):
            plein[b] = plein[b].fillna(plein[a] * facteurs[b])
        dernier = t.apply(lambda ligne: ligne.dropna().iloc[-1], axis=1)
        self.facteurs = pd.Series(facteurs, name="facteur").round(4)
        self.resultat = pd.DataFrame({"deja_regle": dernier, "charge_ultime": plein[cols[-1]]}).round(0)
        self.resultat["provision"] = self.resultat.charge_ultime - self.resultat.deja_regle
        return self

    @property
    def provision_totale(self) -> float:
        return float(self.resultat.provision.sum())
