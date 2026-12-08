"""Collecte (contre un serveur local), extraction de tables, ligne de commande, tableau de bord."""
import threading
from functools import partial
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

import pandas as pd
import pytest

from vigie.__main__ import main
from vigie.collecte.publications import CollecteRefusee, CollecteurPublications, extraire_tables, nettoyer_table, vers_nombre

RACINE = Path(__file__).resolve().parents[1]
PUBLICATIONS = RACINE / "donnees" / "publications"


class _Silencieux(SimpleHTTPRequestHandler):
    appels = []

    def do_GET(self):
        type(self).appels.append(self.path)
        super().do_GET()

    def log_message(self, *a):
        pass


@pytest.fixture()
def site(tmp_path):
    racine = tmp_path / "site"
    (racine / "prive").mkdir(parents=True)
    (racine / "robots.txt").write_text("User-agent: *\nDisallow: /prive/\n")
    for dossier in (racine, racine / "prive"):
        (dossier / "bulletin.pdf").write_bytes((PUBLICATIONS / "bulletin_statistique_fictif.pdf").read_bytes())
    _Silencieux.appels = []
    s = HTTPServer(("127.0.0.1", 0), partial(_Silencieux, directory=str(racine)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_port}"
    s.shutdown()


def test_telechargement_provenance_et_cache(site, tmp_path):
    c = CollecteurPublications(tmp_path / "pub", pause_s=0)
    pub = c.telecharger(f"{site}/bulletin.pdf", editeur="Éditeur fictif", titre="Bulletin")
    assert Path(pub.chemin).exists() and len(pub.sha256) == 64 and pub.taille_octets > 1000
    assert [p.url for p in c.registre()] == [pub.url]
    c.telecharger(f"{site}/bulletin.pdf")
    assert _Silencieux.appels.count("/bulletin.pdf") == 1          # la seconde demande est servie par le cache


def test_robots_txt_respecte(site, tmp_path):
    c = CollecteurPublications(tmp_path / "pub", pause_s=0)
    with pytest.raises(CollecteRefusee):
        c.telecharger(f"{site}/prive/bulletin.pdf")
    assert "/prive/bulletin.pdf" not in _Silencieux.appels
    with pytest.raises(ValueError):
        c.telecharger("ftp://exemple.test/fichier.pdf")


@pytest.mark.parametrize("fichier", ["bulletin_statistique_fictif.pdf", "bulletin_statistique_fictif.xlsx"])
def test_extraction_et_nettoyage(fichier):
    tables = extraire_tables(PUBLICATIONS / fichier)
    assert len(tables) == 2
    regimes, mutuelles = nettoyer_table(tables[0]), nettoyer_table(tables[1])
    assert regimes.shape == (5, 6) and regimes["Cotisants (milliers)"].iloc[-1] == 5734.4
    assert regimes["Cotisants (milliers)"].iloc[:-1].sum() == pytest.approx(5734.4)          # le total du tableau se recoupe
    assert mutuelles["Prestations / cotisations"].tolist() == [85.0, 87.0, 90.0, 93.0, 95.0]


@pytest.mark.parametrize("texte,nombre", [("1 234,5", 1234.5), ("12,3 %", 12.3), ("(45)", -45.0), ("1.234,5", 1234.5), ("-", None),
                                          ("n.d.", None), ("Régime A", None), (None, None), ("3 880,1", 3880.1)])
def test_vers_nombre(texte, nombre):
    assert vers_nombre(texte) == nombre


def test_format_inconnu():
    with pytest.raises(ValueError):
        extraire_tables("rapport.docx")


# ------------------------------------------------------------------ ligne de commande
def test_cli_lister_verifier_lancer(capsys, tmp_path):
    assert main(["lister", "--domaine", "prevoyance.retraite"]) == 0
    assert capsys.readouterr().out.count("RET-") >= 8
    assert main(["verifier", "prevoyance"]) == 0 and main(["verifier", "assurance"]) == 1
    assert main(["lancer", "prevoyance", "--sortie", str(tmp_path)]) == 0
    assert len(list(tmp_path.glob("campagne_prevoyance_*.xlsx"))) == 1 and len(list(tmp_path.glob("manifeste_*.json"))) == 1


def test_cli_decrire_ne_montre_aucun_vrai_nom(capsys):
    main(["decrire", str(RACINE / "donnees" / "prevoyance_sociale" / "pensionnes.csv")])
    sortie = capsys.readouterr().out
    assert "col_1" in sortie and "date" in sortie and "pension_mensuelle" not in sortie and "rib" not in sortie


def test_cli_score_et_classement(capsys, tmp_path):
    assert main(["score", "--sortie", str(tmp_path), "--top", "20"]) == 0
    assert len(pd.read_csv(tmp_path / "priorisation_dossiers.csv")) == 20 and (tmp_path / "fiche_modele.json").exists()
    assert main(["classer", "--moteur", "simule", "--n", "50"]) == 0
    assert "exactitude" in capsys.readouterr().out


def test_tableau_de_bord_s_affiche_pour_chaque_domaine():
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(str(RACINE / "vigie" / "restitution" / "app.py"), default_timeout=120).run()
    assert not app.exception and len(app.tabs) == 5 and int(app.metric[0].value) >= 15
    app.sidebar.selectbox[0].select("assurance").run()
    assert not app.exception and len(app.tabs) == 2 and app.metric[0].value == "2"


def test_cli_erreurs_lisibles(capsys, monkeypatch):
    monkeypatch.delenv("VIGIE_LLM_URL", raising=False)
    assert main(["tester-llm"]) == 2 and "VIGIE_LLM_URL" in capsys.readouterr().err
    assert main(["collecter", "http://127.0.0.1:9/absent.pdf"]) == 2 and "Erreur" in capsys.readouterr().err
    assert main(["lancer", "prevoyance", "--donnees", "dossier/qui/n/existe/pas"]) == 2
