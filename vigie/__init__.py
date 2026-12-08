"""Vigie — moteur de contrôle sur pièces en Python.

Projet de formation : toutes les données sont FICTIVES et tous les seuils sont PÉDAGOGIQUES.

    from vigie import JeuDeDonnees, Moteur
    jeu = JeuDeDonnees.charger("donnees/prevoyance_sociale")
    campagne = Moteur(jeu).lancer(domaine="prevoyance")
    print(campagne.synthese())
"""
from vigie.noyau.controle import REGISTRE, Controle, controles, enregistrer
from vigie.noyau.donnees import JeuDeDonnees, Table
from vigie.noyau.moteur import Campagne, Moteur
from vigie.noyau.resultat import Gravite, ResultatControle

__version__ = "1.0.0"
__all__ = ["Controle", "enregistrer", "controles", "REGISTRE", "JeuDeDonnees", "Table", "Moteur", "Campagne",
           "Gravite", "ResultatControle"]
