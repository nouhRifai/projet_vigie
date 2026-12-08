# Fiche 04 — Mesurer un délai quand des dossiers ne sont pas clos (Kaplan-Meier)

**En une phrase.** Calculer un délai sur les seuls dossiers terminés l'embellit toujours, parce que les dossiers les
plus lents sont justement ceux qui ne sont pas encore terminés.

## Principe
Une demande encore en instance depuis 120 jours donne une information partielle : son délai sera d'**au moins** 120 jours.
C'est une durée **censurée**. L'estimateur de Kaplan-Meier utilise cette information : à chaque durée où un dossier se
clôt, il calcule la part des dossiers encore ouverts qui se closent, puis multiplie ces parts.

Exemple à la main : trois dossiers clos à 10, 20 et 30 jours, deux encore ouverts depuis 25 et 40 jours.
- à 10 j : 5 dossiers suivis, 1 se clôt → il en reste 4/5 = 80 %
- à 20 j : 4 suivis, 1 se clôt → 80 % × 3/4 = 60 %
- à 25 j : un dossier ouvert sort de l'observation sans se clore : la part ne bouge pas, mais il n'en reste que 2 suivis
- à 30 j : 2 suivis, 1 se clôt → 60 % × 1/2 = 30 %

La médiane est la première durée où la part passe sous 50 % : 30 jours, et non 20 comme sur les seuls dossiers clos.

## Sur les données de la formation
Médiane de 44 jours sur les dossiers liquidés, 55 jours avec les demandes en instance ; part des demandes en attente
après 90 jours : 18 % contre 30 %.

## Hypothèse et limites
La censure doit être **non informative** : un dossier ne doit pas être encore ouvert *parce qu'*il est plus difficile
d'une façon que les données ne montrent pas. Et si moins de la moitié des dossiers se closent, la médiane n'existe pas.

## Dans le projet
Classe `KaplanMeier` dans `statistiques.py` (15 lignes), indicateur `delais_de_liquidation` et contrôle `RET-08`.

## Référence
E. L. Kaplan, P. Meier, « Nonparametric Estimation from Incomplete Observations », *Journal of the American Statistical
Association*, 53 (282), 1958. Bibliothèque de référence : lifelines (à installer dans un environnement séparé).
