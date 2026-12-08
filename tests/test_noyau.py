"""Le noyau : classe de base, registre, jeu de données, moteur, rapport, confidentialité."""
import json

import pandas as pd
import pytest

from vigie import Controle, Gravite, JeuDeDonnees, Moteur, Table, controles, enregistrer
from vigie.noyau.confidentialite import SchemaAnonyme
from vigie.noyau.controle import REGISTRE


def petit_jeu() -> JeuDeDonnees:
    t = pd.DataFrame({"id": ["A", "B", "C"], "montant": [10.0, -5.0, 300.0], "jour": pd.to_datetime(["2026-01-01"] * 3)})
    return JeuDeDonnees({"t": t}, {"date_arrete": "2026-09-30"}, {"t": Table(cle="id", positives=("montant",))})


class _Gros(Controle):
    code, nom, domaine, gravite = "TST-01", "Montant élevé", "test", Gravite.ELEVEE
    tables = ("t",)
    parametres_defaut = {"seuil": 100}

    def verifier(self, jeu):
        t = jeu["t"]
        return t[t.montant > self.p.seuil]

    def detail(self, ligne):
        return f"{ligne.montant:.0f} > {self.p.seuil}"

    def enjeu(self, anomalies):
        return anomalies.montant.sum()


def test_controle_renvoie_un_resultat_complet():
    r = _Gros().executer(petit_jeu())
    assert (r.nb, r.statut, r.enjeu_dh, r.erreur) == (1, "Anomalies", 300.0, None)
    assert r.anomalies.detail.iloc[0] == "300 > 100"
    assert r.parametres == {"seuil": 100}


def test_parametre_modifiable_et_parametre_inconnu_refuse():
    assert _Gros(seuil=5).executer(petit_jeu()).nb == 2
    with pytest.raises(TypeError, match="inconnu"):
        _Gros(seuille=5)


def test_conforme_donne_zero_anomalie_et_enjeu_nul():
    r = _Gros(seuil=10_000).executer(petit_jeu())
    assert (r.nb, r.statut, r.enjeu_dh) == (0, "Conforme", 0.0)


def test_une_erreur_dans_un_controle_n_arrete_pas_la_campagne():
    class Casse(_Gros):
        code = "TST-02"

        def verifier(self, jeu):
            return jeu["t"].colonne_qui_n_existe_pas

    r = Casse().executer(petit_jeu())
    assert r.statut == "Erreur" and "AttributeError" in r.erreur and r.nb == 0


def test_table_absente_signalee_proprement():
    r = _Gros().executer(JeuDeDonnees({}))
    assert r.statut == "Erreur" and "absente" in r.erreur


def test_verifier_doit_renvoyer_un_dataframe():
    class Faux(_Gros):
        def verifier(self, jeu):
            return 3

    assert "DataFrame" in Faux().executer(petit_jeu()).erreur


def test_un_controle_ne_peut_pas_abimer_les_donnees():
    jeu = petit_jeu()
    copie = jeu["t"]
    copie["montant"] = 0
    assert jeu["t"].montant.tolist() == [10.0, -5.0, 300.0]


def test_registre_refuse_un_controle_incomplet_ou_un_code_en_double():
    with pytest.raises(ValueError, match="obligatoire"):
        @enregistrer
        class SansCode(Controle):
            nom, domaine = "x", "test"

            def verifier(self, jeu):
                return pd.DataFrame()
    try:
        enregistrer(_Gros)
        with pytest.raises(ValueError, match="déjà utilisé"):
            @enregistrer
            class Autre(_Gros):
                pass
    finally:
        REGISTRE.pop("TST-01", None)


def test_registre_filtre_par_domaine():
    assert {c.domaine.split(".")[0] for c in controles("prevoyance")} == {"prevoyance"}
    assert len(controles("prevoyance.retraite")) >= 8 and len(controles("prevoyance.mutuelles")) >= 7      # vos contrôles s'ajoutent
    assert len(controles()) >= 17


def test_contrat_detecte_cle_en_double_valeur_negative_et_colonne_absente():
    t = pd.DataFrame({"id": ["A", "A", None], "montant": [1.0, -2.0, 3.0]})
    jeu = JeuDeDonnees({"t": t}, contrat={"t": Table(cle="id", obligatoires=("libelle",), positives=("montant",)), "u": Table()})
    regles = set(jeu.verifier_contrat().regle)
    assert regles == {"clé vide", "clé en double", "valeur négative", "colonne absente", "table absente"}


def test_table_inconnue_message_utile():
    with pytest.raises(KeyError, match="tables disponibles"):
        petit_jeu()["inconnue"]


def test_moteur_codes_inconnus_et_parametres(jeu_ps):
    with pytest.raises(KeyError):
        Moteur(jeu_ps).lancer(domaine="prevoyance", codes=["XXX-99"])
    c = Moteur(jeu_ps).lancer(domaine="prevoyance", codes=["RET-05"], parametres={"RET-05": {"tolerance_pct": 50.0}})
    assert c["RET-05"].nb < 211 and c["RET-05"].parametres == {"tolerance_pct": 50.0}
    c = Moteur(jeu_ps).lancer(domaine="prevoyance", codes=["RET-05"], parametres={"RET-05": {"faute_de_frappe": 1}})
    assert c["RET-05"].statut == "Erreur"


def test_export_excel_et_manifeste(campagne_ps, tmp_path):
    ecrits = campagne_ps.exporter(tmp_path)
    feuilles = pd.read_excel(ecrits["classeur"], sheet_name=None)
    assert {"Synthèse", "Manifeste", "RET-01", "MUT-04"} <= set(feuilles)
    assert len(feuilles["Synthèse"]) >= 15 and len(feuilles["RET-01"]) == 34
    manifeste = json.loads(ecrits["manifeste"].read_text(encoding="utf-8"))
    assert len(manifeste["empreintes_sha256"]["pensionnes.csv"]) == 64 and len(manifeste["controles"]) >= 15


def test_anomalies_au_format_long(campagne_ps):
    a = campagne_ps.anomalies()
    assert list(a.columns) == ["code", "controle", "gravite", "reference", "detail"]
    assert len(a) == campagne_ps.synthese().nb_anomalies.sum()


def test_schema_anonyme_ne_divulgue_rien_et_se_retraduit(jeu_ps):
    pens = jeu_ps["pensionnes"]
    s = SchemaAnonyme.depuis(pens, "table_a")
    description = s.description()
    assert s.fuite(description) == []                       # aucun vrai nom de colonne dans le texte à envoyer
    assert "KETTANI" not in description and "date" in description
    code = 'table_a[table_a["col_11"] > 5000].groupby("col_6").col_11.sum()'
    reel = s.traduire(code)
    assert "pension_mensuelle_dh" in reel and "type_pension" in reel and "col_" not in reel
    assert s.vers_alias(pens).columns[0] == "col_1"
    assert s.fuite("filtre sur pension_mensuelle_dh") == ["pension_mensuelle_dh"] and s.fuite("filtre sur col_11") == []
