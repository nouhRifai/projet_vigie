"""Bilan actuariel SIMPLIFIÉ d'un régime de retraite par répartition (modèle pédagogique, régime fictif).

    import actuariat as act
    s = act.structure_par_age(affilies, pensionnes, date_arrete)
    proj = act.projeter(s, table, params, horizon=40)
    act.horizon_viabilite(proj), act.taux_prefinancement(s, table, params)

Simplifications assumées : pas de distinction hommes/femmes, pas de sorties avant la retraite autres que le décès,
départ à l'âge légal, réversion traitée par un stock global, flux annuels. Un vrai bilan actuariel est bien plus fin.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

AGES = np.arange(20, 111)


def structure_par_age(affilies: pd.DataFrame, pensionnes: pd.DataFrame, date_arrete) -> pd.DataFrame:
    """Agrège les fichiers individuels en une structure par âge : effectifs, salaire, ancienneté, pension moyenne."""
    da = pd.Timestamp(date_arrete)
    a = affilies.assign(age=((da - affilies.date_naissance).dt.days // 365.25).astype(int).clip(20, 110))
    ga = a.groupby("age").agg(cotisants=("id_affilie", "count"), salaire_moyen=("salaire_annuel_dh", "mean"),
                              anciennete_moyenne=("annees_validees", "mean"))
    p = pensionnes[pensionnes.statut_paiement == "En paiement"]
    p = p.assign(age=((da - p.date_naissance).dt.days // 365.25).astype(int).clip(20, 110))
    dp = p[p.type_pension == "Droit propre"].groupby("age").agg(pensionnes=("id_pensionne", "count"),
                                                                 pension_moyenne=("pension_mensuelle_dh", "mean"))
    s = pd.DataFrame(index=pd.Index(AGES, name="age")).join(ga).join(dp).fillna(0.0)
    s.attrs["reversions_annuelles_dh"] = 12 * float(p[p.type_pension == "Réversion"].pension_mensuelle_dh.sum())
    return s


def _q(table: pd.DataFrame) -> np.ndarray:
    return table.set_index("age").qx.reindex(AGES).to_numpy()


def _rente(table: pd.DataFrame, params: dict) -> np.ndarray:
    """Valeur actuelle, à chaque âge, d'une rente viagère annuelle de 1 revalorisée (avec réversion forfaitaire)."""
    q = _q(table)
    v = (1 + params["revalorisation_pensions"]) / (1 + params["taux_actualisation"])
    a = np.zeros(len(AGES))
    for i in range(len(AGES) - 2, -1, -1):
        a[i] = 1 + v * (1 - q[i]) * a[i + 1]
    a[-1] = 1.0
    return a * (1 + 0.5 * params["taux_reversion"] * 0.6)      # majoration forfaitaire pour la réversion


def engagements(structure: pd.DataFrame, table: pd.DataFrame, params: dict) -> dict:
    """Droits acquis à la date d'arrêté (groupe fermé), en MDH : pensions en cours + droits des cotisants."""
    a, q, R = _rente(table, params), _q(table), params["age_retraite"]
    v = 1 / (1 + params["taux_actualisation"])
    s = structure
    eng_pens = float((s.pensionnes * s.pension_moyenne * 12 * a).sum()) + structure.attrs.get("reversions_annuelles_dh", 0) * 9.0
    acquis = np.minimum(s.anciennete_moyenne, params["annees_max"]) * params["taux_annuite"] * np.minimum(s.salaire_moyen, params["plafond_salaire_dh"])
    eng_act = 0.0
    for i, age in enumerate(AGES):
        if s.cotisants.iloc[i] > 0 and age < R:
            n = R - age
            survie = np.prod(1 - q[i:i + n])
            eng_act += s.cotisants.iloc[i] * acquis.iloc[i] * v ** n * survie * a[i + n]
        elif s.cotisants.iloc[i] > 0:
            eng_act += s.cotisants.iloc[i] * acquis.iloc[i] * a[i]
    return {"pensionnes_mdh": round(float(eng_pens) / 1e6, 1), "cotisants_mdh": round(float(eng_act) / 1e6, 1), "total_mdh": round(float(eng_pens + eng_act) / 1e6, 1)}


def taux_prefinancement(structure: pd.DataFrame, table: pd.DataFrame, params: dict) -> float:
    """Part des engagements (droits acquis) couverte par les réserves, en %."""
    return round(100 * params["reserves_mdh"] / engagements(structure, table, params)["total_mdh"], 1)


