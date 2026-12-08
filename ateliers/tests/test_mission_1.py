"""Mission 1 — MUT-08 : dossier déposé trop longtemps après les soins."""


def test_nombre_de_dossiers(lancer):
    assert lancer("MUT-08").nb == 192


def test_le_seuil_est_un_parametre(lancer):
    assert lancer("MUT-08", delai_max_j=60).nb == 1165


def test_seuls_les_dossiers_rembourses_sont_concernes(lancer, jeu):
    statuts = jeu["dossiers_maladie"].set_index("id_dossier").statut
    assert set(statuts.loc[lancer("MUT-08").anomalies.id_dossier]) == {"Remboursé"}


def test_chaque_anomalie_est_expliquee(lancer):
    assert lancer("MUT-08").anomalies.detail.str.len().min() > 0
