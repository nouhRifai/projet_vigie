# Mission 1 — MUT-08 : dossier déposé trop longtemps après les soins

**Question de contrôle.** La mutuelle rembourse-t-elle des dossiers déposés hors délai ?

**Règle (pédagogique).** Un dossier **remboursé** est en anomalie si plus de 90 jours séparent la date des soins de la date de dépôt. Le délai est un paramètre, `delai_max_j`.

**Table.** `dossiers_maladie`. **Domaine.** `prevoyance.mutuelles`. **Gravité.** moyenne.

**À renvoyer.** Les dossiers en anomalie, avec au moins `id_dossier`, les deux dates, le délai et le montant remboursé.
`detail` donne le délai en jours. `enjeu` : la somme des montants remboursés.

**Vérifier.** `python -m pytest ateliers/tests/test_mission_1.py` — 192 dossiers avec le seuil de 90 jours.

## Niveau 2 — 192 sur combien, et chez qui ?

```
python -m pytest ateliers/tests/test_mission_1_niveau2.py
```

« 192 anomalies » ne dit pas tout. Sur combien de dossiers le contrôle a-t-il pu se prononcer ? Et les 192 sont-ils
répartis comme les dossiers, ou concentrés chez quelques mutuelles ?

Vous écrivez deux **fonctions** dans `mes_controles.py`, sous votre contrôle. Ce ne sont pas des contrôles : pas de
classe, pas de décorateur. Elles reçoivent la table des dossiers : `jeu["dossiers_maladie"]`.

### `bilan_des_dates`

```python
def bilan_des_dates(dossiers: pd.DataFrame) -> dict:
```

Un dossier sans date de soins ou sans date de dépôt n'a pas de délai. Un dossier déposé **avant** les soins a un délai
négatif. Dans les deux cas, MUT-08 ne le signale pas : il ne dit pas « conforme », il ne dit rien. Le bilan compte ces
dossiers, pour que le lecteur sache ce que « 192 » recouvre.

La fonction ne regarde que les dossiers **remboursés**, comme le contrôle. Elle renvoie un dictionnaire de quatre nombres entiers :

| Clé | Ce qu'elle compte |
|---|---|
| `rembourses` | les dossiers remboursés |
| `date_manquante` | ceux où il manque la date des soins, la date de dépôt, ou les deux |
| `depot_avant_soins` | ceux dont la date de dépôt est antérieure à la date des soins |
| `evaluables` | tous les autres : ceux sur lesquels MUT-08 se prononce vraiment |

Chaque dossier remboursé est compté **une seule fois** : `evaluables + date_manquante + depot_avant_soins == rembourses`.

<details><summary>Indice 1</summary>
Posez-vous la question dossier par dossier : dans quelle case tombe un dossier où les <b>deux</b> dates manquent ?
Dans une seule. Compter les dates manquantes colonne par colonne, puis additionner, le compterait deux fois.
</details>
<details><summary>Indice 2</summary>
<code>d.date_soins.isna()</code> vaut vrai là où la date manque. Le signe <code>|</code> veut dire « ou » entre deux
conditions, <code>&</code> veut dire « et », <code>~</code> veut dire « non ». <code>condition.sum()</code> compte les vrais.
</details>
<details><summary>Indice 3</summary>
Quatre lignes : filtrer les remboursés ; une condition « date manquante » ; une condition « dépôt avant soins » ;
puis <code>return {"rembourses": len(d), "evaluables": int(...), ...}</code>. Une comparaison avec une date manquante
est toujours fausse : un dossier sans date ne peut pas tomber dans « dépôt avant soins ».
</details>

### `taux_par_mutuelle`

```python
def taux_par_mutuelle(dossiers: pd.DataFrame, delai_max_j: int = 90) -> pd.DataFrame:
```

Une ligne par mutuelle, **du taux le plus fort au plus faible**, avec ces colonnes :

| Colonne | Contenu |
|---|---|
| `code_mutuelle` | la mutuelle |
| `nb_rembourses` | le nombre de ses dossiers remboursés |
| `nb_tardifs` | parmi eux, ceux déposés plus de `delai_max_j` jours après les soins |
| `taux_tardifs_pct` | `100 * nb_tardifs / nb_rembourses` |
| `ecart_mediane_pts` | son taux, moins la **médiane** des taux des mutuelles (en points) |

Le délai de 90 jours est pédagogique.

<details><summary>Indice 1</summary>
Un taux, c'est un numérateur et un dénominateur qui parlent des <b>mêmes</b> dossiers. MUT-08 ne regarde que les
dossiers remboursés : le dénominateur aussi. Une mutuelle qui a beaucoup de dossiers en cours aurait sinon un taux flatteur.
</details>
<details><summary>Indice 2</summary>
Créez une colonne vrai / faux <code>tardif</code>, puis
<code>groupby("code_mutuelle").tardif.agg(nb_rembourses="size", nb_tardifs="sum")</code> :
la somme d'une colonne vrai / faux compte les vrais.
</details>
<details><summary>Indice 3</summary>
<code>.reset_index()</code> remet <code>code_mutuelle</code> en colonne. La médiane des taux :
<code>t.taux_tardifs_pct.median()</code>, une seule valeur, à soustraire à toute la colonne. Terminez par
<code>sort_values("taux_tardifs_pct", ascending=False)</code>.
</details>

## Questions à discuter

1. Quelle mutuelle concentre le plus de dépôts tardifs, rapporté à son nombre de dossiers ? Est-ce celle qui en a le
   plus grand nombre ?
2. Les écarts entre mutuelles se comptent en dixièmes de point. Suffisent-ils à orienter un contrôle sur place ?
   Que regarderiez-vous d'autre avant de conclure ?
3. Sur les données du projet, le bilan des dates ne trouve aucun dossier écarté. Pourquoi l'écrire quand même dans le
   rapport ? Que penseriez-vous d'un contrôle qui annonce « 192 anomalies » sur un fichier où 5 000 dates manquent ?
4. Pourquoi comparer chaque mutuelle à la médiane des mutuelles, plutôt qu'à leur moyenne ?
