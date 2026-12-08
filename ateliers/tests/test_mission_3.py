"""Mission 3 — RET-10 : chute de la masse salariale déclarée d'un exercice à l'autre."""


def test_quatre_employeurs(lancer):
    assert sorted(lancer("RET-10").anomalies.id_employeur) == ["EMP0247", "EMP0368", "EMP0512", "EMP0542"]


def test_le_seuil_est_un_parametre(lancer):
    assert lancer("RET-10", baisse_max_pct=34.0).nb == 1


def test_le_premier_exercice_n_est_jamais_en_anomalie(lancer, jeu):
    premier = jeu["declarations_employeurs"].exercice.min()
    assert premier not in set(lancer("RET-10", baisse_max_pct=0.0).anomalies.exercice)
