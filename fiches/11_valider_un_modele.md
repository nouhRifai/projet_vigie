# Fiche 11 — Valider un modèle sans se tromper soi-même

**En une phrase.** Un modèle se juge sur des données qu'il n'a jamais vues, postérieures à celles qui l'ont formé,
et qui n'ont servi à aucun de vos choix.

## Trois jeux, trois rôles
| Jeu | Rôle | Règle |
|---|---|---|
| **Entraînement** | le modèle apprend | le passé |
| **Validation** | **vous choisissez** : variables, réglages, moment d'arrêter, seuil | la période suivante ; on peut y revenir autant qu'on veut |
| **Test** | **vous jugez**, une seule fois, à la fin | la période la plus récente |

Chaque fois que vous regardez un résultat et changez quelque chose, vous apprenez un peu du jeu que vous regardez.
C'est pourquoi les choix se font sur la validation : le test doit rester intact jusqu'au bout. Un chiffre mesuré sur
un jeu qui a servi à régler est toujours trop flatteur.

**On ne découpe pas au hasard.** On découpe selon ce qui sépare aujourd'hui de demain :
- par **date** quand on prédit l'avenir (dossiers, cotisations) ;
- par **entité** quand les lignes d'une même entité se ressemblent (un employeur, une personne, une formulation de phrase) ;
- par les deux quand il le faut.

## La fuite
Une fuite est une information qui contient la réponse et qui ne sera pas disponible au moment d'utiliser le modèle.
Deux formes courantes :
- une variable **remplie après coup** (une date de dernière modification, un statut mis à jour après l'audit) ;
- une variable de contexte calculée **avec le futur** (le nombre total d'actes d'un adhérent, y compris ceux qui suivent).

Signes qui doivent alerter : un résultat trop beau, une variable qui sépare presque parfaitement à elle seule.
Remède : pour chaque variable, se demander « à quelle date cette valeur a-t-elle été connue ? ».

## Une ligne de base
Avant tout modèle, mesurer ce que donne la méthode la plus simple : les règles déjà programmées, des mots-clés, la
dernière valeur connue. Un modèle qui ne fait pas mieux n'apporte rien, et coûte plus cher à maintenir.

## L'incertitude d'une mesure
Un chiffre mesuré sur peu de cas bouge beaucoup. Trois instruments :
1. **L'intervalle** : pour une proportion p mesurée sur n cas indépendants, environ ± 1,96 × √(p(1−p)/n).
   Pour un phénomène rare, n est le nombre de cas rares, pas le nombre de lignes. Diviser l'incertitude par deux
   demande quatre fois plus de cas.
2. **Le rééchantillonnage** : retirer au sort, avec remise, autant de cas qu'il y en a, refaire la mesure, recommencer
   deux cents fois ; les quantiles donnent l'intervalle. Cela marche pour n'importe quelle mesure.
3. **Les graines** : réentraîner avec une autre graine. Un écart entre deux modèles plus petit que l'écart d'une graine
   à l'autre n'est pas un résultat.

L'unité qui compte est l'unité **indépendante** : l'irrégulier audité au hasard, l'employeur, la formulation distincte.
Douze réclamations tirées de la même phrase ne valent pas douze observations.

## Régler, calibrer, fixer un seuil
- **Régler** : essayer quelques réglages, garder le meilleur sur la validation. Puis réentraîner avec la validation
  avant de juger sur le test : le modèle final doit avoir vu les données les plus récentes.
- **Calibrer** : un score de 0,8 veut-il dire 80 % ? On le vérifie par tranches de score (courbe de fiabilité).
  Un score peut bien ordonner sans être une probabilité.
- **Le seuil** vient de l'usage, pas d'une valeur ronde : combien de dossiers l'équipe peut-elle vérifier ?

## Un modèle vieillit
Les comportements changent, de nouveaux acteurs apparaissent. Un modèle ne reconnaît pas ce qu'il n'a jamais vu :
c'est pourquoi les règles restent, et pourquoi on réentraîne régulièrement en remesurant à chaque fois.

## Limites
Aucune de ces précautions ne dit si la cible est la bonne. Un modèle formé sur les irrégularités trouvées par les
auditeurs reproduit ce qu'ils savent déjà chercher.

## Dans le projet
Mission 10 (`vigie/mes_modeles/score.py`) : variables du passé, découpage en trois, score des règles, recherche de
fuite, réglage, intervalle, seuil par capacité. Missions 9, 11 et 12 : découpage par personne, par employeur et par date,
par formulation. Tests de modèles : mission 13.

## Références
S. Kaufman, S. Rosset, C. Perlich, O. Stitelman, « Leakage in Data Mining: Formulation, Detection, and Avoidance »,
*ACM Transactions on Knowledge Discovery from Data*, 6 (4), 2012.
Documentation de scikit-learn (scikit-learn.org), « Cross-validation: evaluating estimator performance » et « Probability calibration ».
