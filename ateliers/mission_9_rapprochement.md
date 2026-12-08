# Mission 9 — Rapprocher un registre de décès, et mesurer ce rapprochement

**Jour 2 · 100 minutes · fichier à compléter : `vigie/mes_modeles/rapprochement.py`**

**Question de contrôle.** Parmi les personnes à qui la caisse verse une pension, lesquelles figurent dans le registre
des décès ? Les deux fichiers n'ont aucun identifiant commun.

**La règle du projet, à garder en tête jusqu'au bout.** Un rapprochement par nom désigne une **piste à vérifier sur
pièce** (acte de décès, certificat de vie). Ce n'est **jamais une preuve**, quel que soit le score.

**Ce que vous avez.** Dans `donnees/apprentissage/`, trois tables fictives, à lire avec `charger("nom_de_la_table")` :

| Table | Contenu |
|---|---|
| `personnes_caisse` | 20 000 personnes : `id_personne`, `nom`, `prenom`, `sexe`, `date_naissance`, `commune` |
| `registre_etat_civil` | 3 000 actes de décès : `id_acte`, `nom`, `prenom`, `date_naissance`, `commune`, `date_deces` |
| `paires_etiquetees` | 3 600 paires (acte, personne) relues à la main : `meme_personne` vaut 1 pour 600 vraies paires, 0 pour 3 000 fausses |

Les actes sont recopiés à la main. On y trouve : un nom écrit autrement (QETTANI pour KETTANI, AYT pour AIT), une
particule ajoutée, oubliée ou collée (EL, AL, BEN), le nom et le prénom inversés, une faute de frappe, le jour et le
mois de naissance échangés, une année décalée d'un an, une date manquante, une autre commune.

Les paires relues sont un échantillon : des vraies, des fausses qui se ressemblent par le nom, des fausses qui se
ressemblent par la date.

**Ce que vous construisez.** La méthode complète, étape par étape, avec une mesure à chaque étape. Le contrôle `RET-02`
du projet fait la même chose en version simple : date de naissance exacte, une seule similarité, un seuil fixe de 0,85,
et aucune mesure de ce qu'il manque. La fiche `fiches/03_rapprochement_de_fichiers.md` résume le principe.

```
python -m pytest ateliers/tests/test_mission_9.py        rouge au départ, vert à la fin
python -m vigie.mes_modeles.rapprochement                enchaîne vos fonctions et écrit la liste des pistes
```

Les fonctions marquées « FOURNI » sont prêtes : lisez leur docstring, vous en aurez besoin. Chaque trou a son test,
et le test d'un trou ne dépend pas des trous précédents : si vous bloquez, passez au suivant.

Quatre mots pour toute la mission :

| Mot | Sens |
|---|---|
| paire | un acte et une personne mis face à face |
| blocage | le tri qui écarte, avant toute comparaison, les paires qui n'ont aucune chance |
| précision | parmi les paires retenues, la part des vraies. Le reste : des **fausses alertes** |
| rappel | parmi les vraies paires, la part des retenues. Le reste : des **décès manqués** |

## Partie A — préparer les paires (50 minutes)

### Trou 1 — `normaliser`
Deux écritures de la même personne doivent devenir identiques. Deux personnes différentes doivent rester distinctes.
La fonction `normaliser_nom` du projet retire les accents et la ponctuation ; ici, il faut aller plus loin, mais pas trop.

<details><summary>Indice 1</summary>
Six étapes, dans l'ordre de la docstring : majuscules sans accents, ne garder que les lettres, retirer les particules,
coller les mots, remplacer les lettres équivalentes, ne garder qu'une lettre quand elle est répétée.
</details>
<details><summary>Indice 2</summary>
<code>sans_accents(texte)</code> est fournie. <code>re.sub(r"[^A-Z]", " ", texte)</code> remplace par une espace tout ce
qui n'est pas une lettre ; <code>.split()</code> donne ensuite la liste des mots.
</details>
<details><summary>Indice 3</summary>
<code>"".join(mot for mot in mots if mot not in PARTICULES)</code> colle les mots qui ne sont pas des particules.
Une boucle sur <code>LETTRES_EQUIVALENTES.items()</code> avec <code>.replace(lettre, remplacante)</code> fait les remplacements.
<code>re.sub(r"(.)\1+", r"\1", texte)</code> ne garde qu'une lettre quand elle est répétée.
</details>

**À discuter.** Retirer toutes les voyelles rendrait identiques encore plus de vraies paires. Pourquoi le test le refuse-t-il ?

### Trou 2 — `blocage`
Comparer 3 000 actes à 20 000 personnes ferait 60 millions de paires. Le blocage n'en garde que quelques milliers.
Mais une vraie paire qu'il écarte est perdue pour toute la suite : il faut donc **mesurer** ce qu'il garde. La fonction
fournie `rappel_du_blocage` donne la part des vraies paires relues que votre blocage a gardées ; le test s'en sert.

`RET-02` exige la même date de naissance. Ici, on tolère deux erreurs de copie (tolérance pédagogique) : l'année
décalée d'un an, le jour et le mois échangés.

