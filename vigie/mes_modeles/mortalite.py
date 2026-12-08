"""Mission 14 — la mortalité observée chez les pensionnés, et ce qu'elle change aux engagements du régime.

    python -m vigie.mes_modeles.mortalite          enchaîne toutes les étapes et affiche les deux tableaux

Les fonctions marquées « FOURNI » sont prêtes. Les autres sont à compléter, dans l'ordre : exposés et décès,
observés et attendus, rapport et intervalle, table ajustée, mesures du régime.
Un an de décès, c'est peu : l'intervalle fait partie du résultat. Tous les choix de méthode sont pédagogiques.
Données fictives, régime fictif, table de mortalité fictive.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from vigie import JeuDeDonnees
from vigie.domaines import DOMAINES
from vigie.domaines.prevoyance import actuariat

RACINE = Path(__file__).resolve().parents[2]
JOURS_PAR_AN = 365.25
BORNES_TRANCHES = (65, 70, 75, 80, 85, 90)       # pédagogique : des tranches de cinq ans
Z_90, Z_95 = 1.645, 1.960                        # largeur de l'intervalle, en écarts-types : 90 % ou 95 % des cas (niveau pédagogique)
HORIZON_PROJECTION = 40                          # pédagogique : nombre d'années projetées


# ====================================================================================================== FOURNI
def tables_du_projet() -> JeuDeDonnees:
    """FOURNI. Les tables de prévoyance sociale du projet : pensionnés, registre des décès, table de mortalité…"""
    domaine = DOMAINES["prevoyance"]
    return JeuDeDonnees.charger(RACINE / "donnees" / domaine.dossier, domaine.contrat)


def periode_du_registre(registre: pd.DataFrame) -> tuple[pd.Timestamp, pd.Timestamp]:
    """FOURNI. La période réellement couverte par le registre : du premier au dernier décès enregistré."""
    return registre.date_deces.min(), registre.date_deces.max()


def duree_en_annees(debut: pd.Timestamp, fin: pd.Timestamp) -> float:
    """FOURNI. Durée de la période en années, premier et dernier jours compris."""
    return ((fin - debut).days + 1) / JOURS_PAR_AN


def age_revolu(dates_naissance: pd.Series, date: pd.Timestamp) -> pd.Series:
    """FOURNI. Âge en années entières à une date donnée (même calcul que dans actuariat.py)."""
    return ((date - dates_naissance).dt.days // JOURS_PAR_AN).astype(int)


def tranche_d_age(ages: pd.Series, bornes: tuple[int, ...] = BORNES_TRANCHES) -> pd.Series:
    """FOURNI. La tranche de chaque âge : « moins de 65 ans », « 65 à 69 ans », …, « 90 ans et plus »."""
    noms = [f"moins de {bornes[0]} ans", *(f"{a} à {b - 1} ans" for a, b in zip(bornes, bornes[1:])), f"{bornes[-1]} ans et plus"]
    return pd.cut(ages, [-np.inf, *bornes, np.inf], right=False, labels=noms).rename("tranche_age")


# ====================================================================================================== À COMPLÉTER
def exposes_et_deces(pensionnes: pd.DataFrame, registre: pd.DataFrame, debut: pd.Timestamp, fin: pd.Timestamp) -> pd.DataFrame:
    """Une ligne par pensionné EXPOSÉ au risque de décès pendant la période (index id_pensionne).

    Colonnes :
    - age      âge révolu au `debut` (fonction age_revolu) ;
    - decede   True si un acte du registre, rattaché par id_pensionne, porte un décès entre `debut` et `fin` compris.

    Est exposé le pensionné présent au début de la période : pension liquidée au plus tard le `debut`, et aucun
    décès enregistré avant le `debut`. Il compte pour une période entière, même s'il décède en cours de route.
    Simplification pédagogique : les pensions liquidées PENDANT la période sont laissées de côté, avec leurs décès.
    On compare ainsi des décès et des personnes qui viennent de la même population.
    Les actes sans id_pensionne ne sont rattachés à personne : ils ne comptent pas ici.
    """
    raise NotImplementedError("Mission 14, trou 1 : écarter les actes sans id_pensionne ; merge(how='left', validate='one_to_one') ; deux filtres ; .between(debut, fin)")


def observes_et_attendus(exposes: pd.DataFrame, table: pd.DataFrame, duree_annees: float = 1.0,
                         bornes: tuple[int, ...] = BORNES_TRANCHES) -> pd.DataFrame:
    """Par tranche d'âge (index tranche_age, toutes les tranches) : `exposes`, `deces_observes`, `deces_attendus`.

    `exposes` : une ligne par personne, colonnes age et decede. `table` : colonnes age et qx.
    qx est la probabilité de décéder dans l'ANNÉE quand on a l'âge x. Sur la période, on attend donc d'une personne
    d'âge x : qx × duree_annees décès (proportion pédagogique). Les décès attendus d'une tranche sont la somme
    sur ses personnes. Chaque personne garde le qx de SON âge : la tranche ne sert qu'à regrouper, à la fin.
    """
    raise NotImplementedError("Mission 14, trou 2 : merge sur « age » avec validate='many_to_one' ; tranche_d_age(...) ; groupby(..., observed=False).agg(...)")


def rapport_observe_attendu(observes: pd.Series, attendus: pd.Series, z: float = Z_90) -> pd.DataFrame:
    """Rapport décès observés / décès attendus et son intervalle : colonnes `rapport`, `bas`, `haut` (même index).

    Rapport de 1 : autant de décès que la table en prévoit. En dessous de 1 : moins de décès que prévu.
    Intervalle (approximation de Poisson, choix pédagogique) : par le seul hasard, un nombre de décès varie d'une
    année à l'autre d'environ sa racine carrée. On prend donc observés ± z × racine(observés), divisé par les attendus.
    z = 1,645 couvre 90 % des cas ; z = 1,960 en couvre 95 %. Une borne basse négative est ramenée à 0.
    En dessous d'une trentaine de décès, cette approximation est grossière.
    """
    raise NotImplementedError("Mission 14, trou 3 : marge = z * np.sqrt(observes) ; trois colonnes divisées par les attendus ; .clip(lower=0) sur la borne basse")


def table_ajustee(table: pd.DataFrame, coefficient: float) -> pd.DataFrame:
    """Une COPIE de la table de mortalité où chaque qx est multiplié par `coefficient`, sans jamais dépasser 1.

    `coefficient` est le rapport observé / attendu. Simplification pédagogique : le même coefficient à tous les âges,
    y compris aux âges des cotisants, que l'on n'a pas observés. La table reçue n'est pas modifiée.
    """
    raise NotImplementedError("Mission 14, trou 4 : table.assign(qx=...) renvoie une copie ; .clip(upper=1) plafonne une probabilité")


def mesures_du_regime(structure: pd.DataFrame, table: pd.DataFrame, params: dict, horizon: int = HORIZON_PROJECTION) -> dict:
    """Ce que la table de mortalité `table` fait dire au bilan actuariel simplifié du projet (actuariat.py).

    Renvoie un dictionnaire de quatre mesures :
    - engagements_mdh      droits acquis à la date d'arrêté, en MDH : actuariat.engagements(...)["total_mdh"]
    - prefinancement_pct   part des engagements couverte par les réserves : actuariat.taux_prefinancement(...)
    - premier_deficit      première année où le solde global est négatif : actuariat.premier_deficit(projection)
    - horizon_viabilite    année où les réserves sont épuisées, None si elles tiennent : actuariat.horizon_viabilite(projection)
    La projection est celle de actuariat.projeter(structure, table, params, horizon=horizon).
    """
    raise NotImplementedError("Mission 14, trou 5 : une projection, puis quatre appels aux fonctions de actuariat.py, toujours avec la table reçue")


# ====================================================================================================== FOURNI
def chaine_complete(z: float = Z_90) -> dict:
    """FOURNI. Enchaîne vos fonctions sur les données du projet : tableau par tranche d'âge, puis effet sur le régime."""
    jeu = tables_du_projet()
    pensionnes, registre, table = jeu["pensionnes"], jeu["registre_deces_fictif"], jeu["table_mortalite_fictive"]
    debut, fin = periode_du_registre(registre)
    exposes = exposes_et_deces(pensionnes, registre, debut, fin)
    tranches = observes_et_attendus(exposes, table, duree_en_annees(debut, fin))
    tranches.index = tranches.index.astype(str)
    tranches.loc["Ensemble"] = tranches.sum()
    tranches = tranches.join(rapport_observe_attendu(tranches.deces_observes, tranches.deces_attendus, z))
    ensemble = tranches.loc["Ensemble"]
    structure = actuariat.structure_par_age(jeu["affilies"], pensionnes, jeu.date_arrete)
    hypotheses = {"table fictive, sans ajustement": 1.0, "borne basse de l'intervalle": float(ensemble.bas),
                  "rapport observé / attendu": float(ensemble.rapport), "borne haute de l'intervalle": float(ensemble.haut)}
    regime = pd.DataFrame.from_dict({nom: {"coefficient": round(coefficient, 3),
                                           **mesures_du_regime(structure, table_ajustee(table, coefficient), jeu.parametres)}
                                     for nom, coefficient in hypotheses.items()}, orient="index")
    return {"debut": debut, "fin": fin, "actes_sans_identifiant": int(registre.id_pensionne.isna().sum()),
            "tranches": tranches, "regime": regime}


if __name__ == "__main__":
    resultat = chaine_complete()
    print(f"Période couverte par le registre : du {resultat['debut']:%d/%m/%Y} au {resultat['fin']:%d/%m/%Y}.")
    print(f"{resultat['actes_sans_identifiant']} actes du registre ne sont rattachés à aucun pensionné : ils ne sont pas comptés.\n")
    print("Décès observés et attendus chez les pensionnés présents au début de la période (intervalle à 90 %) :")
    print(resultat["tranches"].round({"deces_attendus": 1, "rapport": 3, "bas": 3, "haut": 3}).to_string())
    print("\nEffet sur le bilan actuariel simplifié, selon le coefficient appliqué à la table :")
    print(resultat["regime"].to_string())
    print("\nUn an d'observation ne suffit pas à changer une table de mortalité : ces chiffres montrent une sensibilité, pas une décision.")
