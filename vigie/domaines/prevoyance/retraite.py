"""Contrôles d'un régime de retraite. Règles, barèmes et seuils PÉDAGOGIQUES ; régime fictif."""
from __future__ import annotations

import difflib
import re
import unicodedata

import numpy as np
import pandas as pd

from vigie.domaines.prevoyance.statistiques import KaplanMeier
from vigie.noyau.controle import Controle, enregistrer
from vigie.noyau.resultat import Gravite


def normaliser_nom(nom: str) -> str:
    """Majuscules, sans accents ni ponctuation, espaces simplifiés."""
    nom = unicodedata.normalize("NFKD", str(nom)).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", re.sub(r"[^A-Z ]", " ", nom.upper())).strip()


def similarite(a: str, b: str) -> float:
    """Similarité de 0 à 1 entre deux noms normalisés (tolère fautes de frappe et espaces)."""
    return difflib.SequenceMatcher(None, a.replace(" ", ""), b.replace(" ", "")).ratio()


def pension_theorique(pensionnes: pd.DataFrame, params: dict) -> pd.Series:
    """Pension mensuelle selon la règle du régime fictif : annuités × salaire de référence plafonné, minimum, réversion."""
    p = (np.minimum(pensionnes.annees_validees, params["annees_max"]) * params["taux_annuite"]
         * np.minimum(pensionnes.salaire_reference_dh, params["plafond_salaire_dh"]) / 12)
    p = np.maximum(p, params["pension_minimale_mensuelle_dh"])
    p = np.where(pensionnes.type_pension == "Réversion", p * params["taux_reversion"], p)
    return pd.Series(p, index=pensionnes.index).round(2)


@enregistrer
class PensionsApresDeces(Controle):
    code = "RET-01"
    nom = "Pension payée après le décès"
    domaine = "prevoyance.retraite"
    gravite = Gravite.CRITIQUE
    tables = ("pensionnes", "registre_deces_fictif")

    def verifier(self, jeu):
        registre = jeu["registre_deces_fictif"].dropna(subset=["id_pensionne"])[["id_pensionne", "id_acte", "date_deces"]]
        x = jeu["pensionnes"].merge(registre, on="id_pensionne", validate="many_to_one")
        x = x[(x.statut_paiement == "En paiement") & (x.date_dernier_paiement > x.date_deces)].copy()
        x["mois_indus"] = ((x.date_dernier_paiement - x.date_deces).dt.days / 30.44).round(1)
        x["indu_estime_dh"] = (x.mois_indus * x.pension_mensuelle_dh).round(0)
        return x[["id_pensionne", "nom", "prenom", "date_naissance", "date_deces", "date_dernier_paiement",
                  "pension_mensuelle_dh", "mois_indus", "indu_estime_dh"]]

    def detail(self, ligne):
        return f"{ligne.mois_indus} mois payés à tort, {ligne.indu_estime_dh:,.0f} DH"

    def enjeu(self, anomalies):
        return anomalies.indu_estime_dh.sum()


@enregistrer
class DecesSansIdentifiant(Controle):
    code = "RET-02"
    nom = "Décès probable sans identifiant (rapprochement par nom)"
    domaine = "prevoyance.retraite"
    gravite = Gravite.ELEVEE
    tables = ("pensionnes", "registre_deces_fictif")
    parametres_defaut = {"seuil_similarite": 0.85}
    fiche = "03_rapprochement_de_fichiers.md"

    def verifier(self, jeu):
        registre = jeu["registre_deces_fictif"]
        actes = registre[registre.id_pensionne.isna()].drop(columns="id_pensionne")
        pens = jeu["pensionnes"]
        pens = pens[pens.statut_paiement == "En paiement"]
        paires = actes.merge(pens, on="date_naissance", suffixes=("_acte", ""))      # blocage : même date de naissance
        if paires.empty:
            return paires
        a = (paires.prenom_acte + " " + paires.nom_acte).map(normaliser_nom)
        b = (paires.prenom + " " + paires.nom).map(normaliser_nom)
        paires["similarite"] = [round(similarite(x, y), 3) for x, y in zip(a, b)]
        x = paires[paires.similarite >= self.p.seuil_similarite].sort_values("similarite", ascending=False)
        return x[["id_pensionne", "nom", "prenom", "id_acte", "nom_acte", "prenom_acte", "date_naissance", "date_deces",
                  "pension_mensuelle_dh", "similarite"]]

    def detail(self, ligne):
        return f"acte {ligne.id_acte}, similarité {ligne.similarite:.0%} : à vérifier sur pièce"

    def enjeu(self, anomalies):
        return 12 * anomalies.pension_mensuelle_dh.sum()


