# Vigie — moteur de contrôle sur pièces en Python

Projet fil rouge de la formation « Python pour l'analyse de données de contrôle ». Vous repartez avec ce projet :
il tourne, il est testé, et il est fait pour être étendu, à la main ou avec un assistant IA.

> **Tout est fictif.** Régime de retraite, mutuelles, entreprises, personnes, montants : rien ne décrit une situation réelle.
> **Tous les seuils sont pédagogiques.** Ils se remplacent dans `config/parametres.json`.

## Démarrer en cinq minutes

```
python -m venv .venv
.venv\Scripts\activate            (Windows)        source .venv/bin/activate   (macOS, Linux)
pip install -r requirements.txt
python -m pytest -q               doit afficher « passed »
python -m vigie lancer prevoyance  lance les contrôles, écrit resultats/campagne_prevoyance_<date>.xlsx
python -m vigie app                ouvre le tableau de bord
```

Python 3.10 ou plus récent. Dans VS Code : ouvrir ce dossier, choisir l'interpréteur `.venv`, installer les extensions Python et Jupyter.

## Ce que fait le projet

| Commande | Résultat |
|---|---|
| `python -m vigie lister` | les contrôles disponibles |
| `python -m vigie verifier prevoyance` | le contrat de données est-il respecté ? |
| `python -m vigie lancer prevoyance` | campagne complète : synthèse, classeur Excel, manifeste d'audit |
| `python -m vigie decrire <fichier.csv>` | description neutre d'un fichier, à coller dans une demande à un assistant IA |
| `python -m vigie score` | score de risque : entraînement, évaluation, liste des dossiers à vérifier en premier |
| `python -m vigie classer --moteur simule` | classement de réclamations en texte libre (`simule`, `appris` ou `api`) |
| `python -m vigie collecter <adresse>` | collecte d'une publication publique, extraction de ses tables |
| `python -m vigie app` | tableau de bord |

## Comment le projet est rangé

```
vigie/
  noyau/            ce qui ne dépend d'aucun métier
    controle.py       la classe Controle et le registre           ← à lire en premier
    donnees.py        JeuDeDonnees et le contrat de données
    moteur.py         Moteur et Campagne (synthèse, manifeste)
    rapport.py        export Excel
    confidentialite.py  décrire des données à un assistant sans rien divulguer
  domaines/
    prevoyance/       retraite.py, mutuelles.py, statistiques.py, actuariat.py
      mes_controles.py  ← VOS contrôles
    assurance/        deux contrôles, comme exemple d'ajout d'un domaine
  modeles/          score_risque.py (données chiffrées), client_llm.py (texte)
  mes_modeles/      ← VOS modèles : rapprochement, score, réseau, textes (missions 9 à 12 et 14)
  collecte/         publications.py
  restitution/      app.py (Streamlit)
tests/              ce qui prouve que le projet fonctionne
ateliers/           vos missions, avec les tests qui disent quand c'est fini ; mes_tests/ pour vos propres tests
bac_a_sable/        cahiers Jupyter pour essayer une idée avant de l'écrire dans le projet
fiches/             une fiche par méthode : principe, hypothèses, limites, référence
prompts/            gabarits de demandes à un assistant IA
gpu/                cahiers Colab des missions 11 et 12 ; faire tourner un modèle de langage ouvert (RunPod, Colab, relais d'API)
config/             parametres.json : les seuils
donnees/            données fictives ; apprentissage/ contient les tables des missions 9 à 12 (la campagne ne les lit pas)
scripts/            scripts qui ont fabriqué les données fictives des ateliers
```

Une règle d'usage : **Jupyter pour chercher, le projet pour garder.** On essaie une idée dans `bac_a_sable/`,
et dès qu'elle est bonne on l'écrit comme une classe, avec son test.

## Écrire un contrôle

Un contrôle est une classe. Tout le reste (chronométrage, erreurs, synthèse, Excel, tableau de bord) est fourni.

