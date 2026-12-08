"""Contrôles des mutuelles et de l'assurance maladie. Barèmes et seuils PÉDAGOGIQUES ; mutuelles fictives."""
from __future__ import annotations

import pandas as pd

from vigie.noyau.controle import Controle, enregistrer
from vigie.noyau.resultat import Gravite


def ratios(comptes: pd.DataFrame) -> pd.DataFrame:
    """Indicateurs par mutuelle et exercice : prestations/cotisations, frais de gestion, résultat, réserves."""
    c = comptes.copy()
    c["prestations_sur_cotisations_pct"] = (100 * c.prestations_kdh / c.cotisations_kdh).round(1)
    c["frais_gestion_pct"] = (100 * c.frais_gestion_kdh / c.cotisations_kdh).round(1)
    c["resultat_technique_kdh"] = (c.cotisations_kdh - c.prestations_kdh - c.frais_gestion_kdh).round(1)
    c["reserves_en_mois_de_prestations"] = (12 * c.reserves_kdh / c.prestations_kdh).round(1)
    return c


@enregistrer
class EquilibreTechnique(Controle):
    code = "MUT-01"
    nom = "Prestations supérieures aux cotisations"
    domaine = "prevoyance.mutuelles"
    gravite = Gravite.ELEVEE
    tables = ("comptes_mutuelles",)
    parametres_defaut = {"seuil_pct": 100.0}

    def verifier(self, jeu):
        r = ratios(jeu["comptes_mutuelles"])
        x = r[(r.exercice == r.exercice.max()) & (r.prestations_sur_cotisations_pct > self.p.seuil_pct)]
        return x[["code_mutuelle", "exercice", "cotisations_kdh", "prestations_kdh", "prestations_sur_cotisations_pct",
                  "reserves_en_mois_de_prestations"]]

    def detail(self, ligne):
        return f"prestations = {ligne.prestations_sur_cotisations_pct} % des cotisations"


@enregistrer
class FraisDeGestion(Controle):
    code = "MUT-02"
    nom = "Frais de gestion élevés"
    domaine = "prevoyance.mutuelles"
    gravite = Gravite.MOYENNE
    tables = ("comptes_mutuelles",)
    parametres_defaut = {"seuil_pct": 15.0}

    def verifier(self, jeu):
        r = ratios(jeu["comptes_mutuelles"])
        x = r[(r.exercice == r.exercice.max()) & (r.frais_gestion_pct > self.p.seuil_pct)]
        return x[["code_mutuelle", "exercice", "cotisations_kdh", "frais_gestion_kdh", "frais_gestion_pct"]]

    def detail(self, ligne):
        return f"frais de gestion = {ligne.frais_gestion_pct} % des cotisations"


@enregistrer
class DelaisDeRemboursement(Controle):
    code = "MUT-03"
    nom = "Délai médian de remboursement trop long"
    domaine = "prevoyance.mutuelles"
    gravite = Gravite.MOYENNE
    tables = ("dossiers_maladie",)
    parametres_defaut = {"delai_max_j": 45}

    def verifier(self, jeu):
        d = jeu["dossiers_maladie"]
        d = d[d.statut == "Remboursé"].assign(delai_j=lambda x: (x.date_remboursement - x.date_depot).dt.days)
        g = d.groupby("code_mutuelle").delai_j.agg(nb_dossiers="count", delai_median_j="median",
                                                  delai_p90_j=lambda s: s.quantile(0.9)).reset_index()
        return g[g.delai_median_j > self.p.delai_max_j]

    def detail(self, ligne):
        return f"médiane {ligne.delai_median_j:.0f} j, 9 dossiers sur 10 réglés en {ligne.delai_p90_j:.0f} j"


@enregistrer
class SurRemboursement(Controle):
    code = "MUT-04"
    nom = "Remboursement supérieur au barème"
    domaine = "prevoyance.mutuelles"
    gravite = Gravite.ELEVEE
    tables = ("dossiers_maladie",)
    parametres_defaut = {"tolerance_dh": 1.0}

    def verifier(self, jeu):
        d = jeu["dossiers_maladie"]
        d = d[d.statut == "Remboursé"].copy()
        d["montant_bareme_dh"] = (d.montant_engage_dh * d.taux_bareme).round(2)
        d["trop_verse_dh"] = (d.montant_rembourse_dh - d.montant_bareme_dh).round(2)
        x = d[d.trop_verse_dh > self.p.tolerance_dh]
        return x[["id_dossier", "code_mutuelle", "id_adherent", "type_acte", "montant_engage_dh", "montant_bareme_dh",
                  "montant_rembourse_dh", "trop_verse_dh"]]

    def detail(self, ligne):
        return f"+{ligne.trop_verse_dh:,.0f} DH par rapport au barème"

    def enjeu(self, anomalies):
        return anomalies.trop_verse_dh.sum()


