# Mission 3 — RET-10 : chute de la masse salariale déclarée

**Question de contrôle.** Un employeur déclare-t-il soudain beaucoup moins de salaires que l'année précédente ?

**Règle (pédagogique).** Pour chaque employeur, comparer la masse salariale déclarée d'un exercice à celle de l'exercice
précédent. Anomalie si la baisse dépasse 30 %. Le seuil est un paramètre, `baisse_max_pct`.

**Table.** `declarations_employeurs`. **Domaine.** `prevoyance.retraite`. **Gravité.** moyenne.

**Indice.** Trier par employeur et exercice, puis `groupby("id_employeur")....shift()` donne la valeur de la ligne
précédente du même employeur. Le premier exercice n'a pas de précédent : il ne peut pas être en anomalie.

**Vérifier.** `python -m pytest ateliers/tests/test_mission_3.py` — 4 employeurs.

## Niveau 2 — précédent ne veut pas dire « la ligne d'avant », et une baisse se juge dans son contexte

```
python -m pytest ateliers/tests/test_mission_3_niveau2.py
```

Vous modifiez votre classe RET-10. Sur les données du projet, le résultat du socle ne doit pas changer : toujours les
quatre mêmes employeurs. Les tests du niveau 2 fabriquent de petits jeux de données où la différence apparaît.

### 1. Ne comparer que deux exercices qui se suivent

`shift()` donne la **ligne** précédente du même employeur. Si un employeur a déclaré 2023 et 2025, mais pas 2024, la
ligne précédente de 2025 est celle de 2023 : la « baisse sur un an » est en réalité une baisse sur deux ans.

Règle à appliquer : un exercice n'est comparé au précédent que si celui-ci est **l'exercice d'avant** (2025 se compare
à 2024, à rien d'autre). Sinon, pas de comparaison, donc pas d'anomalie.

Dans les données du projet, les 596 employeurs déclarent tous 2023, 2024 et 2025. Un contrôle se juge aussi sur les
fichiers qu'il recevra demain.

<details><summary>Indice 1</summary>
Il vous faut, pour chaque ligne, deux informations sur la ligne précédente du même employeur : sa masse salariale
(vous l'avez déjà) et <b>son exercice</b>.
</details>
<details><summary>Indice 2</summary>
<code>shift()</code> fonctionne sur plusieurs colonnes à la fois :
<code>d.groupby("id_employeur")[["exercice", "masse_salariale_declaree_dh"]].shift()</code>.
</details>
<details><summary>Indice 3</summary>
<code>serie.where(condition)</code> garde la valeur là où la condition est vraie et met une valeur manquante ailleurs.
Condition : <code>d.exercice - precedent.exercice == 1</code>. Une masse précédente manquante donne une baisse
manquante, qui n'est jamais supérieure au seuil : la ligne ne sort pas.
</details>

### 2. Le paramètre `reference`

```python
parametres_defaut = {"baisse_max_pct": 30.0, "reference": "exercice_precedent"}
```

Une baisse de 30 % n'a pas le même sens dans un secteur stable et dans un secteur où tout le monde recule.

| Valeur de `reference` | Ce que le contrôle signale |
|---|---|
| `"exercice_precedent"` (par défaut) | Le comportement du socle : la baisse de l'employeur dépasse `baisse_max_pct` |
| `"secteur"` | L'employeur baisse **nettement plus que son secteur** : l'écart entre sa baisse et la baisse **médiane des employeurs du même secteur, pour le même exercice**, dépasse `baisse_max_pct` points |

Exemple : un employeur baisse de 28 % l'année où, dans son secteur, l'évolution médiane est une hausse de 4 % (une
« baisse » de −4 %). L'écart est de 28 − (−4) = 32 points : il est signalé avec `reference="secteur"`, pas sans.
Cette règle de comparaison est pédagogique, comme le seuil.

Ce qu'il faut faire :
- le secteur est dans la table `employeurs` (colonne `secteur`) : ajoutez `"employeurs"` à l'attribut `tables` ;
- joignez-la aux déclarations par `id_employeur`, avec `validate="many_to_one"` : un employeur en double dans la table
  `employeurs` doit arrêter le contrôle, pas compter ses déclarations deux fois ;
- en mode `"secteur"`, renvoyez en plus les colonnes `secteur`, `baisse_mediane_secteur_pct` et `ecart_au_secteur_pts`.

<details><summary>Indice 1</summary>
Calculez d'abord la baisse de chaque employeur, comme dans le socle. La référence du secteur est une valeur par groupe
(secteur et exercice), à répéter sur chaque ligne du groupe : vous avez déjà fait ce geste dans la mission 2.
</details>
<details><summary>Indice 2</summary>
<code>d.merge(jeu["employeurs"][["id_employeur", "secteur"]], on="id_employeur", how="left", validate="many_to_one")</code>,
puis <code>d.groupby(["secteur", "exercice"]).baisse_pct.transform("median")</code>.
</details>
<details><summary>Indice 3</summary>
Dans <code>verifier</code> : le calcul commun, puis <code>if self.p.reference == "secteur":</code> la jointure, la
médiane, l'écart et le filtre sur l'écart ; sinon le filtre du socle. Une médiane calculée sur tous les employeurs,
ou sur toutes les années d'un secteur, ne répond pas à la question : relisez le tableau ci-dessus.
</details>

## Questions à discuter

1. Ce contrôle et `RET-07` (masse déclarée inférieure aux salaires des affiliés) regardent le même risque sous deux
   angles. Lequel a besoin de deux fichiers ? Lequel détecte une fraude installée depuis toujours ?
2. Avec `reference="secteur"`, un cinquième employeur apparaît. Lequel, et pourquoi ? Les quatre premiers restent-ils ?
3. Un employeur n'a rien déclaré pendant un an. Votre contrôle ne le signale plus à son retour. Quel autre contrôle
   devrait signaler l'exercice manquant lui-même ?
4. Un secteur ne compte que deux employeurs. Que vaut sa médiane ? Que feriez-vous dans ce cas ?
