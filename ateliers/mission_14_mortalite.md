# Mission 14 — Mortalité observée et engagements du régime

**Extension libre · environ 60 minutes · fichier à compléter : `vigie/mes_modeles/mortalite.py`**

**Question de contrôle.** Le régime évalue ses engagements avec une table de mortalité. Les pensionnés décèdent-ils
au rythme que cette table prévoit ? Et si ce n'est pas le cas, de combien les engagements changent-ils ?

**Ce que vous avez.** Dans `donnees/prevoyance_sociale/` :
- `pensionnes` : 9 330 pensionnés, avec leur date de naissance et la date de liquidation de leur pension ;
- `registre_deces_fictif` : 404 actes de décès, dont 334 portent l'identifiant d'un pensionné ;
- `table_mortalite_fictive` : pour chaque âge, `qx`, la probabilité de décéder dans l'année ;
- `parametres_regime.json` : les paramètres du régime (réserves, taux, âge de la retraite) ;
- `vigie/domaines/prevoyance/actuariat.py` : un bilan actuariel simplifié, que personne n'a encore utilisé dans les missions.

**Ce que vous construisez.** Un tableau par tranche d'âge : personnes exposées, décès observés, décès attendus selon
la table, rapport entre les deux, et un intervalle autour de ce rapport. Puis une table « ajustée » et son effet sur
quatre mesures du régime. Le registre couvre un an : la précision est limitée, et le montrer fait partie du travail.

```
python -m pytest ateliers/tests/test_mission_14.py        rouge au départ, vert à la fin
python -m vigie.mes_modeles.mortalite                     enchaîne vos fonctions et affiche les deux tableaux
```

Les fonctions marquées « FOURNI » sont prêtes : lisez leur docstring, vous en aurez besoin. Chaque trou a son test,
et le test d'un trou ne dépend pas des trous précédents : si vous bloquez, passez au suivant.

## Les mots du jour

- **Exposé** : une personne qui pouvait décéder pendant la période observée, et dont on aurait connu le décès.
- **qx** : la probabilité, lue dans la table, de décéder dans l'année quand on a l'âge x.
- **Décès attendus** : le nombre de décès que la table prévoit pour les personnes exposées. C'est une somme de probabilités.
- **Rapport observé / attendu** : 1 si la table se vérifie, moins de 1 s'il y a moins de décès que prévu.
- **Engagements** : la valeur aujourd'hui des pensions que le régime devra payer pour les droits déjà acquis.
- **Horizon de viabilité** : l'année où les réserves sont épuisées, dans la projection du projet.

## Les choix de méthode (tous pédagogiques)

Aucun de ces choix n'est une règle de gestion ni une règle réglementaire. Ils sont simples exprès, et chacun se discute.

| Choix | Ce que l'on fait ici |
|---|---|
| Période observée | Du premier au dernier décès du registre : du 1er octobre 2025 au 29 septembre 2026 |
| Personnes exposées | Les pensionnés présents au début de la période. Chacun compte pour une période entière |
| Pensions liquidées pendant la période | Laissées de côté, avec leurs décès |
| Décès attendus | `qx` de l'âge au début de la période, multiplié par la durée de la période en années |
| Tranches d'âge | Cinq ans, de « moins de 65 ans » à « 90 ans et plus » |
| Intervalle | Approximation de Poisson, à 90 % |
| Table ajustée | Le même coefficient à tous les âges |

## Les cinq trous

### Trou 1 — `exposes_et_deces`
Une ligne par pensionné exposé, avec son âge au début de la période et une colonne qui dit s'il est décédé pendant
la période. La question à trancher : qui met-on au dénominateur, et quels décès met-on au numérateur ?
Les deux doivent venir de la même population.

<details><summary>Indice 1</summary>
Trois catégories de pensionnés ne sont pas exposés ou pas décédés « dans la période » : ceux dont la pension est
liquidée après le début, ceux qui sont décédés avant le début, ceux qui décèdent après la fin. Relisez la docstring
pour savoir ce que l'on fait de chacun.
</details>
<details><summary>Indice 2</summary>
Gardez d'abord les actes qui portent un identifiant : <code>registre.dropna(subset=["id_pensionne"])</code>.
Puis rattachez-les aux pensionnés : <code>pensionnes.merge(actes, on="id_pensionne", how="left", validate="one_to_one")</code>.
Avec <code>how="left"</code>, les pensionnés vivants restent dans le tableau, avec une date de décès vide.
</details>
<details><summary>Indice 3</summary>
Un filtre sur <code>date_liquidation &lt;= debut</code>, un autre pour écarter <code>date_deces &lt; debut</code>
(le signe <code>~</code> inverse une condition). <code>age_revolu(dates_de_naissance, debut)</code> donne l'âge ;
<code>date_deces.between(debut, fin)</code> dit si le décès tombe dans la période, bornes comprises.
</details>

### Trou 2 — `observes_et_attendus`
Par tranche d'âge : combien d'exposés, combien de décès observés, combien de décès attendus.
Un décès attendu n'est pas un nombre entier : une personne de 80 ans « apporte » son `qx`, soit 0,06 décès environ.

<details><summary>Indice 1</summary>
Il faut le <code>qx</code> de l'âge de chaque personne : une jointure sur la colonne <code>age</code>, avec
<code>validate="many_to_one"</code> (plusieurs personnes ont le même âge, la table n'a qu'une ligne par âge).
</details>
<details><summary>Indice 2</summary>
Le registre couvre un peu moins d'un an : multipliez <code>qx</code> par <code>duree_annees</code>.
La fonction fournie <code>tranche_d_age(ages, bornes)</code> donne la tranche de chaque personne.
</details>
<details><summary>Indice 3</summary>
<code>groupby("tranche_age", observed=False).agg(exposes=("age", "size"), deces_observes=("decede", "sum"), deces_attendus=("attendu", "sum"))</code>.
<code>observed=False</code> garde les tranches vides.
</details>

