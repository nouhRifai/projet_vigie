# Mission 10 — Construire un score de risque, sans se tromper soi-même

**Jour 3 · 110 minutes · fichier à compléter : `vigie/mes_modeles/score.py`**

**Question de contrôle.** L'équipe peut vérifier 300 dossiers maladie par mois. Lesquels choisir ?

**Ce que vous avez.** Dans `donnees/apprentissage/` : 300 000 dossiers (`dossiers_grand`) et le résultat de 56 000
audits passés (`audits_grand`), dont 50 000 tirés au hasard. Un audit dit si le dossier était irrégulier.

**Ce que vous construisez.** Un score entre 0 et 1 pour chaque dossier. Il ordonne une file d'attente ; il ne prouve
rien et ne décide rien. La classe `ScoreRisque` du projet fait la même chose en version simple : ici, c'est vous qui
prenez les décisions.

```
python -m pytest ateliers/tests/test_mission_10.py        rouge au départ, vert à la fin
python -m vigie.mes_modeles.score                         enchaîne vos fonctions et écrit la file
```

Les fonctions marquées « FOURNI » sont prêtes : lisez leur docstring, vous en aurez besoin. Chaque trou a son test,
et le test d'un trou ne dépend pas des trous précédents : si vous bloquez, passez au suivant.

## Les pistes du métier

Les auditeurs disent retrouver souvent quatre situations :
1. un adhérent qui enchaîne beaucoup d'actes en peu de temps ;
2. le même adhérent qui revient sans cesse chez le même prestataire ;
3. un prestataire installé depuis peu qui facture cher ;
4. des montants juste en dessous du seuil d'accord préalable (5 000 DH, seuil pédagogique).

Aucune de ces situations n'est une preuve. Ce sont des pistes pour construire des variables.

## Partie A — préparer (55 minutes)

### Trou 1 — `variables_du_passe`
Trois variables qui décrivent le dossier dans son contexte, calculées avec le **seul passé**.
Le jour où l'on choisit les dossiers à auditer, les dossiers suivants n'existent pas encore.

<details><summary>Indice 1</summary>
La fonction fournie <code>nombre_avant(dossiers, cles, jours)</code> compte les dossiers antérieurs d'un même groupe.
Lisez son exemple.
</details>
<details><summary>Indice 2</summary>
Pour l'ancienneté du prestataire, il faut la date de son premier acte, répétée sur chacune de ses lignes :
<code>groupby("id_prestataire").date_soins.transform("min")</code>.
</details>
<details><summary>Indice 3</summary>
Créez un tableau vide avec <code>pd.DataFrame(index=dossiers.index)</code>, ajoutez-y les trois colonnes, renvoyez-le.
La différence de deux dates se convertit en jours avec <code>.dt.days</code>.
</details>

### Trou 2 — `decouper_en_trois`
Trois jeux, dans l'ordre du temps.

| Jeu | Rôle | Période |
|---|---|---|
| entraînement | le modèle apprend | avant le 1er janvier 2025 |
| validation | **vous choisissez** : réglages, variables, seuil | du 1er janvier au 30 septembre 2025 |
| test | **vous jugez**, une seule fois, à la fin | à partir du 1er octobre 2025 |

<details><summary>Indice 1</summary>
<code>np.select([condition_1, condition_2], [valeur_1, valeur_2], valeur_par_defaut)</code> teste les conditions dans l'ordre.
</details>
<details><summary>Indice 2</summary>
Comparez les dates à <code>pd.Timestamp(fin_entrainement)</code>. Renvoyez une <code>pd.Series</code> qui a le même index que <code>dates</code>.
</details>

### Trou 3 — `score_des_regles`
Avant tout modèle, la ligne de base : les contrôles MUT-04, MUT-05 et MUT-06 que le projet possède déjà.
Un modèle qui ne fait pas mieux qu'eux n'apporte rien.

<details><summary>Indice 1</summary>
<code>dossiers.index.isin(...)</code> dit, pour chaque dossier, s'il figure dans une liste d'identifiants.
</details>
<details><summary>Indice 2</summary>
Deux conditions, dans cet ordre : dossier signalé (1,0), puis prestataire signalé (0,5). Sinon 0.
</details>

### Trou 4 — `auc_par_variable` puis `ecarter_les_fuites`
Une des variables candidates est trop belle pour être vraie. Trouvez-la avec une mesure, pas à l'œil.

<details><summary>Indice 1</summary>
<code>roc_auc_score(y, colonne)</code> vaut 0,5 pour une variable sans intérêt et 1 pour une variable qui sépare parfaitement.
En dessous de 0,5, la variable sépare « à l'envers » : gardez <code>1 - auc</code>.
</details>
<details><summary>Indice 2</summary>
<code>variables.select_dtypes("number")</code> ne garde que les colonnes numériques ; <code>.apply(fonction)</code> applique une fonction à chaque colonne.
</details>
<details><summary>Indice 3</summary>
Pour <code>ecarter_les_fuites</code> : calculez les AUC, repérez celles qui dépassent le seuil, renvoyez la liste des autres colonnes.
</details>

