"""Mission 5, niveau 2 : le délai médian de liquidation par groupe, sans oublier les demandes encore en instance.

    python -m pytest ateliers/tests/test_mission_5_niveau2.py
"""
import pandas as pd

from vigie.domaines.prevoyance import mes_controles

ARRETE = pd.Timestamp("2026-09-30")


def pensions(*lignes) -> pd.DataFrame:
    """pensions(("Droit propre", "2026-01-01", 10), ...) : type de pension, date de la demande, délai de liquidation en jours."""
    t = pd.DataFrame(lignes, columns=["type_pension", "date_demande", "delai"])
    t.insert(0, "id_pensionne", [f"P{numero}" for numero in range(1, len(t) + 1)])
    t["date_demande"] = pd.to_datetime(t.date_demande)
    return t.assign(date_liquidation=t.date_demande + pd.to_timedelta(t.delai, unit="D"), pension_mensuelle_dh=3000.0,
                    statut_paiement="En paiement").drop(columns="delai")


def instances(*lignes) -> pd.DataFrame:
    """instances(("Droit propre", 40), ...) : type de pension, nombre de jours d'attente à la date d'arrêté."""
    t = pd.DataFrame(lignes, columns=["type_pension", "attente"])
    t.insert(0, "id_demande", [f"D{numero}" for numero in range(1, len(t) + 1)])
    return t.assign(date_demande=ARRETE - pd.to_timedelta(t.attente, unit="D")).drop(columns="attente")


def petit_regime(petit_jeu):
    return petit_jeu(date_arrete="2026-09-30",
                     pensionnes=pensions(("Droit propre", "2026-01-01", 10), ("Droit propre", "2026-01-01", 20), ("Droit propre", "2026-01-01", 30),
                                         ("Réversion", "2026-01-01", 10), ("Réversion", "2026-01-01", 20), ("Réversion", "2026-01-01", 30),
                                         ("Réversion", "2020-01-01", 300), ("Réversion", "2020-01-01", 400)),      # deux demandes anciennes
                     demandes_en_instance=instances(("Droit propre", 40), ("Droit propre", 50)))


def test_delais_par_groupe_les_demandes_en_instance_comptent(petit_jeu):
    t = mes_controles.delais_par_groupe(petit_regime(petit_jeu), "type_pension", nb_tirages=20).set_index("type_pension")
    assert t.nb_clos.to_dict() == {"Droit propre": 3, "Réversion": 3} and t.nb_en_instance.to_dict() == {"Droit propre": 2, "Réversion": 0}
    assert t.mediane_dossiers_clos_j.to_dict() == {"Droit propre": 20.0, "Réversion": 20.0}
    # Droit propre : 5 demandes, dont 2 attendent encore depuis 40 et 50 jours. Après 10 jours, 4 sur 5 attendent (80 %) ;
    # après 20 jours, 60 % ; après 30 jours, 40 % : la moitié des demandes n'est servie qu'au bout de 30 jours, pas de 20.
    assert t.mediane_kaplan_meier_j["Droit propre"] == 30.0, \
        "médiane calculée sur les seuls dossiers clos : les deux demandes qui attendent encore ont été oubliées"
    assert t.mediane_kaplan_meier_j["Réversion"] == 20.0, "sans demande en instance, les deux médianes sont égales"


def test_delais_par_groupe_depuis_est_un_parametre(petit_jeu):
    jeu = petit_regime(petit_jeu)
    recent = mes_controles.delais_par_groupe(jeu, "type_pension", nb_tirages=20).set_index("type_pension")
    tout = mes_controles.delais_par_groupe(jeu, "type_pension", depuis="2019-01-01", nb_tirages=20).set_index("type_pension")
    # les deux réversions demandées en 2020 (300 et 400 jours) n'entrent que si l'on remonte assez loin : 10, 20, 30, 300, 400
    assert recent.nb_clos["Réversion"] == 3 and tout.nb_clos["Réversion"] == 5 and tout.mediane_dossiers_clos_j["Réversion"] == 30.0


def test_delais_par_groupe_sur_les_donnees_du_projet(jeu):
    t = mes_controles.delais_par_groupe(jeu, "type_pension", nb_tirages=50).set_index("type_pension")
    # demandes déposées depuis le 1er juillet 2025 : 621 pensions de droit propre liquidées et 335 en instance ;
    # 557 réversions liquidées et 85 en instance (soit 1 178 et 420, comme l'indicateur delais_de_liquidation du projet)
    assert t.nb_clos.to_dict() == {"Droit propre": 621, "Réversion": 557} and t.nb_en_instance.to_dict() == {"Droit propre": 335, "Réversion": 85}
    assert t.mediane_dossiers_clos_j.to_dict() == {"Droit propre": 46.0, "Réversion": 43.0}
    # droit propre : un tiers des demandes attend encore, la médiane passe de 46 à 65 jours.
    # réversion : une demande sur huit attend encore, la médiane passe de 43 à 46 jours.
    assert t.mediane_kaplan_meier_j.to_dict() == {"Droit propre": 65.0, "Réversion": 46.0}, \
        "médiane calculée sur les seuls dossiers clos : elle doit tenir compte des demandes en instance (classe KaplanMeier)"


def test_delais_par_groupe_intervalle_par_reechantillonnage(jeu):
    t = mes_controles.delais_par_groupe(jeu, "type_pension", nb_tirages=100, graine=1).set_index("type_pension")
    assert (t.bas_j <= t.mediane_kaplan_meier_j).all() and (t.mediane_kaplan_meier_j <= t.haut_j).all()
    # mesuré avec le corrigé sur 20 graines (100 tirages) : droit propre, bas de 60 à 62 jours et haut de 70 à 74 jours ;
    # réversion, bas de 43 à 44 jours et haut de 47 à 49 jours. Les bornes ci-dessous laissent de la marge.
    assert 52 <= t.bas_j["Droit propre"] < t.haut_j["Droit propre"] <= 84, "l'intervalle doit refléter l'incertitude du rééchantillonnage"
    assert 38 <= t.bas_j["Réversion"] <= t.haut_j["Réversion"] <= 55
    assert t.bas_j["Droit propre"] > t.haut_j["Réversion"], \
        "chaque groupe a son propre intervalle : ceux du droit propre et de la réversion ne se recouvrent pas"
    encore = mes_controles.delais_par_groupe(jeu, "type_pension", nb_tirages=100, graine=1).set_index("type_pension")
    assert encore.equals(t), "même graine, même résultat"
