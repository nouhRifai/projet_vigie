"""Mission 12, niveau 2 : où une approche échoue-t-elle ?"""
import pandas as pd

from vigie.mes_modeles import textes


def test_trou_7_exactitude_par_groupe():
    rec = pd.DataFrame({"categorie": ["A", "A", "B", "B", "B", "C"], "difficulte": ["simple", "negation", "simple", "negation", "negation", "simple"]},
                       index=list("uvwxyz"))
    predit = pd.Series(["A", "B", "B", "B", "A", "C"], index=list("uvwxyz"))
    r = textes.exactitude_par(rec, predit, "difficulte")
    # simple : 3 justes sur 3 ; negation : 1 juste sur 3 (seul « x » est bien classé)
    assert r.to_dict() == {"negation": 1 / 3, "simple": 1.0} and list(r.index) == ["negation", "simple"], "trié de la plus faible à la plus forte"
    melange = predit.sample(frac=1, random_state=0)
    assert textes.exactitude_par(rec, melange, "difficulte").equals(r), "les prédictions se rapprochent des réclamations par leur index, pas par leur position"