@enregistrer
class FacturesEnDouble(Controle):
    code = "MUT-05"
    nom = "Facture remboursée deux fois"
    domaine = "prevoyance.mutuelles"
    gravite = Gravite.ELEVEE
    tables = ("dossiers_maladie",)
    CLES = ["id_adherent", "id_prestataire", "date_soins", "montant_engage_dh"]

    def verifier(self, jeu):
        d = jeu["dossiers_maladie"]
        d = d[(d.statut != "Rejeté") & (d.id_prestataire != "(inconnu)")]
        x = d[d.duplicated(self.CLES, keep=False)].sort_values(self.CLES + ["date_depot"])
        return x[["id_dossier", "code_mutuelle", *self.CLES, "date_depot", "montant_rembourse_dh"]]

    def detail(self, ligne):
        return "même adhérent, même prestataire, même date de soins, même montant"

    def enjeu(self, anomalies):
        return anomalies[anomalies.duplicated(self.CLES, keep="first")].montant_rembourse_dh.sum()


def profil_prestataires(dossiers: pd.DataFrame, effectif_min: int = 30) -> pd.DataFrame:
    """Indicateurs d'atypie par prestataire, comparés à la médiane des prestataires du même type d'acte."""
    d = dossiers[dossiers.statut != "Rejeté"]
    par_jour = d.groupby(["id_prestataire", "id_adherent", "date_soins"]).size()
    g = d.groupby("id_prestataire").agg(
        type_acte=("type_acte", lambda s: s.mode().iloc[0]), nb_actes=("id_dossier", "count"),
        nb_adherents=("id_adherent", "nunique"), montant_moyen_dh=("montant_engage_dh", "mean"),
        montant_rembourse_dh=("montant_rembourse_dh", "sum"),
        part_montants_ronds=("montant_engage_dh", lambda s: (s % 100 == 0).mean()))
    g["actes_par_adherent"] = g.nb_actes / g.nb_adherents
    g["max_actes_meme_jour"] = par_jour.groupby("id_prestataire").max()
    g = g[g.nb_actes >= effectif_min].copy()
    med = g.groupby("type_acte")[["montant_moyen_dh", "actes_par_adherent"]].transform("median")
    g["montant_vs_mediane"] = g.montant_moyen_dh / med.montant_moyen_dh
    g["frequence_vs_mediane"] = g.actes_par_adherent / med.actes_par_adherent
    g["nb_signaux"] = ((g.montant_vs_mediane > 1.5).astype(int) + (g.frequence_vs_mediane > 3).astype(int)
                       + (g.part_montants_ronds > 0.5).astype(int) + (g.max_actes_meme_jour >= 3).astype(int))
    return g.round(2).sort_values(["nb_signaux", "nb_actes"], ascending=False).reset_index()


@enregistrer
class PrestatairesAtypiques(Controle):
    code = "MUT-06"
    nom = "Prestataire de soins au profil atypique"
    domaine = "prevoyance.mutuelles"
    gravite = Gravite.ELEVEE
    tables = ("dossiers_maladie",)
    parametres_defaut = {"nb_signaux_min": 3, "effectif_min": 30}

    def verifier(self, jeu):
        p = profil_prestataires(jeu["dossiers_maladie"], self.p.effectif_min)
        return p[p.nb_signaux >= self.p.nb_signaux_min]

    def detail(self, ligne):
        return (f"{ligne.nb_signaux} signaux : {ligne.frequence_vs_mediane} fois la fréquence médiane, "
                f"{ligne.part_montants_ronds:.0%} de montants ronds")

    def enjeu(self, anomalies):
        return anomalies.montant_rembourse_dh.sum()


@enregistrer
class SuffisanceDesProvisions(Controle):
    code = "MUT-07"
    nom = "Provision déclarée inférieure aux paiements réels (contrôle a posteriori)"
    domaine = "prevoyance.mutuelles"
    gravite = Gravite.ELEVEE
    tables = ("dossiers_maladie", "provisions_declarees")
    parametres_defaut = {"ecart_min_pct": -20.0}
    fiche = "05_provisionnement_chain_ladder.md"

    def verifier(self, jeu):
        prov = jeu["provisions_declarees"]
        arrete = prov.date_arrete.max()
        d = jeu["dossiers_maladie"]
        apres = d[(d.date_soins <= arrete) & (d.date_remboursement > arrete)]
        paye = (apres.groupby("code_mutuelle").montant_rembourse_dh.sum() / 1000).rename("paye_ensuite_kdh").round(1)
        c = prov[prov.date_arrete == arrete].join(paye, on="code_mutuelle")
        c["ecart_pct"] = (100 * (c.provision_sinistres_a_payer_kdh / c.paye_ensuite_kdh - 1)).round(0)
        return c[c.ecart_pct < self.p.ecart_min_pct]

    def detail(self, ligne):
        return f"provision {ligne.provision_sinistres_a_payer_kdh} kDH pour {ligne.paye_ensuite_kdh} kDH payés ensuite ({ligne.ecart_pct:+.0f} %)"

    def enjeu(self, anomalies):
        return 1000 * (anomalies.paye_ensuite_kdh - anomalies.provision_sinistres_a_payer_kdh).sum()
