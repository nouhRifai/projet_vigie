"""Mission 2 — RET-09 : compte bancaire commun à plusieurs pensionnés."""


def test_quinze_pensions_sur_cinq_comptes(lancer):
    anomalies = lancer("RET-09").anomalies
    assert len(anomalies) == 15 and anomalies.rib_masque.nunique() == 5


def test_le_seuil_est_un_parametre(lancer):
    assert lancer("RET-09", nb_min=2).nb > 15 and lancer("RET-09", nb_min=4).nb == 0


def test_seules_les_pensions_en_paiement_comptent(lancer, jeu):
    statuts = jeu["pensionnes"].set_index("id_pensionne").statut_paiement
    assert set(statuts.loc[lancer("RET-09").anomalies.id_pensionne]) == {"En paiement"}
