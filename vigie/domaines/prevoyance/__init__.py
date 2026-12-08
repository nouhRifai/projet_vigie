"""Domaine prévoyance sociale : retraite, mutuelles et assurance maladie. Régime et mutuelles FICTIFS."""
from vigie.domaines.prevoyance.contrat import CONTRAT
from vigie.domaines.prevoyance import mes_controles, mutuelles, retraite  # noqa: F401  (l'import enregistre les contrôles)

__all__ = ["CONTRAT"]
