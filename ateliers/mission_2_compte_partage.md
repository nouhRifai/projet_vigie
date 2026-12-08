# Mission 2 — RET-09 : compte bancaire commun à plusieurs pensionnés

**Question de contrôle.** Des pensions de personnes différentes arrivent-elles sur le même compte ?

**Règle (pédagogique).** Parmi les pensions **en paiement**, signaler celles dont le compte (`rib_masque`) reçoit au
moins 3 pensions. Le nombre est un paramètre, `nb_min`.

**Table.** `pensionnes`. **Domaine.** `prevoyance.retraite`. **Gravité.** élevée.

**À renvoyer.** Une ligne par pension concernée (et non une ligne par compte), avec le nombre de pensions sur le compte.

**Indice.** Il faut compter par groupe tout en gardant toutes les lignes : `groupby(...).transform("count")`.

**Vérifier.** `python -m pytest ateliers/tests/test_mission_2.py` — 15 pensions sur 5 comptes.

## Niveau 2 — aider le lecteur à trier, et dire ce que le contrôle apporte

```
python -m pytest ateliers/tests/test_mission_2_niveau2.py
```

### Une colonne de plus : `nb_noms_distincts`

Trois pensions sur un compte, sous un seul nom de famille : une famille, peut-être. Sous trois noms différents : la
question n'est plus la même. Ajoutez aux anomalies de RET-09 la colonne `nb_noms_distincts` : le nombre de **noms de
famille différents** (colonne `nom`) parmi les pensions **en paiement** du compte. Les 15 pensions et les 5 comptes ne changent pas.

<details><summary>Indice 1</summary>
C'est le même geste que pour <code>nb_pensions</code> : une valeur calculée par compte, répétée sur chaque pension du compte.
Seule la question change : on ne compte plus les lignes, on compte les valeurs différentes.
</details>
<details><summary>Indice 2</summary>
<code>transform("count")</code> compte les lignes ; <code>transform("nunique")</code> compte les valeurs différentes.
</details>
<details><summary>Indice 3</summary>
<code>p.groupby("rib_masque").nom.transform("nunique")</code>, calculé <b>après</b> avoir gardé les pensions en paiement,
comme <code>nb_pensions</code> : une pension clôturée ne doit pas ajouter un nom.
</details>

### Une fonction : `hors_ret04`

```python
def hors_ret04(ret09: pd.DataFrame, ret04: pd.DataFrame) -> pd.DataFrame:
```

Le contrôle RET-04 du projet signale déjà deux pensions de droit propre versées sur le même compte à des personnes
nées le même jour. RET-09 retrouve-t-il les mêmes pensions, ou en apporte-t-il de nouvelles ?

- `ret09` et `ret04` sont les **anomalies** des deux contrôles : une ligne par pension, avec la colonne `id_pensionne`.
- La fonction renvoie les lignes de `ret09` qui **ne sont pas** dans `ret04`, avec les colonnes de `ret09` et rien d'autre.
- Elle emploie `merge(..., indicator=True, validate=...)`. Une clé en double dans l'une des deux tables doit provoquer
  une erreur : c'est le rôle de `validate=`.

Pour l'essayer dans le bac à sable :

```python
ret09 = REGISTRE["RET-09"](nb_min=2).executer(jeu).anomalies
ret04 = REGISTRE["RET-04"]().executer(jeu).anomalies
hors_ret04(ret09, ret04)
```

<details><summary>Indice 1</summary>
Une jointure ordinaire garde les lignes présentes <b>des deux côtés</b> : exactement celles dont on ne veut pas.
Il faut garder toutes les lignes de <code>ret09</code>, et savoir pour chacune si elle a trouvé un partenaire.
</details>
<details><summary>Indice 2</summary>
<code>how="left"</code> garde toutes les lignes de gauche. <code>indicator=True</code> ajoute une colonne
<code>_merge</code> qui vaut <code>"both"</code> ou <code>"left_only"</code>.
</details>
<details><summary>Indice 3</summary>
Ne joignez que la clé : <code>ret09.merge(ret04[["id_pensionne"]], on="id_pensionne", how="left", indicator=True,
validate="one_to_one")</code>. Sinon les colonnes communes aux deux tables reviennent en double (<code>nom_x</code>,
<code>nom_y</code>). Gardez ensuite les lignes <code>"left_only"</code> et retirez la colonne <code>_merge</code> avec
<code>.drop(columns="_merge")</code>.
</details>

## Questions à discuter

1. Un compte commun est-il une preuve ? Citez deux explications légitimes (compte joint d'un couple, mandataire d'un
   établissement). Que demanderiez-vous comme pièce ?
2. Un des cinq comptes porte deux pensions au même nom de famille. Cela le rend-il moins suspect, ou plus ?
   Deux noms identiques désignent-ils forcément une famille ? Et deux noms écrits différemment, deux personnes ?
3. Avec `nb_min=2`, RET-09 signale 419 pensions. Combien RET-04 en signalait-il déjà ? Que reste-t-il, et ce reste
   est-il vérifiable par votre équipe ?
4. Avec `nb_min=3`, aucune pension de RET-09 n'est dans RET-04. Les deux contrôles font-ils double emploi ?
