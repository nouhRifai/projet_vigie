"""Les domaines métier. Importer ce paquet enregistre tous les contrôles.

Ajouter un domaine : créer un sous-paquet, y écrire des contrôles décorés par @enregistrer, puis le déclarer ici.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from vigie.domaines import assurance, prevoyance
from vigie.noyau.donnees import Table


@dataclass(frozen=True)
class Domaine:
    nom: str
    libelle: str
    dossier: str                                   # sous-dossier de donnees/
    contrat: dict[str, Table] = field(default_factory=dict)


DOMAINES = {
    "prevoyance": Domaine("prevoyance", "Prévoyance sociale", "prevoyance_sociale", prevoyance.CONTRAT),
    "assurance": Domaine("assurance", "Assurance (exemple d'extension)", "assurance", assurance.CONTRAT),
}