<details><summary>Indice 1</summary>
Deux jointures, puis on les met bout à bout. La première : même jour et même mois, et l'on ne garde que les années
voisines. La seconde : même année, le jour de l'un égal au mois de l'autre et inversement.
</details>
<details><summary>Indice 2</summary>
<code>elements_de_date(actes, "id_acte")</code> donne les colonnes <code>jour</code>, <code>mois</code>, <code>annee</code>.
<code>a.merge(p, on=["jour", "mois"], suffixes=("", "_personne"), validate="many_to_many")</code> garde les deux années
sous les noms <code>annee</code> et <code>annee_personne</code>.
</details>
<details><summary>Indice 3</summary>
Seconde jointure : <code>left_on=["annee", "jour", "mois"], right_on=["annee", "mois", "jour"]</code>.
Puis <code>pd.concat([...])[["id_acte", "id_personne"]].drop_duplicates()</code> : une paire peut répondre aux deux règles.
</details>

**À discuter.** Essayez `rappel_du_blocage(blocage(actes, personnes, ecart_annees=0), paires_etiquetees)` : que coûte le refus de
toute erreur sur l'année ? Et que coûterait, en nombre de paires, une tolérance de deux ans ?

### Trou 3 — `comparer`
Trois similarités séparées : le nom, le prénom, la date de naissance. Une seule similarité sur « nom + prénom » ne dit
pas si c'est le nom ou le prénom qui diffère, et ignore la date. Attention : certains actes inversent le nom et le prénom.

<details><summary>Indice 1</summary>
Calculez les similarités dans les deux sens : à l'endroit (nom avec nom, prénom avec prénom) et à l'envers (prénom de
l'acte avec nom de la personne, nom de l'acte avec prénom de la personne). Gardez le sens dont la somme est la plus forte.
</details>
<details><summary>Indice 2</summary>
<code>similarite(paires.nom_acte, paires.nom)</code> compare deux colonnes ligne à ligne.
<code>a_l_envers = (nom_envers + prenom_envers) > (nom + prenom)</code>, puis <code>nom_envers.where(a_l_envers, nom)</code>
prend la valeur à l'envers là où la condition est vraie, et la valeur à l'endroit ailleurs.
</details>
<details><summary>Indice 3</summary>
<code>similarite_dates(paires.date_naissance_acte, paires.date_naissance).fillna(SIMILARITE_DATE_INCONNUE)</code>.
Rangez les trois colonnes dans <code>pd.DataFrame({...}, index=paires.index)</code>.
</details>

## Partie B — mesurer, apprendre, décider (50 minutes)

### Trou 4 — `precision_rappel`
On retient les paires dont le score atteint le seuil. Deux questions, deux chiffres : parmi les retenues, combien
sont vraies ? Parmi les vraies, combien sont retenues ?

<details><summary>Indice 1</summary>
<code>retenues = scores >= seuil</code> et <code>vraies = verite == 1</code> sont deux colonnes de vrai ou faux.
</details>
<details><summary>Indice 2</summary>
La moyenne d'une colonne de vrai ou faux est une proportion. <code>vraies[retenues].mean()</code> : la part des vraies
parmi les retenues. L'autre chiffre s'écrit en échangeant les deux noms.
</details>

### Trou 5 — `decouper_par_personne` (5a), puis `apprendre_les_poids` (5b)
Votre premier modèle. Il fait une somme des trois similarités, chacune multipliée par un poids, et il règle lui-même
ces poids pour séparer au mieux les vraies paires des fausses : c'est une **régression logistique**.

Pour savoir ce qu'il vaut, on le juge sur des personnes qu'il n'a jamais vues. Une même personne figure dans plusieurs
paires : si l'on tire les paires au hasard, elle se retrouve des deux côtés, et le modèle est jugé sur ce qu'il connaît déjà.

<details><summary>Indice 1 — le découpage</summary>
Tirez des <strong>personnes</strong>, pas des paires :
<code>pd.Series(paires.id_personne.unique()).sample(frac=part_jugement, random_state=graine)</code>.
<code>paires.id_personne.isin(...)</code> dit ensuite quelles paires vont au jugement.
</details>
<details><summary>Indice 2 — le découpage</summary>
Une paire qui n'est pas au jugement, mais dont l'acte y figure (<code>paires.id_acte.isin(paires.id_acte[jugement])</code>),
est écartée. <code>np.select([jugement, ecartee], ["jugement", "écartée"], "apprentissage")</code> donne les trois valeurs :
rangez-les dans <code>pd.Series(..., index=paires.index)</code>.
</details>
<details><summary>Indice 3 — le modèle</summary>
<code>modele = LogisticRegression().fit(similarites, verite)</code>. Les poids :
<code>pd.Series(modele.coef_[0], index=similarites.columns)</code>. Ajoutez-y <code>poids["constante"] = modele.intercept_[0]</code>.
</details>

**À discuter.** Combien de paires avez-vous écartées ? Que perd-on, et que gagne-t-on, à les écarter ?

### Trou 6 — `choisir_seuil`
Le seuil ne vaut ni 0,85 ni 0,5. Il dépend de ce que coûte chaque erreur : une fausse alerte fait perdre une
vérification ; un décès manqué laisse courir une pension. Les deux coûts par défaut (1 et 20) sont pédagogiques.

