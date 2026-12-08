# Fiche 05 — Les provisions suffisent-elles ? Triangle de liquidation et Chain Ladder

**En une phrase.** On estime ce qu'il reste à payer sur les soins déjà réalisés en prolongeant la cadence de règlement
observée, puis on juge la provision déclarée sur ce qui a réellement été payé ensuite.

## Principe
- Le **triangle** croise la période des soins (lignes) et le temps écoulé jusqu'au règlement (colonnes), en cumulé.
  Les périodes récentes sont incomplètes : c'est la partie vide du triangle.
- Un **facteur de développement** est le rapport entre deux colonnes voisines, calculé sur les lignes où les deux sont
  connues. Exemple : si 100, 110 deviennent 150, 165 un trimestre plus tard, le facteur vaut 315 / 210 = 1,5.
- On **complète** le triangle en appliquant les facteurs ; la provision est la charge finale moins ce qui est déjà payé.

## Sur les données de la formation
Sur l'ensemble des mutuelles, Chain Ladder estime la provision à moins de 2 % de ce qui a réellement été payé ensuite.
Mutuelle par mutuelle, l'erreur peut dépasser 20 % : la méthode a besoin de volume.

## Le juge de paix
Une provision se contrôle **a posteriori** : provision déclarée à la clôture contre paiements réels sur les soins
antérieurs. C'est le contrôle `MUT-07`, qui fait ressortir la mutuelle dont la provision couvre la moitié des paiements.

## Hypothèses et limites
La cadence de règlement passée doit se reproduire : un changement de délai de traitement, de barème ou de comportement
des adhérents la fausse. La dernière diagonale pèse lourd. La version déterministe ne donne aucune marge d'erreur ;
Mack (1993) en propose une.

## Dans le projet
`triangle_liquidation` et classe `ChainLadder` dans `statistiques.py` ; test calculable à la main dans `tests/test_prevoyance.py`.

## Référence
T. Mack, « Distribution-free Calculation of the Standard Error of Chain Ladder Reserve Estimates », *ASTIN Bulletin*,
23 (2), 1993. Bibliothèque libre : chainladder.
