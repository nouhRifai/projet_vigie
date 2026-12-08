# Ateliers

Chaque mission ajoute quelque chose au projet : un contrôle, un modèle, un onglet, des tests.
Les tests de la mission existent déjà : ils disent quand c'est terminé.

```
python -m pytest ateliers/tests/test_mission_1.py        rouge au départ, vert à la fin
python -m vigie lancer prevoyance                        votre contrôle apparaît dans la synthèse
```

## Où écrire

| Vous écrivez… | dans… | Missions |
|---|---|---|
| un contrôle | `vigie/domaines/prevoyance/mes_controles.py` | 1 à 5, 13 |
| un modèle | `vigie/mes_modeles/` : un fichier par mission, avec des fonctions « à trous » | 7, 9 à 12, 14 |
| un onglet | `vigie/restitution/tableaux.py` (les calculs, à trous) et `vigie/restitution/app.py` (l'affichage) | 8 |
| vos propres tests | `ateliers/mes_tests/` | 7, 10, 13 |

**Un trou**, c'est une fonction dont la docstring dit ce qu'il faut écrire, et dont le corps est
`raise NotImplementedError("Mission 10, trou 2 : …")`. Remplacez cette ligne par votre code. De 3 à 12 lignes suffisent.
Les fonctions marquées « FOURNI » sont prêtes : lisez leur docstring, vous en aurez besoin.

## Trois niveaux

| Niveau | Pour qui | Test |
|---|---|---|
| **Socle** | tout le monde | `test_mission_N.py` |
| **Niveau 2** | dès que le socle est vert | `test_mission_N_niveau2.py` |
| **Extension** | s'il reste du temps | pas de test : une question ouverte |

Le test d'un trou ne dépend pas des trous précédents : si vous bloquez, passez au suivant et revenez-y.
Chaque énoncé contient des **indices gradués**, repliés : ouvrez le premier, essayez, puis le suivant.

## La boucle de travail, avec ou sans assistant IA

1. **Lire** la mission et reformuler la règle avec vos mots, sur un exemple chiffré.
2. **Explorer** dans `bac_a_sable/` : regarder la table, essayer.
3. **Écrire** (à la main, ou avec un gabarit de `prompts/` après `python -m vigie decrire`).
4. **Comprendre** chaque ligne. Ce que vous ne savez pas expliquer n'entre pas dans le projet.
5. **Tester**, puis vérifier trois résultats à la main.

## Les missions

| Mission | Jour | Sujet | Ce qu'on y apprend |
|---|---|---|---|
| 1 | 1 | MUT-08 Dépôt tardif | écart entre deux dates, filtre, paramètre ; réconcilier un total ; comparer aux pairs |
| 2 | 2 | RET-09 Compte bancaire partagé | compter par groupe sans perdre les lignes ; croiser deux contrôles |
| 3 | 2 | RET-10 Chute de masse salariale | comparer une ligne à la précédente ; exercices manquants ; référence sectorielle |
| 9 | 2 | Rapprocher un registre de décès | blocage, similarités, précision et rappel, premier modèle appris, seuil selon le coût |
| 4 | 3 | MUT-09 Réserves faibles | réutiliser une fonction ; une trajectoire et sa prolongation |
| 5 | 3 | RET-11 Liquidation très longue | délai, enjeu ; délais censurés par groupe |
| 10 | 3 | Construire un score de risque | variables sans fuite, trois jeux, ligne de base, réglage, incertitude, seuil |
| 11 | 4 | Un premier réseau de neurones | fenêtres, boucle d'entraînement, arrêt précoce, comparaison honnête |
| 12 | 4 | Réclamations en texte libre | découper par formulation, TF-IDF, transformeur ajusté, lecture des erreurs |
| 7 | 4 | Collecte d'une publication | du PDF à la table vérifiée |
| 13 | 5 | Écrire ses tests avec méthode | cas et valeurs limites, AAA, rouge-vert-remanier, tests de modèles |
| 8 | 5 | Tableau de bord | lire et étendre `app.py` |
| 14 | libre | Mortalité et engagements | observé contre attendu, intervalle, effet sur un bilan |

Les missions 11 et 12 emploient PyTorch : elles se font dans Colab, avec les cahiers `gpu/mission_11_reseau.ipynb`
et `gpu/mission_12_textes.ipynb`. Rien à installer sur votre poste.

Toutes les données sont fictives. Tous les seuils sont pédagogiques.