```python
@enregistrer
class DepotTardif(Controle):
    code = "MUT-08"
    nom = "Dossier déposé trop longtemps après les soins"
    domaine = "prevoyance.mutuelles"
    gravite = Gravite.MOYENNE
    tables = ("dossiers_maladie",)
    parametres_defaut = {"delai_max_j": 90}

    def verifier(self, jeu):
        d = jeu["dossiers_maladie"]
        d["delai_depot_j"] = (d.date_depot - d.date_soins).dt.days
        return d[d.delai_depot_j > self.p.delai_max_j]
```

Écrivez-le dans `vigie/domaines/prevoyance/mes_controles.py`. Il apparaît aussitôt dans `lister`, dans la campagne,
dans le classeur et dans le tableau de bord.

## Écrire un modèle

Les missions 9 à 12 se font dans `vigie/mes_modeles/`, dans des fichiers « à trous » : la docstring de chaque fonction
dit ce qu'il faut écrire, les tests de la mission disent quand c'est juste. Voir `ateliers/LISEZMOI.md`.

```
python -m pytest ateliers/tests/test_mission_10.py     rouge au départ, vert à la fin
python -m vigie.mes_modeles.score                      enchaîne vos fonctions, écrit la file des dossiers à vérifier
```

Les missions 11 et 12 emploient PyTorch. Elles se font dans Colab (`gpu/LISEZMOI.md`) : rien à installer.
Pour les faire sur votre poste : `pip install -r requirements-dl.txt`.

## Travailler avec un assistant IA

Règle de la formation : **on ne transmet à un assistant externe ni données, ni noms de colonnes, ni noms de tables.**
On décrit le besoin, on comprend le code reçu, on le teste. La méthode complète est dans `fiches/09_assistant_ia_sans_divulguer.md`,
les gabarits dans `prompts/`, et `AGENTS.md` donne à un assistant les conventions du projet.

## Ce qui est caché dans les données

Pour vérifier un résultat. Les tests de `tests/test_prevoyance.py` contrôlent ces nombres.

| Code | Contrôle | Résultat attendu |
|---|---|---|
| RET-01 | Pension payée après le décès | 34 pensions, 950 351 DH d'indus |
| RET-02 | Décès probable sans identifiant | 25 rapprochements par nom |
| RET-03 | Très grand âge sans certificat de vie | 45 pensionnés |
| RET-04 | Deux pensions pour la même personne | 30 paires (60 lignes) |
| RET-05 | Pension différente de la pension recalculée | 211 pensions (151 trop versées, 60 moins versées) |
| RET-06 | Cotisations en retard ou partielles | 50 déclarations, 22,3 MDH d'impayés |
| RET-07 | Masse salariale sous-déclarée | 12 employeurs, 5,9 MDH de cotisations éludées |
| RET-08 | Demande en instance depuis plus de 90 jours | 154 demandes |
| MUT-01 | Prestations supérieures aux cotisations | M04 |
| MUT-02 | Frais de gestion élevés | M09 |
| MUT-03 | Délai médian de remboursement trop long | M07 |
| MUT-04 | Remboursement supérieur au barème | 184 dossiers |
| MUT-05 | Facture remboursée deux fois | 113 paires (226 lignes) |
| MUT-06 | Prestataire au profil atypique | PR0183 |
| MUT-07 | Provision inférieure aux paiements réels | M04 |

Délai de liquidation : médiane de 44 jours sur les seuls dossiers clos, 55 jours en comptant les demandes en instance.
Score de risque : voir `bac_a_sable/03_score_et_textes.ipynb`.
Les tables de `donnees/apprentissage/` cachent aussi des choses : c'est l'objet des missions 9 à 12.

## Passer à de vraies données

1. Créer un dossier de données **hors de ce projet**, sur un emplacement autorisé, avec un fichier CSV par table.
2. Adapter le contrat (`vigie/domaines/prevoyance/contrat.py`) aux tables réelles, puis `python -m vigie verifier prevoyance --donnees <dossier>`.
3. Remplacer les seuils pédagogiques dans `config/parametres.json` par les seuils applicables.
4. Relire chaque contrôle avec le métier : la règle programmée est-elle la règle réelle ?
5. Ne jamais envoyer de données réelles à un service externe (assistant IA, RunPod, Colab).
