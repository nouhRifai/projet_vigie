"""Mission 3, niveau 2 : ne comparer que deux exercices qui se suivent, et juger une baisse par rapport au secteur.

    python -m pytest ateliers/tests/test_mission_3_niveau2.py
"""
import pandas as pd

from vigie import REGISTRE


def declarations(masses: dict) -> pd.DataFrame:
    """declarations({"E1": {2023: 1000, 2025: 500}}) : une ligne par employeur et par exercice déclaré."""
    lignes = [(employeur, exercice, float(masse)) for employeur, par_exercice in masses.items() for exercice, masse in par_exercice.items()]
    t = pd.DataFrame(lignes, columns=["id_employeur", "exercice", "masse_salariale_declaree_dh"])
    echeance = pd.to_datetime(t.exercice.add(1).astype(str) + "-01-31")
    return t.assign(cotisations_dues_dh=0.2 * t.masse_salariale_declaree_dh, cotisations_versees_dh=0.2 * t.masse_salariale_declaree_dh,
                    date_limite_versement=echeance, date_versement=echeance)


def employeurs(secteurs: dict) -> pd.DataFrame:
    """employeurs({"E1": "BTP"}) : la table des employeurs, avec leur secteur."""
    return pd.DataFrame({"id_employeur": list(secteurs), "raison_sociale": [f"Société {e}" for e in secteurs],
                         "secteur": list(secteurs.values()), "ville": "Rabat", "effectif_declare": 10})


def signales(resultat) -> set:
    return set(zip(resultat.anomalies.id_employeur, resultat.anomalies.exercice.astype(int))) if resultat.nb else set()


# ---------------------------------------------------------------- des exercices consécutifs
def test_un_exercice_manquant_n_est_pas_un_exercice_precedent(petit_jeu, lancer_sur):
    jeu = petit_jeu(declarations_employeurs=declarations({
        "E1": {2023: 1000, 2025: 500},                    # 2024 n'est pas déclaré : 2025 ne se compare à rien
        "E2": {2023: 1000, 2024: 600, 2025: 590},         # 2024 : -40 % sur un an
        "E3": {2023: 1000, 2024: 990, 2025: 500},         # 2025 : -49,5 % sur un an
        "E4": {2022: 1000, 2025: 100}}),                  # trois ans d'écart : rien à comparer
        employeurs=employeurs({"E1": "BTP", "E2": "BTP", "E3": "BTP", "E4": "BTP"}))
    trouves = signales(lancer_sur(jeu, "RET-10", baisse_max_pct=30.0))
    assert ("E1", 2025) not in trouves and ("E4", 2025) not in trouves, \
        "2025 a été comparé à 2023 (ou à 2022) : la ligne précédente n'est l'exercice précédent que si les exercices se suivent"
    assert trouves == {("E2", 2024), ("E3", 2025)}


# ---------------------------------------------------------------- le paramètre « reference »
def test_la_reference_par_defaut_garde_le_resultat_du_socle(lancer):
    # tous les employeurs du projet déclarent 2023, 2024 et 2025 sans trou : on retrouve les quatre employeurs de la mission
    assert sorted(lancer("RET-10", reference="exercice_precedent").anomalies.id_employeur) == ["EMP0247", "EMP0368", "EMP0512", "EMP0542"]
    assert REGISTRE["RET-10"].parametres_defaut["reference"] == "exercice_precedent", "la valeur par défaut doit garder le comportement du socle"


def deux_secteurs() -> dict:
    declares = declarations({"B1": {2023: 1000, 2024: 600, 2025: 360},        # BTP : -40 % en 2024, puis -40 % en 2025
                             "B2": {2023: 1000, 2024: 1000, 2025: 600},       # BTP : stable, puis -40 %
                             "B3": {2023: 1000, 2024: 1000, 2025: 600},       # BTP : stable, puis -40 %
                             "C1": {2023: 1000, 2024: 1000, 2025: 1000},      # Commerce : stable
                             "C2": {2023: 1000, 2024: 1000, 2025: 1000},      # Commerce : stable
                             "C3": {2023: 1000, 2024: 1000, 2025: 600}})      # Commerce : stable, puis -40 %
    secteurs = employeurs({"B1": "BTP", "B2": "BTP", "B3": "BTP", "C1": "Commerce", "C2": "Commerce", "C3": "Commerce"})
    return {"declarations_employeurs": declares, "employeurs": secteurs}


def test_reference_secteur_sur_deux_secteurs(petit_jeu, lancer_sur):
    jeu = petit_jeu(**deux_secteurs())
    # sans le secteur : toutes les baisses de 40 % sortent
    assert signales(lancer_sur(jeu, "RET-10", reference="exercice_precedent")) == {("B1", 2024), ("B1", 2025), ("B2", 2025), ("B3", 2025), ("C3", 2025)}
    # baisse médiane, par secteur et par exercice :   BTP 2024 : 0 %   BTP 2025 : 40 %   Commerce 2024 : 0 %   Commerce 2025 : 0 %
    # en 2025 tout le BTP baisse de 40 % : aucun de ses employeurs ne s'écarte de son secteur. B1 en 2024 et C3 en 2025, si.
    trouves = signales(lancer_sur(jeu, "RET-10", reference="secteur"))
    assert ("C3", 2025) in trouves, "C3 baisse de 40 % quand le Commerce est stable : la médiane doit être celle de SON secteur, pas de tous les employeurs"
    assert ("B1", 2024) in trouves, "B1 baisse de 40 % en 2024 quand le BTP est stable cette année-là : la médiane se calcule par secteur ET par exercice"
    assert trouves == {("B1", 2024), ("C3", 2025)}
    assert signales(lancer_sur(jeu, "RET-10", reference="secteur", baisse_max_pct=50.0)) == set(), "le seuil s'applique à l'écart au secteur"


def test_reference_secteur_un_employeur_en_double_arrete_le_controle(petit_jeu):
    tables = deux_secteurs()
    tables["employeurs"] = pd.concat([tables["employeurs"], tables["employeurs"].head(1)], ignore_index=True)       # B1 figure deux fois
    resultat = REGISTRE["RET-10"](reference="secteur").executer(petit_jeu(**tables))
    assert resultat.erreur is not None, \
        "un employeur en double dans la table employeurs compte ses déclarations deux fois : la jointure doit le refuser (validate=)"


def test_reference_secteur_sur_les_donnees_du_projet(lancer):
    anomalies = lancer("RET-10", reference="secteur").anomalies
    # en 2024, l'évolution médiane de chaque secteur est une HAUSSE de 3,4 à 3,9 %. Mesurés à leur secteur, les quatre
    # employeurs du socle restent signalés, et EMP0394 s'y ajoute : -28,2 % quand les Services font +3,6 %, soit 31,8 points d'écart.
    assert sorted(anomalies.id_employeur) == ["EMP0247", "EMP0368", "EMP0394", "EMP0512", "EMP0542"] and set(anomalies.exercice) == {2024}
