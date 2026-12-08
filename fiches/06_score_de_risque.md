# Fiche 06 — Un score de risque pour prioriser les vérifications

**En une phrase.** À partir des dossiers déjà audités, un modèle apprend à quoi ressemblent les dossiers irréguliers et
range les autres du plus suspect au moins suspect ; il ordonne une file d'attente, il ne décide rien.

## Principe
- **Apprentissage supervisé** : des exemples avec leur réponse (audit : irrégulier ou non) et des **variables** qui les
  décrivent (montant par rapport à la médiane de l'acte, jour de la semaine, habitudes de l'adhérent, profil du prestataire…).
- **Gradient boosting** : des centaines de petits arbres de décision, chacun corrigeant les erreurs des précédents.
  Sur des données en tableau, c'est la famille de modèles la plus performante en pratique, et elle tourne sans GPU.

## Quatre précautions qui font la différence entre un modèle et une illusion
1. **Pas de fuite.** Aucune variable ne doit contenir la réponse (le motif de l'audit, sa date). Test : `test_les_variables_ne_contiennent_pas_la_reponse`.
2. **Séparer dans le temps.** On entraîne sur les soins anciens, on évalue sur les plus récents : c'est la situation réelle.
3. **Mesurer ce qui compte.** Avec 3 à 5 % d'irréguliers, un modèle qui répond toujours « régulier » a 95 % d'exactitude
   et ne sert à rien. On regarde la **précision parmi les k premiers** (sur les 100 dossiers les mieux classés, combien
   sont irréguliers ?) et la **précision moyenne**, comparées au taux de base.
4. **Évaluer sur des audits tirés au hasard.** Les audits ciblés trouvent plus d'irréguliers par construction : ils
   surestiment le taux réel. Ils peuvent enrichir l'entraînement, jamais servir à mesurer.

## Sur les données de la formation (entraînement avant juillet 2025, évaluation après ; ordres de grandeur)
Taux de base 5 % ; environ 26 % d'irréguliers parmi les 100 premiers dossiers, soit 5 fois mieux qu'un tirage au hasard.
La règle « barème dépassé » seule est exacte à 100 % mais ne voit que 7 % des irrégularités.

## Ce que le modèle ne voit pas
Le prestataire PR0183 n'apparaît qu'après la période d'entraînement : sur ses 78 dossiers irréguliers audités, 13
seulement sont dans les 300 premiers. Le contrôle par règles `MUT-06` le repère immédiatement. Réentraîné avec les
données de 2025, le modèle les classe tous dans les 100 premiers. Deux leçons : **règles et modèle sont complémentaires**,
et **un modèle se réentraîne**.

## Limites
Le modèle reproduit les irrégularités que les auditeurs ont déjà trouvées, avec leurs angles morts. Un score élevé est
une raison de regarder, pas un constat. Toute utilisation doit être accompagnée de la fiche du modèle (`fiche_modele()`).

## Dans le projet
`vigie/modeles/score_risque.py`, commande `python -m vigie score`, cahier `bac_a_sable/03_score_et_textes.ipynb`.
Mission 10 (`vigie/mes_modeles/score.py`) : vous construisez votre propre score, avec un jeu de validation, une ligne
de base faite des règles, une recherche de fuite et un seuil fixé par la capacité d'audit. La méthode est dans la fiche 11.

## Références
J. Friedman, « Greedy Function Approximation: A Gradient Boosting Machine », *Annals of Statistics*, 29 (5), 2001.
L. Grinsztajn, E. Oyallon, G. Varoquaux, « Why do tree-based models still outperform deep learning on typical tabular
data? », NeurIPS 2022. T. Saito, M. Rehmsmeier, « The Precision-Recall Plot Is More Informative than the ROC Plot When
Evaluating Binary Classifiers on Imbalanced Datasets », *PLoS ONE*, 2015. Guide utilisateur de scikit-learn,
« Histogram-Based Gradient Boosting » et « Common pitfalls ».
