"""Mission 9 — rapprocher un registre de décès du fichier d'une caisse, et mesurer ce rapprochement.

    python -m vigie.mes_modeles.rapprochement          enchaîne toutes les étapes et écrit la liste des pistes

Les fonctions marquées « FOURNI » sont prêtes. Les autres sont à compléter, dans l'ordre : normaliser, bloquer,
comparer, mesurer, découper, apprendre, choisir le seuil. Un rapprochement par nom désigne une piste à vérifier sur pièce :
ce n'est jamais une preuve. Données fictives, seuils pédagogiques.
"""
from __future__ import annotations

import difflib
import re
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score

from vigie.mes_modeles.donnees import charger

PARTICULES = ("EL", "AL")                        # mots qu'un acte ajoute ou oublie devant un nom : EL IDRISSI, IDRISSI
LETTRES_EQUIVALENTES = {"Y": "I", "Q": "K"}      # deux façons d'écrire le même son : ZYANI et ZIANI, QETTANI et KETTANI
ECART_ANNEES_MAX = 1                             # pédagogique : erreur tolérée sur l'année de naissance
CANDIDATES_MAX_PAR_ACTE = 50                     # pédagogique : au-delà, le blocage ne bloque plus rien et la comparaison dure des minutes
SIMILARITE_DATE_INCONNUE = 0.5                   # pédagogique : une date manquante ne plaide ni pour ni contre
PART_JUGEMENT = 0.3                              # pédagogique : part des personnes mises de côté pour juger
COUT_FAUSSE_ALERTE = 1.0                         # pédagogique : une vérification sur pièce faite pour rien
COUT_DECES_MANQUE = 20.0                         # pédagogique : un décès manqué pèse autant que vingt vérifications inutiles
COLONNES_SIMILARITES = ["sim_nom", "sim_prenom", "sim_date"]


# ====================================================================================================== FOURNI
def sans_accents(texte: str) -> str:
    """FOURNI. Le texte en majuscules, sans accents : « Aïcha » devient « AICHA »."""
    return unicodedata.normalize("NFKD", str(texte)).encode("ascii", "ignore").decode().upper()


def similarite(a: pd.Series, b: pd.Series) -> pd.Series:
    """FOURNI. Ressemblance de 0 à 1 entre deux colonnes de textes, ligne à ligne (1 = identiques).

        similarite(paires.nom_acte, paires.nom)          tolère une lettre en trop, en moins ou déplacée
    La valeur est 2 × (lettres communes dans le même ordre) / (lettres des deux textes) : « SARA » et « SALMA » donnent 6/9.
    Elle est manquante si l'un des deux textes manque.
    """
    couples = list(zip(a, b))
    connus = {(x, y): difflib.SequenceMatcher(None, x, y).ratio() for x, y in set(couples) if isinstance(x, str) and isinstance(y, str)}
    return pd.Series([connus.get(couple, np.nan) for couple in couples], index=a.index, dtype=float)


def similarite_dates(a: pd.Series, b: pd.Series) -> pd.Series:
    """FOURNI. Part des trois éléments d'une date (jour, mois, année) qui concordent : 0, 1/3, 2/3 ou 1.

    Un jour et un mois échangés (3 mai pour 5 mars) comptent pour un seul désaccord : 2/3 si l'année est la même.
    La valeur est manquante si l'une des deux dates manque.
    """
    annee = (a.dt.year == b.dt.year).astype(float)
    a_l_endroit = (a.dt.day == b.dt.day).astype(float) + (a.dt.month == b.dt.month).astype(float)
    echanges = ((a.dt.day == b.dt.month) & (a.dt.month == b.dt.day)).astype(float)
    return ((annee + np.maximum(a_l_endroit, echanges)) / 3).where(a.notna() & b.notna())


def elements_de_date(table: pd.DataFrame, identifiant: str) -> pd.DataFrame:
    """FOURNI. L'identifiant et la date de naissance en trois colonnes : jour, mois, annee. Les lignes sans date sont écartées.

        elements_de_date(actes, "id_acte")               colonnes id_acte, jour, mois, annee
    """
    naissance = table.date_naissance
    elements = pd.DataFrame({identifiant: table[identifiant], "jour": naissance.dt.day, "mois": naissance.dt.month, "annee": naissance.dt.year})
    return elements.dropna().astype({"jour": int, "mois": int, "annee": int})


