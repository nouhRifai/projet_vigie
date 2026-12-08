"""Ce que produit un contrôle : un ResultatControle, toujours de la même forme."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum

import pandas as pd


class Gravite(IntEnum):
    """Gravité d'un contrôle. L'ordre numérique sert à trier la synthèse."""

    INFO = 1
    MOYENNE = 2
    ELEVEE = 3
    CRITIQUE = 4

    @property
    def libelle(self) -> str:
        return {1: "Information", 2: "Moyenne", 3: "Élevée", 4: "Critique"}[self.value]


@dataclass(eq=False)             # deux résultats ne se comparent pas : ils contiennent un tableau
class ResultatControle:
    """Résultat d'un contrôle : les lignes en anomalie, plus ce qu'il faut pour la synthèse et l'audit."""

    code: str
    nom: str
    domaine: str
    gravite: Gravite
    anomalies: pd.DataFrame
    enjeu_dh: float | None = None
    duree_s: float = 0.0
    erreur: str | None = None
    parametres: dict = field(default_factory=dict)

    @property
    def nb(self) -> int:
        return len(self.anomalies)

    @property
    def statut(self) -> str:
        if self.erreur:
            return "Erreur"
        return "Anomalies" if self.nb else "Conforme"

    def ligne_synthese(self) -> dict:
        return {"code": self.code, "controle": self.nom, "domaine": self.domaine, "gravite": self.gravite.libelle,
                "statut": self.statut, "nb_anomalies": self.nb, "enjeu_dh": self.enjeu_dh,
                "duree_s": round(self.duree_s, 3), "erreur": self.erreur}