@enregistrer
class CertificatsDeVie(Controle):
    code = "RET-03"
    nom = "Très grand âge sans certificat de vie récent"
    domaine = "prevoyance.retraite"
    gravite = Gravite.ELEVEE
    tables = ("pensionnes",)
    parametres_defaut = {"age_min": 95, "anciennete_max_mois": 24}

    def verifier(self, jeu):
        arrete = jeu.date_arrete
        p = jeu["pensionnes"]
        p = p[p.statut_paiement == "En paiement"].copy()
        p["age"] = ((arrete - p.date_naissance).dt.days / 365.25).round(1)
        p["mois_depuis_certificat"] = ((arrete - p.date_dernier_certificat_vie).dt.days / 30.44).round(0)
        x = p[(p.age >= self.p.age_min) & (p.mois_depuis_certificat > self.p.anciennete_max_mois)]
        return x[["id_pensionne", "nom", "prenom", "age", "date_dernier_certificat_vie", "mois_depuis_certificat",
                  "pension_mensuelle_dh"]]

    def detail(self, ligne):
        return f"{ligne.age:.0f} ans, dernier certificat il y a {ligne.mois_depuis_certificat:.0f} mois"

    def enjeu(self, anomalies):
        return 12 * anomalies.pension_mensuelle_dh.sum()


@enregistrer
class DoublesPensions(Controle):
    code = "RET-04"
    nom = "Deux pensions de droit propre pour la même personne"
    domaine = "prevoyance.retraite"
    gravite = Gravite.ELEVEE
    tables = ("pensionnes",)

    def verifier(self, jeu):
        p = jeu["pensionnes"]
        p = p[(p.statut_paiement == "En paiement") & (p.type_pension == "Droit propre")]
        x = p[p.duplicated(["date_naissance", "rib_masque"], keep=False)].sort_values(["rib_masque", "date_naissance"])
        return x[["id_pensionne", "nom", "prenom", "date_naissance", "rib_masque", "date_liquidation", "pension_mensuelle_dh"]]

    def detail(self, ligne):
        return f"même date de naissance et même compte ({ligne.rib_masque})"

    def enjeu(self, anomalies):
        return 12 * anomalies.pension_mensuelle_dh.sum() / 2          # une pension sur les deux est en trop


@enregistrer
class MontantPension(Controle):
    code = "RET-05"
    nom = "Pension servie différente de la pension recalculée"
    domaine = "prevoyance.retraite"
    gravite = Gravite.ELEVEE
    tables = ("pensionnes",)
    parametres_defaut = {"tolerance_pct": 2.0}

    def verifier(self, jeu):
        p = jeu["pensionnes"]
        p["pension_recalculee_dh"] = pension_theorique(p, jeu.parametres)
        p["ecart_pct"] = (100 * (p.pension_mensuelle_dh / p.pension_recalculee_dh - 1)).round(1)
        x = p[p.ecart_pct.abs() > self.p.tolerance_pct].copy()
        x["sens"] = np.where(x.ecart_pct > 0, "Trop versé", "Moins versé")
        return x[["id_pensionne", "type_pension", "annees_validees", "salaire_reference_dh", "pension_mensuelle_dh",
                  "pension_recalculee_dh", "ecart_pct", "sens"]]

    def detail(self, ligne):
        return f"{ligne.sens} de {abs(ligne.ecart_pct)} %"

    def enjeu(self, anomalies):
        return 12 * (anomalies.pension_mensuelle_dh - anomalies.pension_recalculee_dh).abs().sum()


