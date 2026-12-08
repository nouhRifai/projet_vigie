"""Ligne de commande :  python -m vigie <commande>

    lister                          les contrôles disponibles
    verifier prevoyance             le contrat de données est-il respecté ?
    lancer prevoyance               lance la campagne et écrit le classeur dans resultats/
    decrire <fichier.csv>           description neutre d'un fichier, à coller dans une demande à un assistant IA
    score                           entraîne, évalue et applique le score de risque
    classer --moteur simule         classe les réclamations en texte libre (simule | appris | api)
    tester-llm                      vérifie l'adresse, la clé et le nom du modèle de langage
    collecter <adresse>             télécharge une publication publique et en extrait les tables
    app                             ouvre le tableau de bord
"""
from __future__ import annotations

import argparse
import json
import logging
import subprocess
import sys
from pathlib import Path

import pandas as pd

from vigie import JeuDeDonnees, Moteur, controles
from vigie.domaines import DOMAINES

RACINE = Path(__file__).resolve().parents[1]


def charger_jeu(domaine: str, dossier: str | None = None) -> JeuDeDonnees:
    d = DOMAINES[domaine]
    return JeuDeDonnees.charger(dossier or RACINE / "donnees" / d.dossier, d.contrat)


def lire_parametres(chemin: str | None) -> dict:
    f = Path(chemin) if chemin else RACINE / "config" / "parametres.json"
    if not f.exists():
        return {}
    return {k: v for k, v in json.loads(f.read_text(encoding="utf-8")).items() if not k.startswith("_")}


def cmd_lister(a):
    for c in controles(a.domaine):
        print(f"{c.code:8} {c.gravite.libelle:11} {c.domaine:24} {c.nom}")


def cmd_verifier(a):
    ecarts = charger_jeu(a.domaine, a.donnees).verifier_contrat()
    print("Contrat respecté." if ecarts.empty else ecarts.to_string(index=False))
    return 0 if ecarts.empty else 1


def cmd_lancer(a):
    jeu = charger_jeu(a.domaine, a.donnees)
    campagne = Moteur(jeu).lancer(domaine=a.domaine, codes=a.codes, parametres=lire_parametres(a.parametres))
    s = campagne.synthese()
    print(s[["code", "controle", "gravite", "statut", "nb_anomalies", "enjeu_dh"]].to_string(index=False))
    ecrits = campagne.exporter(a.sortie)
    print(f"\nClasseur : {ecrits['classeur']}\nManifeste : {ecrits['manifeste']}")
    return 1 if (s.statut == "Erreur").any() else 0


def cmd_decrire(a):
    from vigie.noyau.confidentialite import SchemaAnonyme
    df = pd.read_csv(a.fichier)
    for c in df.columns:                                   # les dates écrites AAAA-MM-JJ sont reconnues comme des dates
        if pd.api.types.is_string_dtype(df[c]) and df[c].astype(str).str.fullmatch(r"\d{4}-\d{2}-\d{2}").mean() > 0.9:
            df[c] = pd.to_datetime(df[c], errors="coerce")
    print(SchemaAnonyme.depuis(df, a.alias).description())


