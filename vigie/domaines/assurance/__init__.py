"""Domaine assurance : EXEMPLE D'EXTENSION. Deux contrôles suffisent à montrer comment brancher un nouveau domaine."""
from vigie.noyau.donnees import Table
from vigie.domaines.assurance import solvabilite  # noqa: F401  (l'import enregistre les contrôles)

CONTRAT = {
    "entreprises": Table(cle="code_entreprise", dates=("date_agrement",)),
    "etats_prudentiels": Table(obligatoires=("code_entreprise", "periode", "marge_requise_mdh", "marge_constituee_mdh"),
                               dates=("date_limite_depot", "date_depot"), positives=("marge_requise_mdh",)),
}
