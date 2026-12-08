# Fiche 12 — Réseaux de neurones : du premier réseau au transformeur ajusté

**En une phrase.** Un réseau de neurones est une fonction à très nombreux réglages (les poids), qu'on ajuste pas à pas
pour réduire une erreur mesurée sur des exemples ; son intérêt apparaît quand la donnée est du texte, une image ou
une séquence, pas un tableau.

## Le vocabulaire, dans l'ordre où on le rencontre
| Mot | Ce que c'est |
|---|---|
| **Tenseur** | un tableau de nombres, comme un tableau numpy, que la bibliothèque sait dériver et envoyer sur une carte graphique |
| **Couche** | une multiplication par des poids, suivie d'une fonction simple ; un réseau empile des couches |
| **Perte** | un nombre qui mesure l'erreur du réseau sur un lot d'exemples ; plus il est petit, mieux c'est |
| **Gradient** | pour chaque poids, le sens dans lequel le modifier pour faire baisser la perte |
| **Optimiseur** | ce qui modifie les poids d'un petit pas dans ce sens |
| **Lot** | quelques dizaines d'exemples traités ensemble |
| **Époque** | un passage complet sur les exemples d'entraînement |

## La boucle d'entraînement
Quatre gestes par lot, toujours dans cet ordre :
```python
optimiseur.zero_grad()        # 1. oublier les gradients du lot précédent
perte = calculer(lot)         # 2. mesurer l'erreur sur ce lot
perte.backward()              # 3. calculer le gradient de chaque poids
optimiseur.step()             # 4. corriger les poids d'un petit pas
```
Toute la suite, du réseau de la mission 11 au transformeur de la mission 12, repose sur ces quatre lignes.

## Le sur-apprentissage et l'arrêt précoce
À force d'époques, le réseau finit par apprendre par cœur ses exemples : la perte d'entraînement continue de baisser,
celle de la **validation** remonte. On surveille donc la validation à chaque époque, on garde le meilleur état, et on
s'arrête dès qu'elle ne progresse plus. Le jeu de test n'intervient pas (fiche 11).

## Tableau ou réseau ?
Sur des données en tableau (montants, dates, comptages), un gradient boosting fait le plus souvent aussi bien qu'un
réseau, s'entraîne plus vite et s'explique mieux. Mesurer les deux sur le même jeu de test, et choisir le plus simple
à égalité. Le réseau prend l'avantage quand l'information est dans le **sens** d'un texte ou l'**ordre** d'une séquence.

## Le texte : quatre approches
| Approche | Ce qu'elle voit | Exemples nécessaires | Coût |
|---|---|---|---|
| Mots-clés | des mots choisis à la main | aucun | nul |
| TF-IDF et modèle linéaire | les mots présents, pondérés ; pas leur ordre ni leur sens | quelques centaines | très faible |
| Transformeur pré-entraîné, ajusté | le sens d'une phrase, y compris une tournure jamais vue | quelques centaines à quelques milliers | une carte graphique, quelques minutes |
| Modèle de langage par API | le sens, sans aucun exemple : on lui décrit les catégories | aucun | à l'appel ; données fictives uniquement, sauf hébergement interne |

**Pré-entraîné** : le modèle a déjà lu d'immenses volumes de français et sait que « on ne m'a rien refusé » n'est pas
un refus. **Ajuster** (*fine-tuning*) : poursuivre son entraînement quelques minutes sur nos exemples classés, avec
la boucle ci-dessus. C'est ce savoir préalable, et non la taille du réseau, qui fait la différence avec le TF-IDF.

**Mesurer honnêtement** : découper par formulation, pas par ligne. Sinon le modèle retrouve dans le test des phrases
qu'il a déjà lues, et n'importe quelle méthode paraît excellente.

## Encadrer
- Un modèle téléchargé tourne chez vous ; le site d'où il vient et Colab sont des services externes : on n'y envoie
  que des données fictives. Pour des textes réels, il faut un hébergement interne.
- Tout modèle arrive avec sa fiche : objet, données d'entraînement, mesure, limites (fiche 06).
- Le modèle oriente, l'agent instruit et décide.

## Limites
Un réseau ne dit pas pourquoi il classe ainsi. Il reproduit les erreurs de ses exemples. Il se trompe avec assurance
sur ce qui ne ressemble à rien de ce qu'il a vu.

## Dans le projet
Mission 11 (`vigie/mes_modeles/reseau.py`, cahier `gpu/mission_11_reseau.ipynb`) : un premier réseau, comparé à un
gradient boosting. Mission 12 (`vigie/mes_modeles/textes.py`, cahier `gpu/mission_12_textes.ipynb`) : les quatre approches.

## Références
I. Goodfellow, Y. Bengio, A. Courville, *Deep Learning*, MIT Press, 2016 (chapitres 6 à 8).
A. Vaswani et al., « Attention Is All You Need », *Advances in Neural Information Processing Systems*, 30, 2017.
L. Martin et al., « CamemBERT: a Tasty French Language Model », *Proceedings of ACL*, 2020.