def cmd_score(a):
    from vigie.modeles.score_risque import ScoreRisque, etiquettes_audits, separer_dans_le_temps
    jeu = charger_jeu("prevoyance", a.donnees)
    dossiers, etiquettes = jeu["dossiers_maladie"], etiquettes_audits(jeu)
    connus, y_avant, y_apres = separer_dans_le_temps(dossiers, etiquettes, a.coupure)
    score = ScoreRisque().entrainer(connus, y_avant)
    evaluation = score.evaluer(dossiers, y_apres)
    for k, v in evaluation.items():
        print(f"{k:22} {v:.3f}" if isinstance(v, float) else f"{k:22} {v}")
    sortie = Path(a.sortie)
    sortie.mkdir(parents=True, exist_ok=True)
    score.prioriser(dossiers, a.top, deja_audites=jeu["audits_dossiers"].id_dossier).to_csv(sortie / "priorisation_dossiers.csv", index=False)
    (sortie / "fiche_modele.json").write_text(json.dumps(score.fiche_modele(evaluation), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nÉcrit : {sortie / 'priorisation_dossiers.csv'} et {sortie / 'fiche_modele.json'}")


def cmd_classer(a):
    from vigie.modeles import client_llm as llm
    rec = pd.read_csv(RACINE / "donnees" / "reclamations_texte.csv")
    apprentissage, test = rec.iloc[:600], rec.iloc[600:].head(a.n)
    if a.moteur == "simule":
        classifieur = llm.ClassifieurMotsCles()
    elif a.moteur == "appris":
        classifieur = llm.ClassifieurAppris().entrainer(apprentissage.texte, apprentissage.categorie)
    else:
        classifieur = llm.ClassifieurLLM(llm.ClientLLM(llm.ConfigLLM.depuis_environnement(), cache=RACINE / "resultats" / "cache_llm"))
    predit = classifieur.classer(test.texte, donnees_fictives=True)        # ces réclamations sont fictives
    ev = llm.evaluer_classement(test.categorie, predit.categorie)
    print(f"Moteur : {a.moteur} — {len(test)} réclamations — exactitude {ev['exactitude']:.1%} — non classées {ev['part_non_classee']:.1%}")
    print(pd.Series(ev["rappel_par_categorie"], name="rappel").to_string())


def cmd_tester_llm(a):
    from vigie.modeles import client_llm as llm
    config = llm.ConfigLLM.depuis_environnement()
    client = llm.ClientLLM(config)
    print(f"Adresse : {config.url}\nModèles servis : {client.modeles()}\nModèle demandé : {config.modele}")
    print("Réponse :", client.completer("Réponds en un mot.", "Quelle est la capitale du Maroc ?", max_jetons=20).strip())


def cmd_collecter(a):
    from vigie.collecte.publications import CollecteurPublications, extraire_tables, nettoyer_table
    pub = CollecteurPublications(RACINE / "donnees" / "publications").telecharger(a.adresse, a.editeur, a.titre)
    print(f"Collecté : {pub.chemin} ({pub.taille_octets:,} octets, sha256 {pub.sha256[:12]}…)")
    for i, t in enumerate(extraire_tables(pub.chemin), start=1):
        propre = nettoyer_table(t)
        print(f"\nTable {i} : {propre.shape[0]} lignes × {propre.shape[1]} colonnes\n{propre.head(5).to_string(index=False)}")


def cmd_app(a):
    return subprocess.call([sys.executable, "-m", "streamlit", "run", str(RACINE / "vigie" / "restitution" / "app.py")])


def main(argv=None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    p = argparse.ArgumentParser(prog="python -m vigie", description="Vigie — moteur de contrôle sur pièces (données fictives).")
    sp = p.add_subparsers(dest="commande", required=True)
    x = sp.add_parser("lister"); x.add_argument("--domaine"); x.set_defaults(f=cmd_lister)
    x = sp.add_parser("verifier"); x.add_argument("domaine", choices=DOMAINES); x.add_argument("--donnees"); x.set_defaults(f=cmd_verifier)
    x = sp.add_parser("lancer"); x.add_argument("domaine", choices=DOMAINES); x.add_argument("--donnees"); x.add_argument("--codes", nargs="+")
    x.add_argument("--parametres"); x.add_argument("--sortie", default=str(RACINE / "resultats")); x.set_defaults(f=cmd_lancer)
    x = sp.add_parser("decrire"); x.add_argument("fichier"); x.add_argument("--alias", default="table_a"); x.set_defaults(f=cmd_decrire)
    x = sp.add_parser("score"); x.add_argument("--donnees"); x.add_argument("--coupure", default="2025-07-01"); x.add_argument("--top", type=int, default=200)
    x.add_argument("--sortie", default=str(RACINE / "resultats")); x.set_defaults(f=cmd_score)
    x = sp.add_parser("classer"); x.add_argument("--moteur", choices=["simule", "appris", "api"], default="simule"); x.add_argument("--n", type=int, default=300); x.set_defaults(f=cmd_classer)
    x = sp.add_parser("tester-llm"); x.set_defaults(f=cmd_tester_llm)
    x = sp.add_parser("collecter"); x.add_argument("adresse"); x.add_argument("--editeur", default=""); x.add_argument("--titre", default=""); x.set_defaults(f=cmd_collecter)
    x = sp.add_parser("app"); x.set_defaults(f=cmd_app)
    a = p.parse_args(argv)
    try:
        return a.f(a) or 0
    except (FileNotFoundError, PermissionError, RuntimeError, OSError) as e:        # message lisible plutôt qu'une trace
        print(f"Erreur : {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