def rappel_du_blocage(paires_candidates: pd.DataFrame, paires_etiquetees: pd.DataFrame) -> float:
    """FOURNI. Part des VRAIES paires étiquetées (meme_personne == 1) que le blocage a gardées, de 0 à 1.

    Une vraie paire écartée par le blocage est perdue pour toute la suite : aucun score ne la rattrapera.
    Les deux tables ont les colonnes id_acte et id_personne.
    """
    vraies = paires_etiquetees[paires_etiquetees.meme_personne == 1]
    candidates = paires_candidates[["id_acte", "id_personne"]].drop_duplicates()
    suivi = vraies.merge(candidates, on=["id_acte", "id_personne"], how="left", indicator=True, validate="one_to_one")
    return float((suivi._merge == "both").mean())


def score_appris(similarites: pd.DataFrame, poids: pd.Series) -> pd.Series:
    """FOURNI. Le score d'une paire, de 0 à 1 : la somme de ses similarités, chacune multipliée par son poids.

    La constante s'ajoute à la somme, puis la fonction 1 / (1 + exp(-somme)) ramène le tout entre 0 et 1.
    """
    somme = similarites[COLONNES_SIMILARITES] @ poids[COLONNES_SIMILARITES] + poids["constante"]
    return (1 / (1 + np.exp(-somme))).round(6).rename("score")


# ====================================================================================================== À COMPLÉTER
def normaliser(texte: str) -> str:
    """Ramène un nom ou un prénom à une écriture unique, pour que deux graphies de la même personne deviennent identiques.

    Dans l'ordre : majuscules sans accents ; tout ce qui n'est pas une lettre devient une espace ; les mots de
    PARTICULES sont retirés ; les mots restants sont collés ; les lettres de LETTRES_EQUIVALENTES sont remplacées ;
    une lettre répétée n'est gardée qu'une fois. « El-Idrissi » devient « IDRISI », « Ben Jelloun » devient « BENJELOUN ».
    Aller plus loin (retirer les voyelles, couper le nom) rapprocherait aussi des personnes différentes.
    """
    raise NotImplementedError("Mission 9, trou 1 : sans_accents, re.sub pour ne garder que les lettres, .split(), ''.join(...), .replace(...), puis re.sub pour les lettres répétées")


def blocage(actes: pd.DataFrame, personnes: pd.DataFrame, ecart_annees: int = ECART_ANNEES_MAX) -> pd.DataFrame:
    """Les paires candidates : colonnes id_acte et id_personne, une ligne par paire, sans doublon.

    Comparer chaque acte à chaque personne ferait 60 millions de paires. On ne garde qu'une personne dont la date de
    naissance (colonne date_naissance des deux tables) est celle de l'acte, à une erreur courante près :
    - même jour et même mois, et des années qui diffèrent d'au plus `ecart_annees` (la date identique en fait partie) ;
    - ou même année, avec le jour et le mois échangés (3 mai pour 5 mars).
    Exiger la date exacte perdrait toutes les dates mal recopiées. Un acte sans date n'a aucune candidate.
    """
    raise NotImplementedError("Mission 9, trou 2 : elements_de_date(...) pour chaque table, puis deux merge(validate='many_to_many') : sur jour et mois, puis jour et mois croisés")


def comparer(paires: pd.DataFrame) -> pd.DataFrame:
    """Trois similarités séparées pour chaque paire : colonnes sim_nom, sim_prenom et sim_date, même index que `paires`.

    `paires` contient, déjà normalisés : nom_acte, prenom_acte, date_naissance_acte (l'acte) et nom, prenom,
    date_naissance (la personne). Un acte inverse parfois le nom et le prénom : on calcule les similarités à l'endroit
    (nom avec nom, prénom avec prénom) et à l'envers (prénom de l'acte avec nom de la personne, nom de l'acte avec
    prénom de la personne), et l'on garde POUR LES DEUX colonnes le sens dont la somme est la plus forte.
    sim_date vient de similarite_dates ; une date manquante donne SIMILARITE_DATE_INCONNUE.
    """
    raise NotImplementedError("Mission 9, trou 3 : quatre appels à similarite(...), le choix du sens avec .where(...), puis similarite_dates(...).fillna(...)")


def precision_rappel(scores: pd.Series, verite: pd.Series, seuil: float) -> dict:
    """Qualité d'un seuil : on retient les paires dont le score est supérieur ou égal à `seuil`.

    Renvoie {"precision": ..., "rappel": ...}. Précision : parmi les paires retenues, part des vraies (les autres sont
    des fausses alertes). Rappel : parmi les vraies paires, part des retenues (les autres sont des décès manqués).
    `verite` vaut 1 pour une vraie paire, 0 sinon, avec le même index que `scores`.
    """
    raise NotImplementedError("Mission 9, trou 4 : retenues = scores >= seuil ; deux moyennes de `verite` et de `retenues`, chacune sur le bon sous-ensemble")


