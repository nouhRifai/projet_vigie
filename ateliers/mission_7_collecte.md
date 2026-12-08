# Mission 7 — D'une publication à une table vérifiée

**Jour 4 · fichier à compléter : `vigie/mes_modeles/publication.py`**

**Question de contrôle.** Un tableau extrait d'un PDF peut-il entrer tel quel dans une analyse ?

**Ce que vous avez.** Un bulletin statistique fictif, `donnees/publications/bulletin_statistique_fictif.pdf`, et deux
fonctions du projet : `extraire_tables` (les tableaux bruts, en texte) et `nettoyer_table` (en-têtes, nombres).

**Ce que vous construisez.** Un contrôle simple, à passer sur tout tableau collecté avant de s'en servir : la somme
des lignes redonne-t-elle le total publié ? Une ligne décalée ou un chiffre mal lu ne se voient pas à l'œil ; un total
qui ne tombe pas juste, si.

```
python -m pytest ateliers/tests/test_mission_7.py        rouge au départ, vert à la fin
python -m vigie.mes_modeles.publication                  extrait les tableaux du bulletin et vérifie leurs totaux
```

Les fonctions marquées « FOURNI » sont prêtes : lisez leur docstring, vous en aurez besoin.

## 1. Extraire (hors ligne)

```python
from vigie.mes_modeles.publication import tables_du_bulletin
par_regime, par_exercice = tables_du_bulletin()
```

`tables_du_bulletin` enchaîne `extraire_tables` et `nettoyer_table`. Regardez les deux tableaux : leurs colonnes,
leurs lignes, leurs unités. Lequel a une ligne « Ensemble » ?

## 2. Vérifier — trou 1, `verifier_totaux`

```python
def verifier_totaux(table: pd.DataFrame, tolerance: float = TOLERANCE) -> pd.DataFrame:
```

Avant d'écrire, répondez sur papier : **pour quelles colonnes cette vérification n'a-t-elle pas de sens ?**

La fonction renvoie une ligne par colonne **additive** du tableau, avec ces colonnes, dans cet ordre :

| Colonne | Contenu |
|---|---|
| `colonne` | le nom de la colonne vérifiée |
| `somme_des_lignes` | la somme des lignes de détail ; la ligne « Ensemble » n'en fait pas partie |
| `total_publie` | la valeur de la ligne « Ensemble » |
| `ecart` | `somme_des_lignes - total_publie` |
| `conforme` | vrai si la valeur absolue de l'écart ne dépasse pas `tolerance` × la valeur absolue du total publié |

- La tolérance est **relative** : 0,001 veut dire 0,1 % du total. Elle couvre les arrondis de publication. Sa valeur est pédagogique.
- Les colonnes qui ne s'additionnent pas ne figurent pas dans le résultat.
- Un tableau sans ligne « Ensemble » n'a pas de total à vérifier : la fonction s'arrête sur une erreur (`ValueError`).

<details><summary>Indice 1</summary>
Des effectifs et des montants s'additionnent d'un régime à l'autre. Un rapport ne s'additionne pas : avec 2 cotisants
par pensionné dans un régime et 5 dans un autre, l'ensemble n'en a pas 7. Vérifier cette colonne donnerait une alerte
sur un tableau juste.
</details>
<details><summary>Indice 2</summary>
Deux fonctions fournies font le tri : <code>separer_le_total(table)</code> rend les lignes de détail et la ligne
« Ensemble » (ou s'arrête s'il n'y en a pas) ; <code>colonnes_additives(table)</code> rend les colonnes dont l'en-tête
porte une unité de quantité. Lisez comment elle décide : la règle vaut pour ce bulletin, pas pour tous.
</details>
<details><summary>Indice 3</summary>
<code>lignes[colonnes].sum()</code> donne une somme par colonne ; <code>total[colonnes]</code> donne les totaux publiés,
dans le même ordre. Rangez-les dans un tableau :
<code>pd.DataFrame({"colonne": colonnes, "somme_des_lignes": sommes.to_numpy(), "total_publie": totaux.to_numpy(dtype=float)})</code>.
</details>
<details><summary>Indice 4</summary>
N'écrivez jamais <code>somme == total</code> entre deux nombres à virgule : pour l'ordinateur, 1,1 + 2,2 + 3,3 vaut
6,6000000000000005. Comparez l'écart à la tolérance : <code>bilan.ecart.abs() <= tolerance * bilan.total_publie.abs()</code>.
</details>

### Votre test (livrable)

Écrivez un test de votre cru dans `ateliers/mes_tests/test_ma_publication.py` : un petit tableau écrit à la main, avec
une ligne « Ensemble », **un total volontairement faux** et une colonne de rapport ; puis ce que vous affirmez du
résultat. Lancez-le : `python -m pytest ateliers/mes_tests/test_ma_publication.py`. Faussez ensuite votre fonction
(retirez la tolérance, par exemple) : votre test le voit-il ?

## 3. Exploiter

Calculez pour chaque régime le rapport prestations / cotisations et classez les régimes. La ligne « Ensemble »
a-t-elle sa place dans ce classement ?

## 4. Collecter (avec une connexion)

Choisissez une publication officielle publique, collectez-la avec `python -m vigie collecter <adresse>`, et ouvrez
`donnees/publications/provenance.json`. Que faudrait-il ajouter à un rapport pour qu'un lecteur retrouve le chiffre ?
Passez `verifier_totaux` sur un de ses tableaux : que faut-il adapter (libellé du total, unités) ?

## Questions à discuter

1. La somme des régimes redonne-t-elle la ligne « Ensemble » ? Pour quelles colonnes cette vérification n'a-t-elle
   pas de sens ? Comment recalculeriez-vous le rapport démographique d'ensemble pour le vérifier quand même ?
2. Le second tableau donne des adhérents par exercice, en milliers. L'en-tête porte une unité de quantité : peut-on
   pour autant additionner les adhérents de 2021 à 2025 ? Additive, oui, mais selon quelle dimension ?
3. Le tableau extrait est-il utilisable tel quel ? Notez ce qu'il a fallu reprendre à la main.
4. Un total qui tombe juste prouve-t-il que chaque ligne est juste ? Citez une erreur d'extraction que ce contrôle ne voit pas.
5. Quelle tolérance choisiriez-vous pour un tableau publié en milliards avec une décimale ? Pourquoi dépend-elle de la publication ?

## Pour un usage réel

Ce qu'il faudrait : la liste des colonnes additives **établie à la lecture de chaque publication**, pas devinée d'après
l'en-tête ; le libellé exact de la ligne de total ; une tolérance fixée d'après la précision publiée. Et toujours :
l'adresse, la date de collecte et l'empreinte du fichier (fiche 08), pour qu'un lecteur retrouve le chiffre.
