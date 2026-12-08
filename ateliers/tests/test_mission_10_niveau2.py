"""Mission 10, niveau 2 : seuil d'accord préalable, importance des variables, fiabilité du score."""
import numpy as np
import pandas as pd
import pytest

from vigie.mes_modeles import score


def test_trou_8_marge_sous_seuil():
    d = pd.DataFrame({"montant_engage_dh": [4950.0, 3000.0, 5200.0, 4001.0, 5000.0]})
    assert score.marge_sous_seuil(d, seuil=5000, bande=1000).tolist() == [50.0, 1000.0, 1000.0, 999.0, 1000.0]


def test_trou_9_importance_par_permutation(reference):
    r = reference("mission_10", index_col="id_dossier", parse_dates=["date_soins"])
    appris, valide = r[r.jeu == "entrainement"], r[r.jeu == "validation"]
    colonnes = ["montant_engage_dh", "jour_semaine", "actes_adherent_30j", "meme_couple_90j", "anciennete_prestataire_j"]
    m = score.modele(0).fit(appris[colonnes], appris.irregulier)
    imp = score.importance(m, valide[colonnes], valide.irregulier, repetitions=3)
    assert set(imp.index) == set(colonnes) and imp.is_monotonic_decreasing
    assert imp.index[0] in ("actes_adherent_30j", "meme_couple_90j") and imp["jour_semaine"] < imp.iloc[0] / 5


def test_trou_10_fiabilite():
    rng = np.random.default_rng(0)
    scores = pd.Series(rng.random(5000))
    y = pd.Series((rng.random(5000) < scores).astype(int))                 # un score parfaitement calibré, par construction
    t = score.fiabilite(scores, y, nb_tranches=10)
    assert list(t.columns) == ["score_moyen", "taux_observe", "nb_dossiers"] and len(t) == 10 and t.nb_dossiers.sum() == 5000
    assert (t.score_moyen - t.taux_observe).abs().max() < 0.08 and t.score_moyen.is_monotonic_increasing