def decouper_par_personne(paires: pd.DataFrame, part_jugement: float = PART_JUGEMENT, graine: int = 0) -> pd.Series:
    """Renvoie, pour chaque paire, « apprentissage », « jugement » ou « écartée » (même index que `paires`).

    On tire au hasard une part `part_jugement` des PERSONNES (id_personne) : toutes leurs paires servent à juger.
    Parmi les autres paires, celles dont l'acte (id_acte) figure aussi dans le jugement sont écartées ; le reste sert à
    apprendre. Ainsi aucune personne et aucun acte ne sont des deux côtés. Tirer les paires au hasard mettrait la même
    personne des deux côtés : le modèle serait jugé sur des cas qu'il a déjà vus.
    """
    raise NotImplementedError("Mission 9, trou 5a : pd.Series(paires.id_personne.unique()).sample(frac=..., random_state=graine), deux .isin(...), puis np.select")


def apprendre_les_poids(similarites: pd.DataFrame, verite: pd.Series) -> pd.Series:
    """Apprend, sur des paires étiquetées, le poids de chaque similarité : votre premier modèle.

    `similarites` a une colonne par similarité, `verite` vaut 1 pour une vraie paire et 0 sinon. Renvoie une valeur par
    colonne de `similarites`, plus la valeur « constante ». Le modèle est une régression logistique de scikit-learn :
    LogisticRegression().fit(X, y) ; ses poids sont dans .coef_[0] et sa constante dans .intercept_[0].
    """
    raise NotImplementedError("Mission 9, trou 5b : LogisticRegression().fit(similarites, verite), puis une pd.Series des poids, et la constante en plus")


def choisir_seuil(scores: pd.Series, verite: pd.Series, cout_faux_positif: float = COUT_FAUSSE_ALERTE,
                  cout_faux_negatif: float = COUT_DECES_MANQUE) -> float:
    """Le seuil qui coûte le moins cher, parmi les scores observés.

    Pour un seuil donné, on retient les paires dont le score est supérieur ou égal au seuil. Le coût total est :
    cout_faux_positif × (fausses paires retenues) + cout_faux_negatif × (vraies paires non retenues).
    En cas d'égalité, on garde le seuil le plus bas. Le seuil dépend de ce que coûte chaque erreur, pas d'une valeur ronde.
    """
    raise NotImplementedError("Mission 9, trou 6 : une boucle sur np.unique(scores) ; pour chaque seuil, compter les deux sortes d'erreurs et garder le coût")


# ====================================================================================================== FOURNI
def preparer(paires: pd.DataFrame, actes: pd.DataFrame, personnes: pd.DataFrame) -> pd.DataFrame:
    """FOURNI. Ajoute à chaque paire (id_acte, id_personne) les noms, prénoms et dates des deux côtés, noms normalisés.

    Colonnes ajoutées : nom_acte, prenom_acte, date_naissance_acte, puis nom, prenom, date_naissance (la personne).
    """
    cote_acte = actes[["id_acte", "nom", "prenom", "date_naissance"]].rename(
        columns={"nom": "nom_acte", "prenom": "prenom_acte", "date_naissance": "date_naissance_acte"})
    cote_personne = personnes[["id_personne", "nom", "prenom", "date_naissance"]].copy()
    for table, colonnes in ((cote_acte, ["nom_acte", "prenom_acte"]), (cote_personne, ["nom", "prenom"])):
        for colonne in colonnes:
            table[colonne] = table[colonne].map({brut: normaliser(brut) for brut in table[colonne].dropna().unique()})
    return (paires.merge(cote_acte, on="id_acte", how="left", validate="many_to_one")
            .merge(cote_personne, on="id_personne", how="left", validate="many_to_one").set_index(paires.index))


def paires_relues() -> tuple[pd.DataFrame, pd.DataFrame]:
    """FOURNI. Les paires étiquetées par les relecteurs, préparées, et leurs trois similarités."""
    paires = preparer(charger("paires_etiquetees"), charger("registre_etat_civil"), charger("personnes_caisse"))
    return paires, comparer(paires)