**À discuter.** D'où vient cette variable ? Quelle valeur aurait-elle pour un dossier qui n'a pas encore été audité ?

## Partie B — apprendre, régler, mesurer (55 minutes)

### Trou 5 — `regler`
Pour chaque réglage de la grille : entraîner sur l'entraînement, mesurer sur la validation. Le test ne sert pas ici.

<details><summary>Indice 1</summary>
Trois lignes par réglage : <code>m = modele(graine, **reglage).fit(X, y)</code>, puis
<code>m.predict_proba(X_validation)[:, 1]</code>, puis <code>average_precision_score(y_validation, score)</code>.
</details>
<details><summary>Indice 2</summary>
<code>jeux.reindex(etiquettes.index)</code> donne le jeu de chaque dossier audité. Filtrez les étiquettes de l'entraînement
et celles de la validation ; <code>variables.loc[etiquettes_filtrees.index]</code> donne les lignes correspondantes.
</details>
<details><summary>Indice 3</summary>
Rangez chaque résultat dans une liste de dictionnaires : <code>{**reglage, "precision_moyenne_validation": valeur}</code>,
puis <code>pd.DataFrame(liste).sort_values(..., ascending=False).reset_index(drop=True)</code>.
</details>

### Trou 6 — `precision_au_rang`
Parmi les 300 dossiers les mieux classés, combien sont irréguliers ? Et ce chiffre tiendrait-il sur d'autres dossiers ?

<details><summary>Indice 1</summary>
<code>s.nlargest(k).index</code> donne les k dossiers les mieux classés ; la moyenne de leurs étiquettes est la précision.
</details>
<details><summary>Indice 2</summary>
<code>rng = np.random.default_rng(graine)</code>, puis <code>rng.choice(index, len(index))</code> tire des dossiers avec remise.
Refaites le calcul sur chaque tirage ; <code>np.quantile(liste, 0.05)</code> et <code>0.95</code> donnent l'intervalle.
</details>

### Trou 7 — `seuil_par_capacite`
Le seuil ne vaut pas 0,5 : il vient de ce que l'équipe peut vérifier.

<details><summary>Indice</summary>
Triez les scores du plus grand au plus petit ; le seuil est le score du rang <code>capacite</code>
(<code>.iloc[capacite - 1]</code>). Attention s'il y a moins de dossiers que la capacité.
</details>

### Votre test (livrable du jour)
Écrivez un test de votre cru dans `ateliers/mes_tests/test_mon_score.py`, sur le gabarit du jour : un petit tableau
écrit à la main, un résultat que vous savez calculer, une affirmation.

## Lancer l'ensemble

```
python -m vigie.mes_modeles.score
```
La commande compare les règles seules, votre modèle, et votre modèle réentraîné avec la validation. Elle écrit
`resultats/priorisation_mission_10.csv` et `resultats/fiche_modele_mission_10.json`.

## Questions de clôture
1. Quel est le taux d'irréguliers dans les audits tirés au hasard ? Dans les audits ciblés ? Pourquoi n'évalue-t-on pas le modèle sur les audits ciblés ?
2. Sur le test, que trouvent les règles seules ? Votre modèle ? Sur quels dossiers les règles restent-elles indispensables ?
3. Le modèle réentraîné avec la validation fait nettement mieux sur le test. Qu'a-t-il vu que le premier n'avait pas vu ? Qu'en concluez-vous sur la fréquence de réentraînement ?
4. Le contrôle MUT-06 signale un prestataire. Depuis quand existe-t-il ? Votre modèle pouvait-il le connaître ?
5. Refaites l'entraînement avec un dixième des audits (`etiquettes.sample(frac=0.1, random_state=0)`). Lesquelles de vos conclusions tiennent encore ?
6. Écrivez en trois lignes ce que vous mettriez dans un rapport pour décrire l'usage de ce score, sans le survendre.

## Niveau 2
`python -m pytest ateliers/tests/test_mission_10_niveau2.py`

- **Trou 8 — `marge_sous_seuil`** : la quatrième piste du métier. Relancez la chaîne : le score s'améliore-t-il ?
- **Trou 9 — `importance`** : quelles sont les trois variables qui comptent le plus ? L'une d'elles reproduit-elle une règle déjà programmée ?
- **Trou 10 — `fiabilite`** : un score de 0,8 correspond-il à 80 % d'irréguliers ?

## Extension
Aucun audit passé n'existe : c'est le cas le plus fréquent. Essayez `sklearn.ensemble.IsolationForest` sur vos
variables, sans aucune étiquette, et comparez sa liste des 300 dossiers les plus atypiques à celle de votre score.

## Pour un usage réel
Ce qu'il faudrait : des résultats de vérifications passées, dont une partie tirée au hasard ; la date à laquelle
chaque information a été connue ; une capacité d'audit réelle. Et toujours : la décision reste à l'agent.