<details><summary>Indice 1</summary>
Essayez chaque score observé comme seuil (<code>np.unique(scores)</code>) et calculez le coût total de chacun.
</details>
<details><summary>Indice 2</summary>
Pour un seuil : <code>retenues = scores >= seuil</code>. Fausses alertes : <code>(retenues & (verite == 0)).sum()</code>.
Décès manqués : <code>(~retenues & (verite == 1)).sum()</code>.
</details>
<details><summary>Indice 3</summary>
Rangez les coûts dans un dictionnaire <code>couts[float(seuil)] = ...</code>, puis <code>min(couts, key=couts.get)</code>
rend le seuil du coût le plus bas.
</details>

## Lancer l'ensemble

```
python -m vigie.mes_modeles.rapprochement
```
La commande bloque, compare, apprend les poids sur les paires d'apprentissage, y choisit le seuil, puis mesure le
résultat sur les paires de jugement. Puis elle note toutes les paires candidates du blocage et écrit
`resultats/pistes_mission_9.csv` : une ligne par piste, avec son score et ce que les relecteurs en avaient dit.

## Questions de clôture
1. Combien de paires le blocage garde-t-il, au lieu de 60 millions ? Quelle part des vraies paires garde-t-il ? Regardez les vraies paires qu'il perd : qu'ont-elles en commun ? Que proposeriez-vous pour elles ?
2. Au seuil choisi, sur les paires de jugement : combien de décès manque-t-on ? Combien de fausses alertes ? Ajoutez les vraies paires perdues avant même le score : quel est le vrai nombre de décès manqués ?
3. Que change un coût ? Dans un terminal Python, après `from vigie.mes_modeles.rapprochement import chaine_complete`, comparez `chaine_complete(cout_faux_negatif=1)` et `chaine_complete(cout_faux_negatif=20)` : seuil, décès manqués, fausses alertes. Qui, dans le service, doit fixer ces deux coûts ?
4. Ouvrez `resultats/pistes_mission_9.csv` et regardez dix pistes de score maximal que les relecteurs avaient écartées (colonne `relecture`). Qu'est-ce qui les distingue d'une vraie paire ? Que faudrait-il pour trancher ?
5. La commande dit combien de pistes les relecteurs avaient confirmées, écartées, ou jamais relues. Entre quelles bornes se situe la précision de votre liste ? Pourquoi la précision mesurée sur les paires relues ne s'applique-t-elle pas telle quelle à la liste ?
6. La commande compare le classement du score appris à celui de la simple somme des trois similarités, sur les paires de jugement. Lequel classe le mieux ? Qu'apporte le modèle appris, et que n'apporte-t-il pas ?
7. Écrivez en trois lignes ce que vous mettriez dans un rapport pour décrire cette liste, sans la survendre.

## Niveau 2
`python -m pytest ateliers/tests/test_mission_9_niveau2.py`

- **Trou 7 — `appliquer_au_projet`** (testé) : appliquez la méthode aux actes du projet qui n'ont pas d'identifiant
  (table `registre_deces_fictif`, lignes où `id_pensionne` est vide), face aux pensions en paiement. La fonction
  fournie `rapprocher` fait le travail : il reste à lui donner les bonnes lignes et les bons noms de colonnes.
  ```python
  from vigie import JeuDeDonnees
  from vigie.domaines import DOMAINES
  from vigie.mes_modeles.rapprochement import appliquer_au_projet
  domaine = DOMAINES["prevoyance"]
  jeu = JeuDeDonnees.charger(f"donnees/{domaine.dossier}", domaine.contrat)
  print(appliquer_au_projet(jeu))
  ```
- **Lire les poids** (ouvert) : la commande affiche les poids appris. Lequel est le plus fort ? Sont-ils très
  différents les uns des autres ? Rapprochez votre réponse de la question 6.
- **Comparer à `RET-02`** (ouvert) : `python -m vigie lancer prevoyance` écrit la liste de `RET-02`. Comparez-la à la
  vôtre. Sont-elles différentes ? Sur quel genre d'acte le seraient-elles ? Que savez-vous de votre liste que
  `RET-02` ne dit pas de la sienne ?

## Extension
- Le blocage perd encore quelques vraies paires (question 1). Ajoutez pour elles un second blocage, sur le nom
  normalisé, et mesurez de nouveau le rappel et le nombre de paires.
- Ajoutez une quatrième similarité : la commune. Départage-t-elle deux homonymes nés le même jour ? Mesurez-le sur les
  paires de jugement, pas à l'œil.

## Pour un usage réel
Ce qu'il faudrait : un identifiant commun chaque fois qu'il existe, car aucun rapprochement par nom ne le vaut ; un
échantillon de paires relues à la main, tiré parmi les paires que le blocage produit, et relu par deux
personnes ; deux coûts fixés par le métier, pas par l'analyste ; la liste des noms et des particules du fichier réel.
Et toujours : une piste se vérifie sur pièce avant toute décision ; elle n'est jamais une preuve.
