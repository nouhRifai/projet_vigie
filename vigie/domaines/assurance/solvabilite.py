"""Deux contrôles prudentiels sur les états trimestriels d'entreprises d'assurance fictives. Seuils PÉDAGOGIQUES."""
from __future__ import annotations

from vigie.noyau.controle import Controle, enregistrer
from vigie.noyau.resultat import Gravite


@enregistrer
class MargeDeSolvabilite(Controle):
    code = "ASS-01"
    nom = "Marge de solvabilité insuffisante"
    domaine = "assurance.solvabilite"
    gravite = Gravite.CRITIQUE
    tables = ("etats_prudentiels",)
    parametres_defaut = {"seuil_pct": 100.0}

    def verifier(self, jeu):
        e = jeu["etats_prudentiels"]
        e["taux_couverture_pct"] = (100 * e.marge_constituee_mdh / e.marge_requise_mdh).round(1)
        x = e[e.taux_couverture_pct < self.p.seuil_pct]
        return x[["code_entreprise", "periode", "marge_requise_mdh", "marge_constituee_mdh", "taux_couverture_pct"]]

    def detail(self, ligne):
        return f"marge couverte à {ligne.taux_couverture_pct} %"

    def enjeu(self, anomalies):
        dernier = anomalies.sort_values("periode").groupby("code_entreprise").tail(1)
        return 1e6 * (dernier.marge_requise_mdh - dernier.marge_constituee_mdh).sum()


@enregistrer
class DepotTardif(Controle):
    code = "ASS-02"
    nom = "État prudentiel déposé en retard"
    domaine = "assurance.solvabilite"
    gravite = Gravite.MOYENNE
    tables = ("etats_prudentiels",)
    parametres_defaut = {"tolerance_j": 0}

    def verifier(self, jeu):
        e = jeu["etats_prudentiels"]
        e["retard_j"] = (e.date_depot - e.date_limite_depot).dt.days
        x = e[e.retard_j > self.p.tolerance_j]
        return x[["code_entreprise", "periode", "date_limite_depot", "date_depot", "retard_j"]]

    def detail(self, ligne):
        return f"{ligne.retard_j} jours de retard"
