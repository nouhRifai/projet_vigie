"""VOS contrôles. C'est ici que vous écrivez pendant les ateliers (voir ateliers/).

Modèle à copier pour chaque nouveau contrôle :

    @enregistrer
    class NomDuControle(Controle):
        code = "RET-09"                       # code unique : RET-xx pour la retraite, MUT-xx pour les mutuelles
        nom = "Ce que le contrôle vérifie, en une ligne"
        domaine = "prevoyance.retraite"       # ou "prevoyance.mutuelles"
        gravite = Gravite.MOYENNE             # INFO, MOYENNE, ELEVEE ou CRITIQUE
        tables = ("pensionnes",)              # les tables dont le contrôle a besoin
        parametres_defaut = {"seuil": 3}      # les seuils, modifiables dans config/parametres.json

        def verifier(self, jeu):
            t = jeu["pensionnes"]
            return t[...]                     # les lignes en anomalie ; self.p.seuil donne le seuil

        def detail(self, ligne):              # facultatif : une phrase par anomalie
            return f"..."

        def enjeu(self, anomalies):           # facultatif : l'enjeu en DH
            return ...

Puis :  python -m vigie lister      (votre contrôle doit apparaître)
        python -m pytest ateliers/tests/test_mission_1.py
"""
from __future__ import annotations

import pandas as pd  # noqa: F401

from vigie.noyau.controle import Controle, enregistrer  # noqa: F401
from vigie.noyau.resultat import Gravite  # noqa: F401
from vigie.domaines.prevoyance.mutuelles import ratios

# --- écrivez vos contrôles sous cette ligne -----------------------------------------------------------------------
