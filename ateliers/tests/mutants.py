"""Des versions volontairement FAUSSES d'un contrôle ou d'une fonction, pour vérifier que VOS tests les repèrent.

Un test qui passe toujours ne prouve rien. On abîme donc le code de quatre façons, une à la fois, et on relance vos
tests : chaque défaut doit en faire échouer au moins un. C'est le principe du « test par mutation ».
Ce fichier ne contient la solution d'aucune mission : il déforme VOTRE code, il ne le remplace pas.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

MUTANTS_RET_12 = {
    "reversion": "le contrôle traite toutes les pensions comme des pensions de droit propre (les réversions ne sont plus écartées)",
    "borne": "le contrôle signale aussi une pension liquidée le jour même où l'âge de la retraite est atteint",
    "parametre": "le contrôle ignore le paramètre age_min qu'on lui passe",
    "muet": "le contrôle ne signale plus rien",
}
MUTANTS_SCORE = {
    "fuite": "nombre_avant compte aussi les dossiers POSTÉRIEURS du même groupe",
    "decoupage": "decouper_en_trois distribue les dossiers au hasard entre les trois jeux",
    "graine": "modele() ne tient plus compte de la graine : deux entraînements identiques ne donnent plus les mêmes scores",
}


def _jeu_modifie(jeu, table: str, modifier):
    from vigie import JeuDeDonnees
    tables = {nom: jeu[nom] for nom in jeu.tables}
    tables[table] = modifier(tables[table])
    return JeuDeDonnees(tables, parametres=jeu.parametres)


def abimer_ret_12(mutant: str) -> None:
    """Déforme la classe du contrôle RET-12 enregistrée par le participant."""
    from vigie import REGISTRE
    import vigie.domaines  # noqa: F401
    if "RET-12" not in REGISTRE:
        return
    classe = REGISTRE["RET-12"]
    verifier, initialiser = classe.verifier, classe.__init__
    if mutant == "reversion":
        classe.verifier = lambda self, jeu: verifier(self, _jeu_modifie(jeu, "pensionnes", lambda t: t.assign(type_pension="Droit propre")))
    elif mutant == "borne":
        classe.verifier = lambda self, jeu: verifier(self, _jeu_modifie(jeu, "pensionnes", lambda t: t.assign(date_liquidation=t.date_liquidation - pd.Timedelta(days=1))))
    elif mutant == "parametre":
        classe.__init__ = lambda self, **parametres: initialiser(self)
    elif mutant == "muet":
        classe.verifier = lambda self, jeu: verifier(self, jeu).iloc[0:0]


def abimer_score(mutant: str) -> None:
    """Déforme une fonction du module vigie.mes_modeles.score."""
    from vigie.mes_modeles import score
    if mutant == "fuite":
        def nombre_avant(dossiers, cles, jours):
            return dossiers.groupby(cles)[cles[0]].transform("size") - 1
        score.nombre_avant = nombre_avant
    elif mutant == "decoupage":
        decouper = score.decouper_en_trois

        def au_hasard(dates, *a, **k):
            jeux = decouper(dates, *a, **k)
            return pd.Series(np.random.default_rng(0).permutation(jeux.to_numpy()), index=jeux.index, name=jeux.name)
        score.decouper_en_trois = au_hasard
    elif mutant == "graine":
        from sklearn.ensemble import HistGradientBoostingClassifier

        def sans_graine(graine=0, **reglages):                     # tire au sort la moitié des variables à chaque arbre, sans graine
            return HistGradientBoostingClassifier(max_iter=50, max_features=0.5, categorical_features="from_dtype", random_state=None)
        score.modele = sans_graine


def appliquer(mutant: str) -> None:
    """« ret12:borne » ou « score:fuite » : applique le défaut demandé."""
    cible, _, nom = mutant.partition(":")
    {"ret12": abimer_ret_12, "score": abimer_score}[cible](nom)
