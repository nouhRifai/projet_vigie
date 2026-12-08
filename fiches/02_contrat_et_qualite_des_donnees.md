# Fiche 02 — Contrat et qualité des données

**En une phrase.** Avant de chercher des anomalies de gestion, on vérifie que le fichier lui-même tient ses promesses ;
sinon on contrôle des erreurs de saisie.

## Principe
Un **contrat de données** écrit ce que chaque table doit respecter : une clé unique et jamais vide, des colonnes
obligatoires, des dates lisibles, des montants non négatifs. `jeu.verifier_contrat()` renvoie les écarts.
Quatre questions systématiques : **complétude** (des vides ?), **unicité** (des doublons de clé ?), **cohérence**
(une date de fin avant une date de début ?), **vraisemblance** (un montant mille fois trop grand ?).

## Deux réflexes pandas
- `merge(..., validate="many_to_one")` : si la clé de droite a des doublons, la jointure s'arrête au lieu de multiplier les lignes en silence.
- `pd.to_datetime(..., errors="coerce")` puis compter les vides : une date illisible devient visible.

## Limites
Un contrat respecté ne prouve pas que les données sont vraies, seulement qu'elles sont bien formées. Et une anomalie de
source se **signale** et se trace ; on ne la corrige pas dans son coin.

## Dans le projet
`vigie/noyau/donnees.py`, `vigie/domaines/prevoyance/contrat.py`, commande `python -m vigie verifier prevoyance`.
Le domaine assurance contient volontairement un écart : `python -m vigie verifier assurance`.

## Pour aller plus loin
Documentation pandas, « Merge, join, concatenate » (paramètre `validate`) ; Wes McKinney, *Python for Data Analysis*,
3e éd., chap. 7 et 8 (édition en accès libre sur wesmckinney.com/book). Outils dédiés : Pointblank, pandera.
