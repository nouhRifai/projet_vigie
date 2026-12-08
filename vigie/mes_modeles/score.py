"""Mission 10 — construire un score de risque sur les dossiers maladie, sans se tromper soi-même.

    python -m vigie.mes_modeles.score          enchaîne toutes les étapes et écrit la file des dossiers à vérifier

Les fonctions marquées « FOURNI » sont prêtes. Les autres sont à compléter, dans l'ordre : variables, découpage,
ligne de base, fuite, réglage, mesure, seuil. Un score ordonne une file d'attente : il ne prouve rien et ne décide rien.
Données fictives, seuils pédagogiques.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import average_precision_score, roc_auc_score

import vigie.domaines  # noqa: F401  (l'import enregistre les contrôles du projet)
from vigie import REGISTRE, JeuDeDonnees
from vigie.mes_modeles.donnees import charger

FIN_ENTRAINEMENT, FIN_VALIDATION = "2025-01-01", "2025-10-01"
SEUIL_ACCORD_PREALABLE_DH = 5000                 # pédagogique
CAPACITE_AUDIT_PAR_MOIS = 300                    # pédagogique
GRILLE = [{"max_leaf_nodes": 7, "learning_rate": 0.05}, {"max_leaf_nodes": 15, "learning_rate": 0.05},
          {"max_leaf_nodes": 15, "learning_rate": 0.15}, {"max_leaf_nodes": 31, "learning_rate": 0.05}]


# ====================================================================================================== FOURNI
def dossiers_et_etiquettes() -> tuple[pd.DataFrame, pd.Series]:
    """FOURNI. Dossiers remboursés, indexés par id_dossier, et résultat des audits tirés au hasard (1 = irrégulier)."""
    dossiers = charger("dossiers_grand")
    dossiers = dossiers[dossiers.statut == "Remboursé"].set_index("id_dossier").sort_values("date_soins", kind="stable")
    audits = charger("audits_grand")
    etiquettes = audits[audits.mode_selection == "Aléatoire"].set_index("id_dossier").irregulier.astype(int)
    return dossiers, etiquettes


def nombre_avant(dossiers: pd.DataFrame, cles: list[str], jours: int) -> pd.Series:
    """FOURNI. Pour chaque dossier, nombre de dossiers du même groupe dans les `jours` jours PRÉCÉDENTS (lui-même exclu).

        nombre_avant(dossiers, ["id_adherent"], 30)      actes du même adhérent dans les 30 jours qui précèdent
    """
    ordre = dossiers.sort_values([*cles, "date_soins"], kind="stable")
    compte = ordre.assign(un=1.0).set_index("date_soins").groupby(cles, sort=False).un.rolling(f"{jours}D", closed="left").sum()
    return pd.Series(compte.fillna(0).to_numpy(), index=ordre.index).reindex(dossiers.index).astype(int)


def variables_simples(dossiers: pd.DataFrame) -> pd.DataFrame:
    """FOURNI. Variables lues sur le dossier lui-même : montant, écart au barème, jour de la semaine, délai de dépôt.

    Le montant est rapporté à la médiane de son type d'acte, mesurée une fois pour toutes sur la période d'entraînement
    (s'il n'y a aucun dossier avant FIN_ENTRAINEMENT, sur tous les dossiers fournis) : elle ne regarde pas le futur.
    """
    anciens = dossiers[dossiers.date_soins < pd.Timestamp(FIN_ENTRAINEMENT)]
    mediane = (anciens if len(anciens) else dossiers).groupby("type_acte").montant_engage_dh.median()
    x = pd.DataFrame(index=dossiers.index)
    x["montant_engage_dh"] = dossiers.montant_engage_dh
    x["montant_vs_mediane_type"] = dossiers.montant_engage_dh / dossiers.type_acte.map(mediane)
    x["montant_rond"] = (dossiers.montant_engage_dh % 100 == 0).astype(int)
    x["ecart_bareme_dh"] = dossiers.montant_rembourse_dh - dossiers.montant_engage_dh * dossiers.taux_bareme
    x["jour_semaine"] = dossiers.date_soins.dt.day_of_week
    x["delai_depot_j"] = (dossiers.date_depot - dossiers.date_soins).dt.days
    x["type_acte"] = dossiers.type_acte.astype("category")
    return x


def anomalies_des_regles(dossiers: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """FOURNI. Exécute les contrôles MUT-04, MUT-05 et MUT-06 du projet sur une table de dossiers ; renvoie leurs anomalies."""
    table = dossiers.reset_index().drop(columns="date_derniere_modification", errors="ignore")
    jeu = JeuDeDonnees({"dossiers_maladie": table}, parametres={"date_arrete": str(table.date_soins.max().date())})
    resultats = {code: REGISTRE[code]().executer(jeu) for code in ("MUT-04", "MUT-05", "MUT-06")}
    erreurs = {code: r.erreur for code, r in resultats.items() if r.erreur}
    if erreurs:
        raise RuntimeError(f"un contrôle n'a pas pu s'exécuter : {erreurs}")
    return {code: r.anomalies for code, r in resultats.items()}


def modele(graine: int = 0, **reglages) -> HistGradientBoostingClassifier:
    """FOURNI. Un gradient boosting de scikit-learn, non entraîné. Les réglages passés remplacent les valeurs par défaut."""
    base = {"max_iter": 300, "learning_rate": 0.05, "max_leaf_nodes": 15, "l2_regularization": 1.0}
    return HistGradientBoostingClassifier(**{**base, **reglages}, categorical_features="from_dtype", random_state=graine)


# ====================================================================================================== À COMPLÉTER
def variables_du_passe(dossiers: pd.DataFrame) -> pd.DataFrame:
    """Trois variables de contexte, calculées avec le SEUL passé de chaque dossier (même index que `dossiers`).

    - actes_adherent_30j        nombre d'actes du même adhérent dans les 30 jours précédents
    - meme_couple_90j           nombre d'actes du même adhérent chez le même prestataire dans les 90 jours précédents
    - anciennete_prestataire_j  nombre de jours entre le premier acte connu du prestataire et la date des soins

    Au moment où l'on choisit les dossiers à auditer, on ne connaît pas les dossiers qui viendront après :
    une variable qui les utilise donnerait un score flatteur à l'entraînement et inutilisable en vrai.
    """
    raise NotImplementedError("Mission 10, trou 1 : nombre_avant(dossiers, [...], jours) pour les deux premières ; groupby(...).date_soins.transform('min') pour la troisième")


def decouper_en_trois(dates: pd.Series, fin_entrainement: str = FIN_ENTRAINEMENT, fin_validation: str = FIN_VALIDATION) -> pd.Series:
    """Renvoie, pour chaque date de soins, « entrainement », « validation » ou « test » (même index que `dates`).

    Avant `fin_entrainement` : on apprend. De `fin_entrainement` (inclus) à `fin_validation` (exclu) : on règle.
    À partir de `fin_validation` : on juge, une seule fois. On prédit toujours l'avenir, jamais le passé.
    """
    raise NotImplementedError("Mission 10, trou 2 : np.select avec deux conditions sur les dates, et « test » par défaut")


def score_des_regles(dossiers: pd.DataFrame, anomalies: dict[str, pd.DataFrame]) -> pd.Series:
    """La ligne de base : les contrôles existants, transformés en score (même index que `dossiers`).

    1,0 si le dossier est signalé par MUT-04 ou MUT-05 (colonne id_dossier de leurs anomalies) ;
    sinon 0,5 si son prestataire est signalé par MUT-06 (colonne id_prestataire) ; sinon 0.
    Un modèle qui ne fait pas mieux que cela n'apporte rien.
    """
    raise NotImplementedError("Mission 10, trou 3 : deux tests d'appartenance avec .isin(...), puis np.select")


def auc_par_variable(variables: pd.DataFrame, etiquettes: pd.Series) -> pd.Series:
    """Pour chaque variable NUMÉRIQUE, à quel point elle sépare seule les irréguliers des réguliers (de 0,5 à 1).

    On calcule l'aire sous la courbe ROC de la variable employée seule comme score, sur les dossiers étiquetés.
    Une variable peut séparer « à l'envers » : on garde max(auc, 1 - auc). Les valeurs manquantes comptent pour 0.
    Résultat trié de la plus forte à la plus faible. Une variable seule proche de 1 est trop belle pour être vraie.
    """
    raise NotImplementedError("Mission 10, trou 4a : pour chaque colonne numérique, roc_auc_score(y, colonne), puis max(auc, 1 - auc)")


def ecarter_les_fuites(variables: pd.DataFrame, etiquettes: pd.Series, auc_max: float = 0.9) -> list[str]:
    """Noms des variables à GARDER : toutes, sauf les variables numériques dont l'AUC seule dépasse `auc_max`.

    Une fuite est une variable qui contient la réponse parce qu'elle a été remplie APRÈS l'audit. Elle est
    excellente sur les dossiers déjà audités et vide de sens sur les dossiers à choisir. Le seuil est pédagogique.
    """
    raise NotImplementedError("Mission 10, trou 4b : auc_par_variable(...), puis garder les colonnes qui ne sont pas au-dessus du seuil")


def regler(variables: pd.DataFrame, etiquettes: pd.Series, jeux: pd.Series, grille: list[dict] = GRILLE, graine: int = 0) -> pd.DataFrame:
    """Essaie chaque réglage de la grille : entraîne sur « entrainement », mesure sur « validation ». Jamais sur « test ».

    `jeux` donne le jeu de chaque dossier (résultat de decouper_en_trois). Renvoie une ligne par réglage, avec ses
    paramètres et la colonne precision_moyenne_validation, triée de la meilleure à la moins bonne.
    Mesure : average_precision_score(y, score). Entraînement : modele(graine, **reglage).fit(X, y).
    """
    raise NotImplementedError("Mission 10, trou 5 : une boucle sur la grille ; fit sur l'entraînement, predict_proba(...)[:, 1] sur la validation")


def precision_au_rang(scores: pd.Series, etiquettes: pd.Series, k: int, nb_tirages: int = 200, graine: int = 0) -> dict:
    """Part d'irréguliers parmi les k dossiers audités les mieux classés, avec un intervalle à 90 % par rééchantillonnage.

    Renvoie {"precision": ..., "bas": ..., "haut": ...}. Rééchantillonner : tirer avec remise autant de dossiers
    étiquetés qu'il y en a, refaire le calcul, recommencer `nb_tirages` fois ; garder les quantiles 5 % et 95 %.
    Un chiffre sans intervalle ne dit pas s'il tiendrait sur d'autres dossiers.
    """
    raise NotImplementedError("Mission 10, trou 6 : une fonction interne qui calcule la précision des k premiers ; rng.choice(index, taille) pour chaque tirage")


def seuil_par_capacite(scores: pd.Series, capacite: int) -> float:
    """Le score à partir duquel on retient un dossier, pour ne pas en retenir plus que `capacite`.

    C'est le score du dossier classé au rang `capacite` (ou le plus petit score s'il y a moins de dossiers).
    Le seuil vient de ce que l'équipe peut vérifier, pas d'une valeur ronde comme 0,5.
    """
    raise NotImplementedError("Mission 10, trou 7 : trier les scores du plus grand au plus petit et lire celui du rang voulu")


# ====================================================================================================== NIVEAU 2
def marge_sous_seuil(dossiers: pd.DataFrame, seuil: float = SEUIL_ACCORD_PREALABLE_DH, bande: float = 1000) -> pd.Series:
    """Niveau 2. Distance au seuil d'accord préalable pour les montants situés juste en dessous ; `bande` sinon.

    Un montant de 4 950 DH pour un seuil de 5 000 donne 50. Un montant de 3 000 ou de 5 200 donne `bande` (1 000).
    """
    raise NotImplementedError("Mission 10, trou 8 : (seuil - montant).where(condition, bande)")


def importance(modele_entraine, variables: pd.DataFrame, etiquettes: pd.Series, repetitions: int = 5, graine: int = 0) -> pd.Series:
    """Niveau 2. Importance par permutation : de combien la précision moyenne baisse quand on mélange une variable.

    Renvoie une valeur par variable, triée de la plus importante à la moins importante.
    """
    raise NotImplementedError("Mission 10, trou 9 : permutation_importance(modele, X, y, scoring='average_precision', n_repeats=..., random_state=...).importances_mean")


def fiabilite(scores: pd.Series, etiquettes: pd.Series, nb_tranches: int = 10) -> pd.DataFrame:
    """Niveau 2. Un score de 0,8 veut-il dire 80 % d'irréguliers ? Une ligne par tranche de score.

    Colonnes : score_moyen, taux_observe, nb_dossiers. Tranches de même effectif (pd.qcut, duplicates="drop").
    """
    raise NotImplementedError("Mission 10, trou 10 : pd.qcut sur les scores, puis groupby(tranche).agg(...)")


# ====================================================================================================== FOURNI
def toutes_les_variables(dossiers: pd.DataFrame) -> pd.DataFrame:
    """FOURNI. Variables simples, variables du passé, et une variable candidate tirée de la date de dernière modification."""
    x = variables_simples(dossiers).join(variables_du_passe(dossiers))
    x["jours_apres_remboursement"] = (dossiers.date_derniere_modification - dossiers.date_remboursement).dt.days
    try:
        x["marge_sous_seuil_dh"] = marge_sous_seuil(dossiers)
    except NotImplementedError:
        pass                                           # niveau 2 pas encore écrit : on s'en passe
    return x


def chaine_complete(sortie: Path | None = None, graine: int = 0) -> dict:
    """FOURNI. Enchaîne vos fonctions, compare le modèle aux règles et écrit la file des dossiers à vérifier."""
    dossiers, etiquettes = dossiers_et_etiquettes()
    jeux = decouper_en_trois(dossiers.date_soins)
    x = toutes_les_variables(dossiers)
    x = x[ecarter_les_fuites(x, etiquettes[jeux.reindex(etiquettes.index) == "entrainement"])]
    reglages = regler(x, etiquettes, jeux, graine=graine)
    meilleur = reglages.drop(columns="precision_moyenne_validation").iloc[0].to_dict()
    meilleur["max_leaf_nodes"] = int(meilleur["max_leaf_nodes"])
    jeu_y = jeux.reindex(etiquettes.index)

    def entrainer(sur: tuple[str, ...]) -> pd.Series:
        y = etiquettes[jeu_y.isin(sur)]
        return pd.Series(modele(graine, **meilleur).fit(x.loc[y.index], y).predict_proba(x)[:, 1], index=x.index, name="score")

    score, regles = entrainer(("entrainement",)), score_des_regles(dossiers, anomalies_des_regles(dossiers))
    test = etiquettes[jeu_y == "test"]
    bilan = {"reglage_retenu": meilleur, "variables": list(x.columns), "test": {}}
    for nom, s in (("règles seules", regles), ("modèle", score), ("modèle réentraîné avec la validation", entrainer(("entrainement", "validation")))):
        mesure = precision_au_rang(s, test, CAPACITE_AUDIT_PAR_MOIS, graine=graine)
        bilan["test"][nom] = {"precision_moyenne": round(float(average_precision_score(test, s.loc[test.index])), 3),
                              **{k: round(v, 3) for k, v in mesure.items()}}
    final = entrainer(("entrainement", "validation"))
    a_choisir = dossiers[(dossiers.date_soins >= dossiers.date_soins.max() - pd.Timedelta(days=90)) & ~dossiers.index.isin(etiquettes.index)]
    seuil = seuil_par_capacite(final.loc[a_choisir.index], CAPACITE_AUDIT_PAR_MOIS)
    colonnes = ["code_mutuelle", "id_prestataire", "type_acte", "date_soins", "montant_engage_dh", "montant_rembourse_dh"]
    file = a_choisir.loc[final.loc[a_choisir.index] >= seuil, colonnes].assign(score=final.round(3), signale_par_regle=regles > 0)
    file = file.sort_values("score", ascending=False).head(CAPACITE_AUDIT_PAR_MOIS).reset_index()
    bilan["file"] = {"nb_dossiers": len(file), "seuil": round(seuil, 3), "deja_signales_par_une_regle": int(file.signale_par_regle.sum())}
    if sortie is not None:
        sortie.mkdir(parents=True, exist_ok=True)
        file.to_csv(sortie / "priorisation_mission_10.csv", index=False)
        fiche = {"objet": "Ordonner les dossiers maladie à vérifier. Le score n'est ni une preuve ni une décision.",
                 "modele": "HistGradientBoostingClassifier (scikit-learn)", "date": date.today().isoformat(), **bilan,
                 "limites": ["Apprend les irrégularités déjà trouvées par les auditeurs, pas celles qu'ils n'ont jamais vues.",
                             "Évalué sur des audits tirés au hasard ; des audits ciblés surestimeraient le taux d'irrégularité.",
                             "À réentraîner régulièrement : un comportement apparu après l'entraînement lui échappe."]}
        (sortie / "fiche_modele_mission_10.json").write_text(json.dumps(fiche, ensure_ascii=False, indent=2), encoding="utf-8")
    return bilan


if __name__ == "__main__":
    resultat = chaine_complete(Path(__file__).resolve().parents[2] / "resultats")
    print("Réglage retenu sur la validation :", resultat["reglage_retenu"])
    print(f"\nSur le jeu de test (lu une seule fois), parmi les {CAPACITE_AUDIT_PAR_MOIS} dossiers les mieux classés :")
    for nom, m in resultat["test"].items():
        print(f"  {nom:<38} précision {m['precision']:.0%}  (de {m['bas']:.0%} à {m['haut']:.0%})   précision moyenne {m['precision_moyenne']}")
    print(f"\nFile écrite : {resultat['file']['nb_dossiers']} dossiers, score ≥ {resultat['file']['seuil']}, "
          f"dont {resultat['file']['deja_signales_par_une_regle']} déjà signalés par une règle.")
