"""Score de risque sur les dossiers maladie : prioriser les dossiers à vérifier à partir d'audits passés. Fiche 06.

    connus, y_avant, y_apres = separer_dans_le_temps(dossiers, etiquettes, "2025-07-01")
    score = ScoreRisque().entrainer(connus, y_avant)
    score.evaluer(dossiers, y_apres)                    # sur des dossiers POSTÉRIEURS à ceux de l'entraînement
    score.prioriser(dossiers, n=200, deja_audites=etiquettes.index)

Le modèle (gradient boosting, scikit-learn) tourne sans GPU. Il ne décide rien : il ordonne une file d'attente.
"""
from __future__ import annotations

from datetime import date

import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import average_precision_score, roc_auc_score

CLES_DOUBLON = ["id_adherent", "id_prestataire", "date_soins", "montant_engage_dh"]
CATEGORIELLES = ["type_acte", "code_mutuelle"]


class ScoreRisque:
    """Prépare les variables, entraîne, évalue, explique et priorise."""

    def __init__(self, graine: int = 0):
        self.modele = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_leaf_nodes=15,
                                                    l2_regularization=1.0, early_stopping=True, validation_fraction=0.2,
                                                    categorical_features="from_dtype", random_state=graine)
        self.entraine = False

    # ---------------------------------------------------------------- variables
    def variables(self, dossiers: pd.DataFrame) -> pd.DataFrame:
        """Transforme TOUS les dossiers connus en variables explicatives (index = id_dossier).

        Les variables de contexte (habitudes de l'adhérent, profil du prestataire, médiane du type d'acte) sont calculées
        sur l'ensemble des dossiers fournis : il faut donc passer tous les dossiers connus à la date du calcul, pas
        seulement ceux qu'on veut scorer. Aucune variable ne dépend du résultat d'un audit."""
        d = dossiers[dossiers.statut == "Remboursé"].set_index("id_dossier")
        x = pd.DataFrame(index=d.index)
        x["montant_engage_dh"] = d.montant_engage_dh
        x["montant_vs_mediane_type"] = d.montant_engage_dh / d.groupby("type_acte").montant_engage_dh.transform("median")
        x["montant_rond"] = (d.montant_engage_dh % 100 == 0).astype(int)
        x["ecart_bareme_dh"] = d.montant_rembourse_dh - d.montant_engage_dh * d.taux_bareme
        x["jour_semaine"] = d.date_soins.dt.dayofweek
        x["delai_depot_j"] = (d.date_depot - d.date_soins).dt.days
        x["nb_prestataires_adherent"] = d.groupby("id_adherent").id_prestataire.transform("nunique")
        x["nb_actes_adherent_mois"] = d.groupby(["id_adherent", d.date_soins.dt.to_period("M")]).montant_engage_dh.transform("count")
        x["nb_meme_facture"] = d.groupby(CLES_DOUBLON).montant_engage_dh.transform("count")
        g = d.groupby("id_prestataire")
        x["prest_nb_actes"] = g.montant_engage_dh.transform("count")
        x["prest_actes_par_adherent"] = x.prest_nb_actes / g.id_adherent.transform("nunique")
        x["prest_part_montants_ronds"] = x.montant_rond.groupby(d.id_prestataire).transform("mean")
        for c in CATEGORIELLES:
            x[c] = pd.Categorical(d[c], categories=getattr(self, "categories_", {}).get(c) or sorted(d[c].dropna().unique()))
        return x

    # ---------------------------------------------------------------- apprentissage
    def entrainer(self, dossiers: pd.DataFrame, etiquettes: pd.Series) -> "ScoreRisque":
        """dossiers : tous les dossiers connus au moment de l'entraînement.
        etiquettes : résultat des audits, indexé par id_dossier (1 = irrégulier, 0 = régulier)."""
        self.categories_ = {c: sorted(dossiers[c].dropna().unique()) for c in CATEGORIELLES}
        x = self.variables(dossiers)
        y = etiquettes[etiquettes.index.isin(x.index)].astype(int)
        if y.nunique() < 2:
            raise ValueError("il faut des dossiers audités réguliers ET irréguliers pour entraîner le modèle")
        self.modele.fit(x.loc[y.index], y)
        self.entraine = True
        self.nb_entrainement_, self.taux_base_entrainement_ = len(y), float(y.mean())
        soins = dossiers.set_index("id_dossier").date_soins.loc[y.index]
        self.periode_entrainement_ = (soins.min().date(), soins.max().date())
        return self

    def scorer(self, dossiers: pd.DataFrame) -> pd.Series:
        """Score de 0 à 1 pour chaque dossier remboursé : plus il est haut, plus le dossier ressemble aux irréguliers passés."""
        self._verifier_entraine()
        x = self.variables(dossiers)
        return pd.Series(self.modele.predict_proba(x)[:, 1], index=x.index, name="score")

    # ---------------------------------------------------------------- évaluation
    def evaluer(self, dossiers: pd.DataFrame, etiquettes: pd.Series, k: tuple[int, ...] = (100, 300)) -> dict:
        """Mesures adaptées à un phénomène rare, calculées sur les dossiers étiquetés fournis."""
        s = self.scorer(dossiers)
        y = etiquettes[etiquettes.index.isin(s.index)].astype(int)
        s = s.loc[y.index]
        ordre = s.sort_values(ascending=False).index
        res = {"nb_dossiers": len(y), "taux_de_base": float(y.mean()),
               "precision_moyenne": float(average_precision_score(y, s)), "auc_roc": float(roc_auc_score(y, s))}
        for n in k:
            n = min(n, len(y))
            trouves = int(y.loc[ordre[:n]].sum())
            res[f"precision_top_{n}"] = trouves / n
            res[f"rappel_top_{n}"] = trouves / max(int(y.sum()), 1)
            res[f"gain_top_{n}"] = (trouves / n) / max(float(y.mean()), 1e-9)       # par rapport à un tirage au hasard
        return res

    def importance(self, dossiers: pd.DataFrame, etiquettes: pd.Series, repetitions: int = 5) -> pd.Series:
        """Importance par permutation : de combien la précision moyenne baisse si on brouille une variable."""
        self._verifier_entraine()
        x = self.variables(dossiers)
        y = etiquettes[etiquettes.index.isin(x.index)].astype(int)
        r = permutation_importance(self.modele, x.loc[y.index], y, scoring="average_precision", n_repeats=repetitions, random_state=0)
        return pd.Series(r.importances_mean, index=x.columns, name="importance").sort_values(ascending=False).round(4)

    # ---------------------------------------------------------------- usage
    def prioriser(self, dossiers: pd.DataFrame, n: int = 200, deja_audites=()) -> pd.DataFrame:
        """Les n dossiers à vérifier en premier parmi ceux qui n'ont pas encore été audités."""
        s = self.scorer(dossiers)
        haut = s[~s.index.isin(list(deja_audites))].sort_values(ascending=False).head(n)
        cols = ["code_mutuelle", "id_prestataire", "type_acte", "date_soins", "montant_engage_dh", "montant_rembourse_dh"]
        return dossiers.set_index("id_dossier").loc[haut.index, cols].assign(score=haut.round(3)).reset_index()

    def fiche_modele(self, evaluation: dict | None = None) -> dict:
        """Fiche d'identité du modèle, à joindre à tout résultat qui s'en sert."""
        self._verifier_entraine()
        return {
            "objet": "Ordonner les dossiers maladie à vérifier. Le score n'est ni une preuve ni une décision.",
            "modele": "HistGradientBoostingClassifier (scikit-learn)", "date": date.today().isoformat(),
            "entrainement": {"nb_dossiers": self.nb_entrainement_, "taux_irreguliers": round(self.taux_base_entrainement_, 4),
                             "periode_soins": [str(d) for d in self.periode_entrainement_]},
            "variables": list(self.variables_noms()), "evaluation": evaluation,
            "limites": ["Apprend les irrégularités déjà trouvées par les auditeurs, pas celles qu'ils n'ont jamais vues.",
                        "À évaluer sur des audits tirés au hasard : des audits ciblés surestiment le taux d'irrégularité.",
                        "À réévaluer à chaque changement de barème, de pratique ou de population."],
        }

    def variables_noms(self) -> list[str]:
        return list(self.modele.feature_names_in_)

    def _verifier_entraine(self):
        if not self.entraine:
            raise RuntimeError("le modèle n'est pas entraîné : appelez d'abord entrainer()")


def etiquettes_audits(jeu, mode: str | None = "Aléatoire") -> pd.Series:
    """Résultat des audits passés, indexé par id_dossier. mode="Aléatoire" écarte les audits ciblés (biais de sélection)."""
    audits = jeu["audits_dossiers"]
    if mode is not None:
        audits = audits[audits.mode_selection == mode]
    return audits.set_index("id_dossier").irregulier.astype(int)


def separer_dans_le_temps(dossiers: pd.DataFrame, etiquettes: pd.Series, date_coupure: str):
    """Coupe à une date : (dossiers connus avant, étiquettes d'avant, étiquettes d'après).
    On entraîne sur ce qui précède la coupure et on évalue sur ce qui suit : on prédit toujours l'avenir."""
    coupure = pd.Timestamp(date_coupure)
    soins = dossiers.set_index("id_dossier").date_soins
    avant = soins.reindex(etiquettes.index) < coupure
    return dossiers[dossiers.date_soins < coupure], etiquettes[avant.values], etiquettes[~avant.values]