def projeter(structure: pd.DataFrame, table: pd.DataFrame, params: dict, horizon: int = 40, annee_depart: int = 2026) -> pd.DataFrame:
    """Projection en groupe ouvert, année par année : effectifs, cotisations, prestations, soldes et réserves (MDH)."""
    q, R = _q(table), params["age_retraite"]
    iR = R - AGES[0]
    act = structure.cotisants.to_numpy(float).copy()
    sal = structure.salaire_moyen.to_numpy(float).copy()
    anc = structure.anciennete_moyenne.to_numpy(float).copy()
    pen = structure.pensionnes.to_numpy(float).copy()
    pm = structure.pension_moyenne.to_numpy(float).copy() * 12
    rev = structure.attrs.get("reversions_annuelles_dh", 0.0)
    reserves = params["reserves_mdh"] * 1e6
    n0, sal_entree = act.sum(), np.nanmin(np.where(sal > 0, sal, np.nan))
    gs, gp = params["croissance_salaires"], params["revalorisation_pensions"]
    lignes = []
    for t in range(horizon + 1):
        cot = params["taux_cotisation"] * float((act * sal).sum())
        prest = float((pen * pm).sum()) + rev
        pf = reserves * params["rendement_reserves"]
        lignes.append((annee_depart + t, act.sum(), pen.sum(), cot / 1e6, prest / 1e6, (cot - prest) / 1e6, pf / 1e6, reserves / 1e6))
        reserves = reserves + pf + cot - prest
        # décès ; une partie des pensions des décédés est reversée au conjoint
        dec_pen = pen * q
        rev = rev * (1 + gp) * 0.95 + float((dec_pen * pm).sum()) * params["taux_reversion"] * 0.6
        act, pen = act * (1 - q), pen - dec_pen
        # vieillissement d'un an (décalage des tableaux)
        act, sal, anc = np.r_[0, act[:-1]], np.r_[0, sal[:-1]] * (1 + gs), np.r_[0, anc[:-1] + 1]
        pen, pm = np.r_[0, pen[:-1]], np.r_[0, pm[:-1]] * (1 + gp)
        # départs à la retraite : tous les cotisants ayant atteint l'âge R
        part = act[iR:].copy()
        if part.sum() > 0:
            p_new = np.maximum(np.minimum(anc[iR:], params["annees_max"]) * params["taux_annuite"] * np.minimum(sal[iR:], params["plafond_salaire_dh"] * (1 + gs) ** t),
                               12 * params["pension_minimale_mensuelle_dh"] * (1 + gp) ** t)
            tot = pen[iR:] + part
            pm[iR:] = np.where(tot > 0, (pen[iR:] * pm[iR:] + part * p_new) / np.where(tot > 0, tot, 1), pm[iR:])
            pen[iR:] = tot
            act[iR:], sal[iR:], anc[iR:] = 0, 0, 0
        # nouveaux entrants : l'effectif des cotisants suit la croissance cible
        cible = n0 * (1 + params["croissance_effectif_cotisants"]) ** (t + 1)
        entrants = max(cible - act.sum(), 0)
        ages_e = slice(22 - AGES[0], 32 - AGES[0])
        ex = act[ages_e].copy()
        act[ages_e] = ex + entrants / 10
        s_e = sal_entree * (1 + gs) ** (t + 1)
        sal[ages_e] = np.where(act[ages_e] > 0, (ex * sal[ages_e] + entrants / 10 * s_e) / np.where(act[ages_e] > 0, act[ages_e], 1), 0)
        anc[ages_e] = np.where(act[ages_e] > 0, ex * anc[ages_e] / np.where(act[ages_e] > 0, act[ages_e], 1), 0)
    p = pd.DataFrame(lignes, columns=["annee", "cotisants", "pensionnes", "cotisations_mdh", "prestations_mdh",
                                      "solde_technique_mdh", "produits_financiers_mdh", "reserves_debut_mdh"])
    p["rapport_demographique"] = (p.cotisants / p.pensionnes).round(2)
    p["solde_global_mdh"] = p.solde_technique_mdh + p.produits_financiers_mdh
    return p.round(1)


def horizon_viabilite(projection: pd.DataFrame):
    """Première année où les réserves sont épuisées (None si elles restent positives sur l'horizon projeté)."""
    neg = projection[projection.reserves_debut_mdh < 0]
    return int(neg.annee.iloc[0]) if len(neg) else None


def premier_deficit(projection: pd.DataFrame):
    """Première année où le solde global (technique + financier) devient négatif."""
    neg = projection[projection.solde_global_mdh < 0]
    return int(neg.annee.iloc[0]) if len(neg) else None
