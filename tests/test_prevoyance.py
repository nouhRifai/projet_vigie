"""Chaque contrôle doit retrouver les anomalies plantées dans les données fictives (voir README, « Ce qui est caché »)."""
import numpy as np
import pandas as pd
import pytest

from vigie import Moteur
from vigie.domaines.prevoyance import actuariat
from vigie.domaines.prevoyance.retraite import delais_de_liquidation, normaliser_nom, pension_theorique, similarite
from vigie.domaines.prevoyance.statistiques import ChainLadder, KaplanMeier, triangle_liquidation

ATTENDU = {"RET-01": 34, "RET-02": 25, "RET-03": 45, "RET-04": 60, "RET-05": 211, "RET-06": 50, "RET-07": 12, "RET-08": 154,
           "MUT-01": 1, "MUT-02": 1, "MUT-03": 1, "MUT-04": 184, "MUT-05": 226, "MUT-06": 1, "MUT-07": 1}


def test_contrat_de_donnees_respecte(jeu_ps):
    assert jeu_ps.verifier_contrat().empty


@pytest.mark.parametrize("code,nb", ATTENDU.items())
def test_chaque_controle_retrouve_ses_anomalies(campagne_ps, code, nb):
    r = campagne_ps[code]
    assert r.erreur is None and r.nb == nb


def test_qui_est_en_anomalie(campagne_ps):
    assert campagne_ps["MUT-01"].anomalies.code_mutuelle.tolist() == ["M04"]
    assert campagne_ps["MUT-02"].anomalies.code_mutuelle.tolist() == ["M09"]
    assert campagne_ps["MUT-03"].anomalies.code_mutuelle.tolist() == ["M07"]
    assert campagne_ps["MUT-06"].anomalies.id_prestataire.tolist() == ["PR0183"]
    assert campagne_ps["MUT-07"].anomalies.code_mutuelle.tolist() == ["M04"]


def test_enjeux(campagne_ps):
    assert campagne_ps["RET-01"].enjeu_dh == pytest.approx(950_351, abs=1)
    assert campagne_ps["RET-06"].enjeu_dh == pytest.approx(22.3e6, rel=0.01)
    assert campagne_ps["RET-07"].enjeu_dh == pytest.approx(5.9e6, rel=0.01)
    assert campagne_ps["MUT-01"].enjeu_dh is None


def test_recalcul_de_pension_sur_des_cas_connus():
    params = {"annees_max": 35, "taux_annuite": 0.02, "plafond_salaire_dh": 240_000, "pension_minimale_mensuelle_dh": 1000, "taux_reversion": 0.5}
    p = pd.DataFrame({"annees_validees": [30, 40, 5, 30], "salaire_reference_dh": [120_000, 300_000, 24_000, 120_000],
                      "type_pension": ["Droit propre", "Droit propre", "Droit propre", "Réversion"]})
    assert pension_theorique(p, params).tolist() == [6000.0, 14000.0, 1000.0, 3000.0]      # plafonds, minimum, réversion


def test_rapprochement_de_noms():
    assert normaliser_nom("  El-Fassi,  Zïneb ") == "EL FASSI ZINEB"
    assert similarite("BENJELLOUN IMANE", "BENJELOUN IMANE") > 0.9 > 0.6 > similarite("BENJELLOUN IMANE", "TAZI OMAR")


def test_seuil_de_similarite_plus_strict_trouve_moins(jeu_ps):
    strict = Moteur(jeu_ps).lancer(codes=["RET-02"], parametres={"RET-02": {"seuil_similarite": 0.99}})["RET-02"].nb
    assert strict < 25


def test_kaplan_meier_sans_censure_egale_la_mediane_classique():
    durees = [10, 20, 30, 40, 50]
    assert KaplanMeier().ajuster(durees, [1] * 5).mediane() == 30


def test_kaplan_meier_avec_censure_allonge_le_delai():
    # exemple vérifiable à la main : 3 dossiers clos à 10, 20, 30 jours ; 2 encore ouverts à 25 et 40 jours
    km = KaplanMeier().ajuster([10, 20, 30, 25, 40], [1, 1, 1, 0, 0])
    assert km.courbe.encore_en_attente.round(3).tolist() == [0.8, 0.6, 0.6, 0.3, 0.3]
    assert km.mediane() == 30 and km.part_au_dela(20) == pytest.approx(0.6) and km.part_au_dela(5) == 1.0


def test_kaplan_meier_entrees_invalides():
    with pytest.raises(ValueError):
        KaplanMeier().ajuster([], [])
    with pytest.raises(ValueError):
        KaplanMeier().ajuster([-1, 5], [1, 1])
    assert np.isnan(KaplanMeier().ajuster([5, 6, 7], [0, 0, 0]).mediane())          # rien n'est clos : médiane inconnue


def test_delais_de_liquidation(jeu_ps):
    d = delais_de_liquidation(jeu_ps)
    assert (d["mediane_dossiers_clos_j"], d["mediane_kaplan_meier_j"]) == (44.0, 55.0)
    assert d["part_plus_de_90j_kaplan_meier"] == pytest.approx(0.30, abs=0.01)


def test_chain_ladder_sur_un_triangle_calculable_a_la_main():
    t = pd.DataFrame({0: [100.0, 110.0, 120.0], 1: [150.0, 165.0, np.nan], 2: [165.0, np.nan, np.nan]}, index=["a", "b", "c"])
    cl = ChainLadder().ajuster(t)
    assert cl.facteurs.tolist() == [1.5, 1.1]
    assert cl.resultat.charge_ultime.tolist() == [165.0, 182.0, 198.0] and cl.provision_totale == 17 + 78
    with pytest.raises(ValueError):
        ChainLadder().ajuster(t.iloc[:1])


def test_chain_ladder_marche_proche_de_la_realite(jeu_ps):
    d = jeu_ps["dossiers_maladie"]
    d = d[d.statut == "Remboursé"]
    arrete = "2025-12-31"
    cl = ChainLadder().ajuster(triangle_liquidation(d, arrete))
    reel = d[(d.date_soins <= arrete) & (d.date_remboursement > arrete)].montant_rembourse_dh.sum()
    assert cl.provision_totale == pytest.approx(reel, rel=0.02)


def test_projection_actuarielle(jeu_ps):
    structure = actuariat.structure_par_age(jeu_ps["affilies"], jeu_ps["pensionnes"], jeu_ps.date_arrete)
    projection = actuariat.projeter(structure, jeu_ps["table_mortalite_fictive"], jeu_ps.parametres, horizon=40)
    assert actuariat.horizon_viabilite(projection) == 2049 and actuariat.premier_deficit(projection) == 2035


def test_exemple_assurance(jeu_assurance):
    c = Moteur(jeu_assurance).lancer(domaine="assurance")
    assert c["ASS-01"].nb == 3 and "EA05" in set(c["ASS-01"].anomalies.code_entreprise)
    assert c["ASS-02"].nb == 12
    assert jeu_assurance.verifier_contrat().regle.tolist() == ["valeur obligatoire manquante"]
