"""Mission 13, partie A — VOS tests du contrôle RET-12, écrits AVANT le contrôle.

    python -m pytest ateliers/mes_tests/test_ret_12.py -q

Chaque test suit trois temps (AAA) :
    Arrange  — préparer un petit tableau écrit à la main, dont vous connaissez la réponse ;
    Act      — exécuter le contrôle ;
    Assert   — vérifier UNE chose, avec un message qui dit ce qui est attendu.

Outils fournis : petit_jeu(pensionnes=tableau, parametres={"age_retraite": 60}) fabrique un jeu de données ;
lancer_sur(jeu, "RET-12") exécute votre contrôle dessus ; lancer_sur(jeu, "RET-12", age_min=62) change un paramètre.
"""
import pandas as pd


def pensions(*lignes) -> pd.DataFrame:
    """FOURNI. pensions(("P1", "Droit propre", "1960-03-15", "2020-03-14"), ...) : identifiant, type, naissance, liquidation."""
    t = pd.DataFrame(lignes, columns=["id_pensionne", "type_pension", "date_naissance", "date_liquidation"])
    return t.assign(date_naissance=pd.to_datetime(t.date_naissance), date_liquidation=pd.to_datetime(t.date_liquidation))


# Écrivez vos tests ci-dessous : une fonction par cas, dont le nom commence par « test_ » et dit ce qui est vérifié.
# Exemple de forme (à remplacer par vos propres cas) :
#
# def test_une_pension_liquidee_un_an_trop_tot_est_signalee(petit_jeu, lancer_sur):
#     jeu = petit_jeu(pensionnes=pensions(("P1", "Droit propre", "1960-03-15", "2019-03-15")), parametres={"age_retraite": 60})   # Arrange
#     resultat = lancer_sur(jeu, "RET-12")                                                                                        # Act
#     assert resultat.anomalies.id_pensionne.tolist() == ["P1"], "59 ans à la liquidation : la pension doit être signalée"       # Assert
