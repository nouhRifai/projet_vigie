"""Les modèles : score de risque, client de modèle de langage (contre un faux serveur local), références de comparaison."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pandas as pd
import pytest

from vigie.modeles import client_llm as llm
from vigie.modeles.score_risque import ScoreRisque, etiquettes_audits, separer_dans_le_temps

RACINE = Path(__file__).resolve().parents[1]


# ------------------------------------------------------------------ score de risque
@pytest.fixture(scope="module")
def score_et_donnees(jeu_ps):
    dossiers, y = jeu_ps["dossiers_maladie"], etiquettes_audits(jeu_ps)
    connus, y_avant, y_apres = separer_dans_le_temps(dossiers, y, "2025-07-01")
    return ScoreRisque().entrainer(connus, y_avant), dossiers, connus, y_avant, y_apres


def test_separation_dans_le_temps_sans_fuite(score_et_donnees):
    _, dossiers, connus, y_avant, y_apres = score_et_donnees
    soins = dossiers.set_index("id_dossier").date_soins
    assert connus.date_soins.max() < pd.Timestamp("2025-07-01")
    assert soins.loc[y_avant.index].max() < pd.Timestamp("2025-07-01") <= soins.loc[y_apres.index].min()
    assert not set(y_avant.index) & set(y_apres.index)


def test_le_score_fait_nettement_mieux_que_le_hasard(score_et_donnees):
    score, dossiers, _, _, y_apres = score_et_donnees
    e = score.evaluer(dossiers, y_apres)
    assert e["auc_roc"] > 0.70 and e["precision_moyenne"] > 3 * e["taux_de_base"]
    assert e["gain_top_100"] > 3                       # 3 fois plus d'irréguliers dans les 100 premiers qu'au hasard
    assert 0 <= e["rappel_top_300"] <= 1


def test_les_variables_ne_contiennent_pas_la_reponse(score_et_donnees):
    score, *_ = score_et_donnees
    assert not {"irregulier", "motif", "mode_selection", "date_audit"} & set(score.variables_noms())


def test_priorisation_exclut_les_dossiers_deja_audites(score_et_donnees, jeu_ps):
    score, dossiers, *_ = score_et_donnees
    audites = set(jeu_ps["audits_dossiers"].id_dossier)
    haut = score.prioriser(dossiers, 50, deja_audites=audites)
    assert len(haut) == 50 and not set(haut.id_dossier) & audites and haut.score.is_monotonic_decreasing


def test_modele_non_entraine_et_etiquettes_d_une_seule_classe(jeu_ps):
    dossiers = jeu_ps["dossiers_maladie"]
    with pytest.raises(RuntimeError, match="entraîné"):
        ScoreRisque().scorer(dossiers)
    with pytest.raises(ValueError, match="réguliers ET irréguliers"):
        ScoreRisque().entrainer(dossiers, pd.Series(0, index=dossiers.id_dossier.head(50)))


def test_fiche_modele(score_et_donnees):
    fiche = score_et_donnees[0].fiche_modele({"auc_roc": 0.77})
    assert fiche["entrainement"]["nb_dossiers"] > 5000 and len(fiche["limites"]) == 3
    json.dumps(fiche)                                  # la fiche doit pouvoir s'écrire dans un fichier


def test_les_audits_cibles_gonflent_le_taux_de_base(jeu_ps):
    assert etiquettes_audits(jeu_ps, mode=None).mean() > etiquettes_audits(jeu_ps).mean()


# ------------------------------------------------------------------ modèle de langage
class _FauxServeur(BaseHTTPRequestHandler):
    reponses, recus = [], []

    def do_POST(self):
        corps = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        type(self).recus.append((self.path, self.headers.get("Authorization"), corps))
        statut, contenu = type(self).reponses.pop(0) if type(self).reponses else (200, '{"categorie": "Pension suspendue", "urgence": "Haute", "resume": "ok"}')
        self.send_response(statut)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"choices": [{"message": {"content": contenu}}]}).encode())

    def log_message(self, *a):
        pass


@pytest.fixture()
def serveur():
    _FauxServeur.reponses, _FauxServeur.recus = [], []
    s = HTTPServer(("127.0.0.1", 0), _FauxServeur)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_port}/v1"
    s.shutdown()


def test_client_envoie_le_bon_format_et_la_cle(serveur):
    client = llm.ClientLLM(llm.ConfigLLM(url=serveur, modele="modele-test", cle="secret"))
    assert "Pension suspendue" in client.completer("système", "question")
    chemin, autorisation, corps = _FauxServeur.recus[0]
    assert chemin == "/v1/chat/completions" and autorisation == "Bearer secret"
    assert corps["model"] == "modele-test" and corps["temperature"] == 0 and [m["role"] for m in corps["messages"]] == ["system", "user"]


def test_client_reessaie_sur_erreur_serveur_puis_abandonne_sur_erreur_de_requete(serveur, monkeypatch):
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    client = llm.ClientLLM(llm.ConfigLLM(url=serveur, modele="m"))
    _FauxServeur.reponses = [(503, ""), (200, "bonjour")]
    assert client.completer("s", "u") == "bonjour" and len(_FauxServeur.recus) == 2
    _FauxServeur.reponses = [(401, ""), (200, "jamais lu")]
    with pytest.raises(llm.ErreurLLM):
        client.completer("s", "autre question")
    assert len(_FauxServeur.recus) == 3                 # un seul appel pour l'erreur 401


def test_cache_evite_un_second_appel(serveur, tmp_path):
    client = llm.ClientLLM(llm.ConfigLLM(url=serveur, modele="m"), cache=tmp_path)
    assert client.completer("s", "u") == client.completer("s", "u")
    assert len(_FauxServeur.recus) == 1 and client.nb_appels == 1


def test_serveur_injoignable(monkeypatch):
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    client = llm.ClientLLM(llm.ConfigLLM(url="http://127.0.0.1:9/v1", modele="m", delai_s=0.5, essais=2))
    with pytest.raises(llm.ErreurLLM, match="échec après 2"):
        client.completer("s", "u")


@pytest.mark.parametrize("brut,attendu", [
    ('{"categorie": "Refus de prise en charge", "urgence": "Normale", "resume": "x"}', "Refus de prise en charge"),
    ('<think>hésitation {pas du json}</think>\n```json\n{"categorie": "Pension suspendue", "urgence": "Haute"}\n```', "Pension suspendue"),
    ('Voici ma réponse : {"categorie": "Catégorie inventée", "urgence": "Haute"}', llm.NON_CLASSE),
    ("Je ne sais pas.", llm.NON_CLASSE), ('{"categorie": ', llm.NON_CLASSE), ("[1, 2]", llm.NON_CLASSE)])
def test_reponses_du_modele_bien_et_mal_formees(serveur, brut, attendu):
    _FauxServeur.reponses = [(200, brut)]
    r = llm.ClassifieurLLM(llm.ClientLLM(llm.ConfigLLM(url=serveur, modele="m"))).classer_un("texte")
    assert r["categorie"] == attendu and r["urgence"] in llm.URGENCES


def test_envoi_refuse_sans_confirmation_de_donnees_fictives(serveur):
    c = llm.ClassifieurLLM(llm.ClientLLM(llm.ConfigLLM(url=serveur, modele="m")))
    with pytest.raises(PermissionError, match="fictifs"):
        c.classer(pd.Series(["une réclamation"]))
    assert _FauxServeur.recus == []
    assert len(c.classer(pd.Series(["a", "b"]), donnees_fictives=True)) == 2


def test_configuration_absente(monkeypatch):
    monkeypatch.delenv("VIGIE_LLM_URL", raising=False)
    with pytest.raises(llm.ErreurLLM, match="VIGIE_LLM_URL"):
        llm.ConfigLLM.depuis_environnement()


def test_references_de_comparaison():
    rec = pd.read_csv(RACINE / "donnees" / "reclamations_texte.csv")
    assert set(rec.categorie) == set(llm.CATEGORIES)
    appr, test = rec.iloc[:600], rec.iloc[600:]
    simule = llm.evaluer_classement(test.categorie, llm.ClassifieurMotsCles().classer(test.texte).categorie)
    appris = llm.evaluer_classement(test.categorie, llm.ClassifieurAppris().entrainer(appr.texte, appr.categorie).classer(test.texte).categorie)
    peu = llm.evaluer_classement(test.categorie, llm.ClassifieurAppris().entrainer(appr.texte[:30], appr.categorie[:30]).classer(test.texte).categorie)
    assert appris["exactitude"] > 0.90 > 0.80 > peu["exactitude"] and simule["exactitude"] > 0.85
    assert appris["matrice"].to_numpy().sum() == len(test)


# ------------------------------------------------------------------ relais d'API de la formation
def test_relais_verifie_le_jeton_plafonne_et_ne_divulgue_pas_la_cle(serveur, monkeypatch):
    import importlib.util
    spec = importlib.util.spec_from_file_location("relais_api", RACINE / "gpu" / "relais_api.py")
    relais = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(relais)
    monkeypatch.setattr(relais, "MAX_APPELS_PAR_JETON", 2)
    monkeypatch.setattr(relais.Relais, "log_message", lambda *a: None)
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    s = relais.demarrer(0, serveur, "cle-secrete-du-formateur", {"jeton-groupe-a"})
    s.server_address = ("127.0.0.1", s.server_port)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    adresse = f"http://127.0.0.1:{s.server_port}/v1"
    try:
        with pytest.raises(llm.ErreurLLM):
            llm.ClientLLM(llm.ConfigLLM(url=adresse, modele="m", cle="mauvais-jeton", essais=1)).completer("s", "u")
        assert _FauxServeur.recus == []                                   # rien n'est transmis sans jeton valide
        client = llm.ClientLLM(llm.ConfigLLM(url=adresse, modele="m", cle="jeton-groupe-a", essais=1))
        assert "Pension suspendue" in client.completer("s", "u", max_jetons=5000)
        _, autorisation, corps = _FauxServeur.recus[0]
        assert autorisation == "Bearer cle-secrete-du-formateur" and corps["max_tokens"] == 400
        client.completer("s", "u2")
        with pytest.raises(llm.ErreurLLM):                                # troisième appel : quota atteint
            client.completer("s", "u3")
        assert len(_FauxServeur.recus) == 2
    finally:
        s.shutdown()


def test_liste_des_modeles(serveur):
    class _AvecModeles(_FauxServeur):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"data": [{"id": "modele-a"}]}')
    s = HTTPServer(("127.0.0.1", 0), _AvecModeles)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        assert llm.ClientLLM(llm.ConfigLLM(url=f"http://127.0.0.1:{s.server_port}/v1", modele="m")).modeles() == ["modele-a"]
    finally:
        s.shutdown()
