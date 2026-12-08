"""La classe de base Controle et le registre des contrôles.

Écrire un contrôle, c'est écrire UNE classe :

    @enregistrer
    class MonControle(Controle):
        code = "XXX-01"
        nom = "Ce que le contrôle vérifie"
        domaine = "prevoyance.retraite"
        gravite = Gravite.ELEVEE
        tables = ("pensionnes",)
        parametres_defaut = {"seuil": 10}

        def verifier(self, jeu):
            p = jeu["pensionnes"]
            return p[p.une_colonne > self.p.seuil]      # les lignes en anomalie

Le moteur s'occupe du reste : vérifier que les tables existent, chronométrer, attraper les erreurs,
calculer l'enjeu, produire la synthèse et le rapport.
"""
from __future__ import annotations

import time
from abc import ABC, abstractmethod
from types import SimpleNamespace
from typing import ClassVar

import pandas as pd

from vigie.noyau.resultat import Gravite, ResultatControle


class Controle(ABC):
    """Une règle de contrôle. Les sous-classes définissent les attributs de classe et la méthode verifier()."""

    code: ClassVar[str] = ""
    nom: ClassVar[str] = ""
    domaine: ClassVar[str] = ""
    gravite: ClassVar[Gravite] = Gravite.MOYENNE
    tables: ClassVar[tuple[str, ...]] = ()
    parametres_defaut: ClassVar[dict] = {}
    fiche: ClassVar[str] = ""          # fiche méthode dans fiches/, si le contrôle s'appuie sur une méthode

    def __init__(self, **parametres):
        inconnus = set(parametres) - set(self.parametres_defaut)
        if inconnus:
            raise TypeError(f"{self.code} : paramètre(s) inconnu(s) {sorted(inconnus)} ; "
                            f"attendus : {sorted(self.parametres_defaut)}")
        self.p = SimpleNamespace(**{**self.parametres_defaut, **parametres})

    # ---------------------------------------------------------------- à écrire dans chaque contrôle
    @abstractmethod
    def verifier(self, jeu) -> pd.DataFrame:
        """Renvoie les lignes en anomalie (un DataFrame, vide si tout est conforme)."""

    # ---------------------------------------------------------------- facultatif
    def detail(self, ligne: pd.Series) -> str:
        """Phrase courte qui explique pourquoi cette ligne est en anomalie."""
        return ""

    def enjeu(self, anomalies: pd.DataFrame) -> float | None:
        """Enjeu financier estimé en DH, si la notion a un sens pour ce contrôle."""
        return None

    # ---------------------------------------------------------------- fourni par le noyau
    def executer(self, jeu) -> ResultatControle:
        """Exécute le contrôle sans jamais lever d'exception : une erreur devient un résultat en statut « Erreur »."""
        debut = time.perf_counter()
        vide = pd.DataFrame()
        try:
            manquantes = [t for t in self.tables if t not in jeu]
            if manquantes:
                raise KeyError(f"table(s) absente(s) du jeu de données : {manquantes}")
            anomalies = self.verifier(jeu)
            if not isinstance(anomalies, pd.DataFrame):
                raise TypeError(f"verifier() doit renvoyer un DataFrame, pas {type(anomalies).__name__}")
            anomalies = anomalies.reset_index(drop=True)
            if len(anomalies) and "detail" not in anomalies.columns:
                anomalies["detail"] = [self.detail(ligne) for _, ligne in anomalies.iterrows()]
            enjeu = self.enjeu(anomalies) if len(anomalies) else (0.0 if type(self).enjeu is not Controle.enjeu else None)
            erreur = None
        except Exception as e:                      # un contrôle défaillant ne doit pas arrêter la campagne
            anomalies, enjeu, erreur = vide, None, f"{type(e).__name__} : {e}"
        return ResultatControle(code=self.code, nom=self.nom, domaine=self.domaine, gravite=self.gravite,
                                anomalies=anomalies, enjeu_dh=None if enjeu is None else float(round(enjeu, 2)),
                                duree_s=time.perf_counter() - debut, erreur=erreur, parametres=vars(self.p).copy())

    def __repr__(self) -> str:
        return f"<{type(self).__name__} {self.code} — {self.nom}>"


# -------------------------------------------------------------------- registre
REGISTRE: dict[str, type[Controle]] = {}


def enregistrer(cls: type[Controle]) -> type[Controle]:
    """Décorateur : inscrit la classe au registre. Refuse un contrôle incomplet ou un code déjà pris."""
    for attribut in ("code", "nom", "domaine"):
        if not getattr(cls, attribut, ""):
            raise ValueError(f"{cls.__name__} : l'attribut de classe « {attribut} » est obligatoire")
    existant = REGISTRE.get(cls.code)
    if existant is not None and existant.__qualname__ != cls.__qualname__:
        raise ValueError(f"code {cls.code} déjà utilisé par {existant.__name__}")
    REGISTRE[cls.code] = cls
    return cls


def controles(domaine: str | None = None) -> list[type[Controle]]:
    """Classes de contrôle enregistrées, triées par code. domaine="prevoyance" retient aussi "prevoyance.retraite"."""
    retenus = [c for c in REGISTRE.values()
               if domaine is None or c.domaine == domaine or c.domaine.startswith(domaine + ".")]
    return sorted(retenus, key=lambda c: c.code)
