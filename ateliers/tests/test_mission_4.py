"""Mission 4 — MUT-09 : réserves inférieures au niveau cible."""


def test_une_seule_mutuelle(lancer):
    assert lancer("MUT-09").anomalies.code_mutuelle.tolist() == ["M09"]


def test_le_seuil_est_un_parametre(lancer):
    assert sorted(lancer("MUT-09", mois_min=14.0).anomalies.code_mutuelle) == ["M04", "M06", "M09"]


def test_dernier_exercice_seulement(lancer, jeu):
    assert set(lancer("MUT-09", mois_min=100.0).anomalies.exercice) == {jeu["comptes_mutuelles"].exercice.max()}
