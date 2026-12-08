"""Mission 5 — RET-11 : pension liquidée plus d'un an après la demande."""
import pytest


def test_sept_pensions(lancer):
    assert lancer("RET-11").nb == 7


def test_le_seuil_est_un_parametre(lancer):
    assert lancer("RET-11", delai_max_j=180).nb > 7


def test_enjeu_en_dh(lancer):
    assert lancer("RET-11").enjeu_dh == pytest.approx(540_229, rel=0.02)
