"""Mission 11, niveau 2 : comparer le réseau à un gradient boosting, sur le même jeu de test. Ces tests n'ont pas besoin de PyTorch."""
import numpy as np
import pytest

from vigie.mes_modeles import reseau


def fenetres_fabriquees(nombre: int, graine: int) -> tuple[np.ndarray, np.ndarray]:
    """De fausses fenêtres (12 mois, 3 séries). La cible dépend des trois derniers mois de la première série, avec du bruit."""
    rng = np.random.default_rng(graine)
    X = rng.normal(size=(nombre, 12, 3)).astype("float32")
    y = (X[:, -3:, 0].mean(axis=1) + rng.normal(scale=0.5, size=nombre) > 0.8).astype(int)
    return X, y


def test_trou_6_deux_precisions_moyennes_sur_le_meme_test(monkeypatch):
    monkeypatch.setattr(reseau, "REGLAGES_DU_BOOSTING", {"max_iter": 30, "learning_rate": 0.1})      # moins d'arbres : le test va plus vite
    entrainement, (x_test, y_test) = fenetres_fabriquees(1500, graine=0), fenetres_fabriquees(600, graine=1)
    r = reseau.comparer_au_gradient_boosting(entrainement, (x_test, y_test), score_du_reseau=y_test.astype(float))
    assert set(r) == {"reseau", "gradient_boosting"}
    # le « score du réseau » donné ici est la réponse elle-même : sa précision moyenne vaut 1
    assert r["reseau"] == pytest.approx(1.0)
    # mesuré avec le corrigé : 0,49 pour le boosting sur ce test. Mesuré sur son propre entraînement, il afficherait 1,00.
    assert r["gradient_boosting"] < 0.8, \
        f"précision moyenne du boosting : {r['gradient_boosting']:.2f}. Trop beau : il est mesuré sur des fenêtres qu'il a vues à l'entraînement"
    assert r["gradient_boosting"] > 0.3, \
        f"précision moyenne du boosting : {r['gradient_boosting']:.2f}, attendu vers 0,49 (13 % de fenêtres positives : le hasard donnerait 0,13)"

    a_l_envers = reseau.comparer_au_gradient_boosting(entrainement, (x_test, y_test), score_du_reseau=1.0 - y_test)
    assert a_l_envers["reseau"] < 0.3, "un score qui classe les positives en dernier doit avoir une précision moyenne très basse (mesuré : 0,13)"
    assert a_l_envers["gradient_boosting"] == r["gradient_boosting"], "même graine, mêmes données : le boosting doit donner le même résultat"


def test_l_ensemble_le_boosting_sur_les_donnees():
    jeux = reseau.jeux_de_fenetres()
    x_test, _ = jeux["test"]
    # pour se passer de PyTorch, on donne ici la règle simple (dernier mois) à la place du score du réseau
    r = reseau.comparer_au_gradient_boosting(jeux["entrainement"], jeux["test"], reseau.score_de_la_regle_simple(x_test))
    # mesuré avec le corrigé : règle simple 0,278, gradient boosting 0,709. Avec un autre tirage des employeurs (10 graines) :
    # règle simple de 0,28 à 0,36, gradient boosting de 0,71 à 0,80
    assert 0.15 < r["reseau"] < 0.50, f"précision moyenne de la règle simple : {r['reseau']:.3f}, attendu vers 0,28"
    assert 0.55 < r["gradient_boosting"] < 0.90, f"précision moyenne du boosting sur le test : {r['gradient_boosting']:.3f}, attendu vers 0,71"
