# Fiche 01 — Pourquoi des classes ?

**En une phrase.** Une classe range ensemble ce qu'un contrôle *est* (son code, sa gravité, ses seuils) et ce qu'il *fait*
(vérifier), si bien que le moteur peut traiter tous les contrôles de la même façon sans les connaître.

## Principe
- Une **fonction** répond à « comment calculer ». Vingt fonctions de contrôle ont vingt signatures différentes : il faut
  les appeler une par une, et rien ne dit laquelle est grave ni quels seuils elle utilise.
- Une **classe** est un moule. `Controle` fixe la forme commune : des attributs (`code`, `nom`, `gravite`, `tables`,
  `parametres_defaut`) et une méthode obligatoire, `verifier(jeu)`.
- L'**héritage** : `class MontantPension(Controle)` reçoit tout ce que `Controle` sait faire (`executer`, gestion des
  erreurs, chronométrage) et n'écrit que ce qui lui est propre.
- Le **décorateur** `@enregistrer` inscrit la classe dans un registre : le moteur parcourt le registre, il n'y a aucune liste à tenir à la main.
- Le **patron de méthode** : `executer()` est écrit une fois dans la classe de base et appelle `verifier()`, `detail()`
  et `enjeu()` que chaque contrôle fournit. C'est le noyau qui garantit que tous les contrôles se comportent pareil.

## Ce qu'on y gagne
Ajouter un contrôle ne modifie qu'un fichier. La synthèse, le classeur, le manifeste et le tableau de bord le prennent
en compte sans une ligne de plus. Un assistant IA à qui l'on donne l'interface produit un contrôle compatible du premier coup.

## Limites
Une classe pour un calcul qu'on ne fera qu'une fois est de la cérémonie inutile : dans le bac à sable, une fonction ou
trois lignes suffisent. On passe à la classe quand le calcul devient une règle qu'on veut relancer, tester et tracer.

## Dans le projet
`vigie/noyau/controle.py` (70 lignes utiles), puis n'importe quel contrôle de `vigie/domaines/prevoyance/retraite.py`.

## Pour aller plus loin
Tutoriel officiel Python, chapitre « Classes » (docs.python.org) ; Gamma, Helm, Johnson, Vlissides, *Design Patterns*
(1994), patron « Template Method ».