### Trou 3 — `rapport_observe_attendu`
Le rapport, et un intervalle. Un nombre de décès a une part de hasard : avec les mêmes personnes et la même
mortalité, une autre année aurait donné un autre nombre. L'approximation retenue : ce nombre varie d'environ sa
racine carrée. Pour 100 décès, comptez donc 10 de plus ou de moins ; pour 400 décès, 20.

<details><summary>Indice 1</summary>
<code>marge = z * np.sqrt(observes)</code>. Les bornes sont <code>observes - marge</code> et <code>observes + marge</code>,
chacune divisée par les décès attendus.
</details>
<details><summary>Indice 2</summary>
Avec très peu de décès, la borne basse devient négative, ce qui n'a pas de sens : <code>.clip(lower=0)</code> la ramène à 0.
Renvoyez un <code>pd.DataFrame</code> de trois colonnes : <code>rapport</code>, <code>bas</code>, <code>haut</code>.
</details>

### Trou 4 — `table_ajustee`
La même table, où chaque `qx` est multiplié par un coefficient. Deux précautions : une probabilité ne dépasse pas 1,
et la table d'origine doit rester intacte pour pouvoir comparer avant et après.

<details><summary>Indice</summary>
<code>table.assign(qx=...)</code> renvoie une copie avec la colonne remplacée ; <code>.clip(upper=1)</code> plafonne à 1.
</details>

### Trou 5 — `mesures_du_regime`
Quatre mesures tirées de `actuariat.py`, pour une table de mortalité donnée. Ouvrez ce fichier et lisez les docstrings de
`projeter`, `engagements`, `taux_prefinancement`, `premier_deficit` et `horizon_viabilite`.

<details><summary>Indice 1</summary>
Une seule projection : <code>projection = actuariat.projeter(structure, table, params, horizon=horizon)</code>.
Elle sert à <code>premier_deficit(projection)</code> et à <code>horizon_viabilite(projection)</code>.
</details>
<details><summary>Indice 2</summary>
<code>actuariat.engagements(structure, table, params)</code> renvoie un dictionnaire : la clé voulue est <code>"total_mdh"</code>.
Utilisez partout la table reçue en argument, pas celle du projet.
</details>

## Lancer l'ensemble

```
python -m vigie.mes_modeles.mortalite
```
La commande affiche le tableau par tranche d'âge, puis les quatre mesures du régime pour quatre coefficients :
1 (table inchangée), le rapport observé, et les deux bornes de son intervalle.

## Questions de clôture
1. Le registre contient 404 actes. Combien de décès comptez-vous finalement, et pourquoi pas 404 ? Qu'auriez-vous obtenu en gardant tous les pensionnés au dénominateur et tous les décès rattachés au numérateur ?
2. Pour quelles tranches d'âge l'intervalle ne contient-il pas 1 ? Vous regardez sept tranches avec un intervalle à 90 % : combien d'écarts de ce genre le seul hasard produit-il en moyenne ?
3. Pour l'ensemble des pensionnés, regardez la borne haute. Relancez avec `chaine_complete(z=Z_95)`. La conclusion change-t-elle ? Que vaut une conclusion qui dépend du niveau choisi ?
4. La tranche « 90 ans et plus » compte nettement moins de décès que prévu. Citez deux explications possibles : l'une tient à la table, l'autre aux données. Quels contrôles du projet regardent la seconde ? Que demanderiez-vous comme pièces ?
5. Soixante-dix actes ne sont rattachés à aucun pensionné, et le contrôle `RET-02` propose 25 rapprochements probables par le nom. Refaites le rapport d'ensemble en supposant ces 25 décès confirmés. Un rapprochement par le nom est une piste, pas une preuve : que dites-vous alors de l'écart à la table ?
6. Avec le coefficient observé, de combien les engagements augmentent-ils, en MDH et en pourcentage ? L'année d'épuisement des réserves bouge-t-elle ? Qu'est-ce qui la ferait bouger davantage ?
7. Le coefficient est mesuré sur des pensionnés de 60 ans et plus, puis appliqué à tous les âges, cotisants compris. Est-ce défendable ? Que faudrait-il observer pour faire mieux ?
8. Écrivez en trois lignes ce que vous mettriez dans un rapport : ce qui est mesuré, avec quelle précision, et ce que cela n'autorise pas à conclure.

## Pour aller plus loin (sans test)
Tout est du socle dans cette mission : il n'y a pas de niveau 2. Trois prolongements, au choix.
- **Un autre intervalle.** Tirez 2 000 nombres de décès avec `np.random.default_rng(0).poisson(observes, 2000)` et lisez les quantiles 5 % et 95 %. Comparez à l'approximation, pour l'ensemble puis pour une tranche qui compte peu de décès.
- **Hommes et femmes.** Refaites le tableau par sexe. Que devient la largeur des intervalles quand on coupe la population en deux ?
- **Un coefficient par tranche.** Ajustez la table tranche par tranche au lieu d'un coefficient unique. Les engagements changent-ils beaucoup ? Que vaut un coefficient calculé sur 26 décès ?

## Pour un usage réel
Ce qu'il faudrait : plusieurs années de décès, et non une seule ; la durée de présence exacte de chaque personne, entrées
et sorties comprises ; l'assurance que tous les décès sont connus ; des tables par sexe et par génération, établies par
des actuaires. Un an d'observation montre une sensibilité. Il ne justifie pas de changer une table.