def poids_et_seuil(graine: int = 0, cout_faux_positif: float = COUT_FAUSSE_ALERTE, cout_faux_negatif: float = COUT_DECES_MANQUE) -> tuple[pd.Series, float]:
    """FOURNI. Apprend les poids sur les paires d'apprentissage et choisit le seuil sur ces mêmes paires."""
    paires, similarites = paires_relues()
    appris = decouper_par_personne(paires, graine=graine) == "apprentissage"
    poids = apprendre_les_poids(similarites[appris], paires.meme_personne[appris])
    seuil = choisir_seuil(score_appris(similarites[appris], poids), paires.meme_personne[appris], cout_faux_positif, cout_faux_negatif)
    return poids, seuil


def rapprocher(actes: pd.DataFrame, personnes: pd.DataFrame, poids: pd.Series | None = None, seuil: float | None = None) -> pd.DataFrame:
    """FOURNI. Toute la méthode : blocage, préparation, comparaison, score, seuil. Renvoie les pistes retenues.

    `actes` : colonnes id_acte, nom, prenom, date_naissance. `personnes` : colonnes id_personne, nom, prenom, date_naissance.
    Sans `poids` ni `seuil`, ils sont appris sur les paires étiquetées. Colonnes renvoyées : id_acte, id_personne,
    sim_nom, sim_prenom, sim_date, score ; les meilleures pistes d'abord.
    """
    if poids is None or seuil is None:
        poids_appris, seuil_appris = poids_et_seuil()
        poids, seuil = (poids_appris if poids is None else poids), (seuil_appris if seuil is None else seuil)
    candidates = blocage(actes, personnes).reset_index(drop=True)
    if len(candidates) > CANDIDATES_MAX_PAR_ACTE * len(actes):
        raise ValueError(f"le blocage renvoie {len(candidates)} paires pour {len(actes)} actes : c'est trop pour les comparer une à une")
    paires = preparer(candidates, actes, personnes)
    similarites = comparer(paires)
    pistes = paires[["id_acte", "id_personne"]].join(similarites).assign(score=score_appris(similarites, poids))
    return pistes[pistes.score >= seuil].sort_values(["score", "id_acte"], ascending=[False, True]).reset_index(drop=True)


# ====================================================================================================== NIVEAU 2
def appliquer_au_projet(jeu, poids: pd.Series | None = None, seuil: float | None = None) -> pd.DataFrame:
    """Niveau 2. Applique la méthode aux actes du projet qui n'ont pas d'identifiant, face aux pensions en paiement.

    Actes : lignes de jeu["registre_deces_fictif"] dont id_pensionne est vide. Personnes : lignes de jeu["pensionnes"]
    dont statut_paiement vaut « En paiement ». La fonction rapprocher(actes, personnes, poids, seuil) fait le reste, à
    condition de lui donner une colonne id_personne. Colonnes renvoyées, dans cet ordre : id_pensionne, id_acte,
    sim_nom, sim_prenom, sim_date, score. Chaque ligne est une piste à vérifier sur pièce, pas un décès établi.
    """
    raise NotImplementedError("Mission 9, trou 7 : deux filtres (isna, « En paiement »), rename(columns={'id_pensionne': 'id_personne'}), rapprocher(...), puis rename dans l'autre sens")