@enregistrer
class RecouvrementCotisations(Controle):
    code = "RET-06"
    nom = "Cotisations versées en retard ou partiellement"
    domaine = "prevoyance.retraite"
    gravite = Gravite.MOYENNE
    tables = ("declarations_employeurs",)
    parametres_defaut = {"taux_min_pct": 98.0, "retard_max_j": 30}

    def verifier(self, jeu):
        d = jeu["declarations_employeurs"]
        d["taux_versement_pct"] = (100 * d.cotisations_versees_dh / d.cotisations_dues_dh).round(1)
        d["retard_j"] = (d.date_versement - d.date_limite_versement).dt.days
        d["impaye_dh"] = (d.cotisations_dues_dh - d.cotisations_versees_dh).round(0)
        x = d[(d.taux_versement_pct < self.p.taux_min_pct) | (d.retard_j > self.p.retard_max_j)]
        return x[["id_employeur", "exercice", "cotisations_dues_dh", "cotisations_versees_dh", "impaye_dh",
                  "taux_versement_pct", "retard_j"]]

    def detail(self, ligne):
        return f"{ligne.taux_versement_pct} % versé, {ligne.retard_j:.0f} j de retard"

    def enjeu(self, anomalies):
        return anomalies.impaye_dh.clip(lower=0).sum()


@enregistrer
class SousDeclarationMasseSalariale(Controle):
    code = "RET-07"
    nom = "Masse salariale déclarée inférieure aux salaires des affiliés"
    domaine = "prevoyance.retraite"
    gravite = Gravite.ELEVEE
    tables = ("declarations_employeurs", "affilies")
    parametres_defaut = {"exercice": None, "ecart_max_pct": 10.0}

    def verifier(self, jeu):
        decl = jeu["declarations_employeurs"]
        exercice = self.p.exercice or int(decl.exercice.max())
        masse = jeu["affilies"].groupby("id_employeur").salaire_annuel_dh.sum().rename("masse_affilies_dh")
        d = decl[decl.exercice == exercice].join(masse, on="id_employeur")
        d["ecart_pct"] = (100 * (d.masse_salariale_declaree_dh / d.masse_affilies_dh - 1)).round(1)
        d["cotisations_eludees_dh"] = ((d.masse_affilies_dh - d.masse_salariale_declaree_dh) * jeu.parametres["taux_cotisation"]).round(0)
        x = d[d.ecart_pct < -self.p.ecart_max_pct]
        return x[["id_employeur", "exercice", "masse_salariale_declaree_dh", "masse_affilies_dh", "ecart_pct", "cotisations_eludees_dh"]]

    def detail(self, ligne):
        return f"{ligne.ecart_pct} % par rapport aux salaires des affiliés"

    def enjeu(self, anomalies):
        return anomalies.cotisations_eludees_dh.sum()


@enregistrer
class DemandesEnSouffrance(Controle):
    code = "RET-08"
    nom = "Demande de liquidation en instance au-delà du délai cible"
    domaine = "prevoyance.retraite"
    gravite = Gravite.MOYENNE
    tables = ("demandes_en_instance",)
    parametres_defaut = {"delai_cible_j": 90}
    fiche = "04_durees_censurees_kaplan_meier.md"

    def verifier(self, jeu):
        d = jeu["demandes_en_instance"]
        d["jours_d_attente"] = (jeu.date_arrete - d.date_demande).dt.days
        return d[d.jours_d_attente > self.p.delai_cible_j].sort_values("jours_d_attente", ascending=False)

    def detail(self, ligne):
        return f"en attente depuis {ligne.jours_d_attente} jours"


def delais_de_liquidation(jeu, depuis: str = "2025-07-01") -> dict:
    """Indicateur (pas un contrôle) : délai de liquidation mesuré sans, puis avec les demandes en instance."""
    arrete = jeu.date_arrete
    pens = jeu["pensionnes"]
    clos = pens[pens.date_demande >= depuis].assign(delai=lambda x: (x.date_liquidation - x.date_demande).dt.days)
    attente = jeu["demandes_en_instance"]
    attente = attente[attente.date_demande >= depuis].assign(delai=lambda x: (arrete - x.date_demande).dt.days)
    durees = np.r_[clos.delai, attente.delai]
    termine = np.r_[np.ones(len(clos)), np.zeros(len(attente))]
    km = KaplanMeier().ajuster(durees, termine)
    return {"mediane_dossiers_clos_j": float(clos.delai.median()), "mediane_kaplan_meier_j": km.mediane(),
            "part_plus_de_90j_dossiers_clos": float((clos.delai > 90).mean()), "part_plus_de_90j_kaplan_meier": km.part_au_dela(90),
            "nb_clos": len(clos), "nb_en_instance": len(attente), "courbe": km.courbe}
