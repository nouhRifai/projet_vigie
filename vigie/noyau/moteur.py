"""Le moteur lance les contrôles ; la campagne garde les résultats, la synthèse et le manifeste."""
from __future__ import annotations

import json
import logging
import platform
from datetime import datetime
from pathlib import Path

import pandas as pd

from vigie.noyau.controle import Controle, controles
from vigie.noyau.resultat import ResultatControle

journal = logging.getLogger("vigie")


class Campagne:
    """Résultat d'une exécution du moteur."""

    def __init__(self, jeu, resultats: list[ResultatControle], debut: datetime, domaine: str | None):
        self.jeu, self.resultats, self.debut, self.domaine = jeu, resultats, debut, domaine

    def __getitem__(self, code: str) -> ResultatControle:
        for r in self.resultats:
            if r.code == code:
                return r
        raise KeyError(f"aucun contrôle {code} dans cette campagne")

    def synthese(self) -> pd.DataFrame:
        """Une ligne par contrôle, les plus graves et les plus chargés en premier."""
        ordre = sorted(self.resultats, key=lambda r: (-int(r.gravite), -r.nb, r.code))
        return pd.DataFrame([r.ligne_synthese() for r in ordre])

    def anomalies(self) -> pd.DataFrame:
        """Toutes les anomalies au format long : code, contrôle, gravité, référence (1re colonne), détail."""
        lignes = []
        for r in self.resultats:
            if r.nb:
                a = r.anomalies
                lignes.append(pd.DataFrame({"code": r.code, "controle": r.nom, "gravite": r.gravite.libelle,
                                            "reference": a.iloc[:, 0].astype(str), "detail": a["detail"].astype(str)}))
        vide = pd.DataFrame(columns=["code", "controle", "gravite", "reference", "detail"])
        return pd.concat(lignes, ignore_index=True) if lignes else vide

    def manifeste(self) -> dict:
        """Ce qu'il faut conserver pour pouvoir refaire et justifier la campagne."""
        import vigie
        return {
            "outil": f"vigie {vigie.__version__}", "python": platform.python_version(), "pandas": pd.__version__,
            "debut": self.debut.isoformat(timespec="seconds"), "domaine": self.domaine,
            "source": str(self.jeu.source) if self.jeu.source else None,
            "empreintes_sha256": self.jeu.empreintes(),
            "controles": [{"code": r.code, "statut": r.statut, "nb_anomalies": r.nb, "parametres": r.parametres}
                          for r in self.resultats],
        }

    def exporter(self, dossier) -> dict[str, Path]:
        """Écrit le classeur Excel et le manifeste JSON dans le dossier. Renvoie les chemins écrits."""
        from vigie.noyau.rapport import exporter_excel
        dossier = Path(dossier)
        dossier.mkdir(parents=True, exist_ok=True)
        suffixe = f"{self.domaine or 'tous'}_{self.debut:%Y-%m-%d}"
        classeur = exporter_excel(self, dossier / f"campagne_{suffixe}.xlsx")
        manifeste = dossier / f"manifeste_{suffixe}.json"
        manifeste.write_text(json.dumps(self.manifeste(), ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        return {"classeur": classeur, "manifeste": manifeste}


class Moteur:
    """Exécute des contrôles sur un jeu de données."""

    def __init__(self, jeu):
        self.jeu = jeu

    def lancer(self, domaine: str | None = None, codes: list[str] | None = None,
               parametres: dict[str, dict] | None = None) -> Campagne:
        """Lance les contrôles du domaine (ou la liste de codes). parametres = {"RET-05": {"tolerance_pct": 5}}
        remplace les valeurs par défaut sans toucher au code."""
        parametres = parametres or {}
        classes: list[type[Controle]] = controles(domaine)
        if codes is not None:
            inconnus = set(codes) - {c.code for c in classes}
            if inconnus:
                raise KeyError(f"code(s) de contrôle inconnu(s) : {sorted(inconnus)}")
            classes = [c for c in classes if c.code in codes]
        debut = datetime.now()
        resultats = []
        for cls in classes:
            try:
                resultat = cls(**parametres.get(cls.code, {})).executer(self.jeu)
            except TypeError as e:                       # paramètre inconnu dans le fichier de configuration
                resultat = _resultat_erreur(cls, str(e))
            journal.info("%s %-10s %5d anomalie(s) %s", resultat.code, resultat.statut, resultat.nb, resultat.erreur or "")
            resultats.append(resultat)
        return Campagne(self.jeu, resultats, debut, domaine)


def _resultat_erreur(cls, message: str) -> ResultatControle:
    return ResultatControle(code=cls.code, nom=cls.nom, domaine=cls.domaine, gravite=cls.gravite,
                            anomalies=pd.DataFrame(), erreur=f"TypeError : {message}")