# ====================================================================================================== FOURNI
def chaine_complete(sortie: Path | None = None, graine: int = 0, cout_faux_positif: float = COUT_FAUSSE_ALERTE,
                    cout_faux_negatif: float = COUT_DECES_MANQUE) -> dict:
    """FOURNI. Enchaîne vos fonctions sur les 3 000 actes, mesure chaque étape et écrit la liste des pistes."""
    actes, personnes = charger("registre_etat_civil"), charger("personnes_caisse")
    paires, similarites = paires_relues()
    verite, jeux = paires.meme_personne, decouper_par_personne(paires, graine=graine)
    poids, seuil = poids_et_seuil(graine, cout_faux_positif, cout_faux_negatif)
    score, candidates = score_appris(similarites, poids), blocage(actes, personnes)

    # 1. le score seul, sur les paires mises de côté pour juger
    juge = jeux == "jugement"
    mesure = precision_rappel(score[juge], verite[juge], seuil)
    retenue = score >= seuil
    # 2. les vraies paires jugées, suivies d'un bout à l'autre : une paire écartée avant le score ne sera jamais retenue
    suivi = paires[["id_acte", "id_personne"]].merge(candidates.assign(candidate=True), on=["id_acte", "id_personne"], how="left", validate="one_to_one")
    candidate = suivi.candidate.notna().set_axis(paires.index)
    vraie_jugee = juge & (verite == 1)
    # 3. la liste complète, et ce que les relecteurs en avaient dit
    pistes = rapprocher(actes, personnes, poids, seuil)
    avis = pistes.merge(paires[["id_acte", "id_personne", "meme_personne"]], on=["id_acte", "id_personne"], how="left", validate="one_to_one").meme_personne
    pistes["relecture"] = avis.map({1: "confirmée", 0: "écartée"}).fillna("jamais relue")
    bilan = {"paires_candidates": len(candidates), "rappel_du_blocage": round(rappel_du_blocage(candidates, paires), 4),
             "paires_par_jeu": {nom: int(nombre) for nom, nombre in jeux.value_counts().items()},
             "poids": poids.round(2).to_dict(), "seuil": round(seuil, 3),
             "classement_des_paires_jugees": {"score_appris": round(float(average_precision_score(verite[juge], score[juge])), 3),
                                              "simple_somme": round(float(average_precision_score(verite[juge], similarites[juge].sum(axis=1))), 3)},
             "paires_jugees": {"vraies_paires": int(vraie_jugee.sum()), "precision": round(mesure["precision"], 3), "rappel": round(mesure["rappel"], 3),
                               "fausses_alertes": int((juge & retenue & (verite == 0)).sum()), "deces_manques": int((vraie_jugee & ~retenue).sum())},
             "deces_manques_de_bout_en_bout": {"perdus_au_blocage": int((vraie_jugee & ~candidate).sum()),
                                               "sous_le_seuil": int((vraie_jugee & candidate & ~retenue).sum())},
             "pistes": {"total": len(pistes), "actes": int(pistes.id_acte.nunique()), "relues_vraies": int((avis == 1).sum()),
                        "relues_fausses": int((avis == 0).sum()), "jamais_relues": int(avis.isna().sum())}}
    if sortie is not None:
        sortie.mkdir(parents=True, exist_ok=True)
        lisible = (pistes.merge(actes.add_suffix("_acte").rename(columns={"id_acte_acte": "id_acte"}), on="id_acte", validate="many_to_one")
                   .merge(personnes, on="id_personne", validate="many_to_one"))
        colonnes = ["id_personne", "nom", "prenom", "date_naissance", "commune", "id_acte", "nom_acte", "prenom_acte",
                    "date_naissance_acte", "commune_acte", "date_deces_acte", *COLONNES_SIMILARITES, "score", "relecture"]
        lisible[colonnes].to_csv(sortie / "pistes_mission_9.csv", index=False, float_format="%.3f")
    return bilan


if __name__ == "__main__":
    b = chaine_complete(Path(__file__).resolve().parents[2] / "resultats")
    j, m, p, c = b["paires_jugees"], b["deces_manques_de_bout_en_bout"], b["pistes"], b["classement_des_paires_jugees"]
    print(f"Blocage : {b['paires_candidates']} paires candidates au lieu de 60 millions ; il garde {b['rappel_du_blocage']:.1%} des vraies paires.")
    print(f"Paires relues : {b['paires_par_jeu']}")
    print(f"Poids appris : {b['poids']}")
    print(f"Classement des paires mises de côté pour juger (précision moyenne, 1 = parfait) : score appris {c['score_appris']}, "
          f"simple somme des trois similarités {c['simple_somme']}")
    print(f"Seuil choisi pour des coûts de {COUT_FAUSSE_ALERTE:g} (fausse alerte) et {COUT_DECES_MANQUE:g} (décès manqué) : {b['seuil']}")
    print(f"\nAu seuil choisi, sur les paires mises de côté pour juger ({j['vraies_paires']} vraies paires) :")
    print(f"  précision {j['precision']:.0%}, rappel {j['rappel']:.0%} : {j['fausses_alertes']} fausses alertes, {j['deces_manques']} décès manqués")
    print(f"De bout en bout, sur ces mêmes vraies paires : {m['perdus_au_blocage']} perdues dès le blocage, {m['sous_le_seuil']} autres sous le seuil.")
    print(f"\nListe écrite : {p['total']} pistes pour {p['actes']} actes. Les relecteurs en avaient confirmé {p['relues_vraies']} "
          f"et écarté {p['relues_fausses']} ; {p['jamais_relues']} n'ont jamais été relues.")
    print("Chaque piste est à vérifier sur pièce : aucune n'est une preuve.")
