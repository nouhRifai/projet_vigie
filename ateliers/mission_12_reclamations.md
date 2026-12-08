# Mission 12 — Réclamations : ce que la statistique ne lit pas

**Jour 4 · 110 minutes · fichier à compléter : `vigie/mes_modeles/textes.py` · cahier : `gpu/mission_12_textes.ipynb` (Colab)**

**Question de contrôle.** Des milliers de réclamations arrivent en texte libre. Peut-on les orienter automatiquement
vers la bonne catégorie, y compris quand l'assuré s'exprime d'une façon qu'on n'a jamais lue ?

**Ce que vous avez.** `reclamations_longues` : plus de 12 000 réclamations **fictives**, classées en sept catégories.
Chaque réclamation porte l'identifiant de sa formulation d'origine (`id_formulation`) : une douzaine de réclamations
partagent la même tournure, avec d'autres chiffres, d'autres formules de politesse et un autre registre.

**Ce que vous construisez.** Quatre approches, comparées sur les mêmes réclamations :

| Approche | Ce qu'elle fait | Où |
|---|---|---|
| Mots-clés | cherche des mots choisis à la main | fourni |
| TF-IDF | compte les mots, les pondère, apprend leur poids | trou 2 |
| Transformeur ajusté | part d'un modèle qui connaît déjà le français, et l'ajuste sur nos catégories | trous 3 et 4 |
| Modèle de langage par API | on lui décrit les catégories, sans exemple | niveau 2 |

**Où travailler.** Les trous 1, 2, 5 et 6 se font sur votre poste ou dans Colab. Les trous 3 et 4 ont besoin de
PyTorch : faites-les dans Colab, en suivant le cahier. Vous écrivez toujours dans `textes.py` (dans Colab, un
double-clic sur le fichier ouvre l'éditeur), et vous lancez les tests :

```
python -m pytest ateliers/tests/test_mission_12.py          dans Colab : la même commande précédée d'un « ! »
```

**Règle.** Ces réclamations sont fictives. Colab et le site d'où vient le modèle sont des services externes : on n'y
envoie jamais un texte réel. Pour de vraies réclamations, il faut un modèle hébergé en interne.

## Partie A — découper, et poser les lignes de base (40 minutes)

### Trou 1 — `decouper_par_formulation`
Si la même tournure se trouve dans l'entraînement et dans le test, le modèle récite. On veut savoir s'il comprend.
Toutes les réclamations d'une même formulation vont donc dans le même jeu.

<details><summary>Indice 1</summary>
On ne découpe pas les lignes : on découpe la liste des formulations distinctes
(<code>rec.id_formulation.unique()</code>), puis on reporte sur les lignes.
</details>
<details><summary>Indice 2</summary>
<code>np.random.default_rng(graine).permutation(liste)</code> mélange la liste. Triez-la d'abord
(<code>np.sort</code>) pour que le résultat ne dépende pas de l'ordre des lignes. Les premières vont à
l'entraînement, les suivantes à la validation, le reste au test.
</details>
<details><summary>Indice 3</summary>
Fabriquez une <code>pd.Series</code> dont l'index est la formulation et la valeur le nom du jeu, puis
<code>rec.id_formulation.map(cette_serie)</code>.
</details>

### Trou 2 — `entrainer_tfidf`
La ligne de base. Tout réseau doit lui être comparé : s'il ne fait pas mieux, il ne vaut pas son coût.

<details><summary>Indice</summary>
<code>make_pipeline(TfidfVectorizer(...), LogisticRegression(...)).fit(textes, categories)</code>. Les réglages sont
dans la docstring.
</details>

**À mesurer tout de suite** (cellule du cahier) : l'exactitude des mots-clés et du TF-IDF sur la validation.
Puis refaites la mesure avec un découpage **au hasard, ligne par ligne**. Notez les deux chiffres : lequel dit la vérité ?

## Partie B — ajuster un transformeur (70 minutes, dans Colab)

Un transformeur pré-entraîné a déjà lu d'immenses volumes de français. Il ne sait rien de nos catégories, mais il sait
que « on ne m'a rien refusé » ne veut pas dire « refus ». L'ajuster, c'est continuer son entraînement quelques
minutes sur nos réclamations.

### Trou 3 — `JeuDeTextes`
PyTorch lit les exemples un par un. Il lui faut un objet qui sait combien il y en a et qui sait donner le numéro i.

<details><summary>Indice 1</summary>
Le découpeur s'appelle comme une fonction : <code>jetons(list(textes), truncation=True, max_length=longueur_max,
padding="max_length", return_tensors="pt")</code>. Il renvoie un dictionnaire avec <code>input_ids</code> et <code>attention_mask</code>.
</details>
<details><summary>Indice 2</summary>
Le réseau veut des numéros, pas des noms : la catégorie devient sa position dans la liste <code>CATEGORIES</code>
(<code>CATEGORIES.index(c)</code>), le tout dans un <code>torch.tensor([...])</code>.
</details>
<details><summary>Indice 3</summary>
<code>__getitem__</code> renvoie un dictionnaire : la ligne <code>i</code> de <code>input_ids</code>, celle de
<code>attention_mask</code>, et <code>self.y[i]</code> sous la clé <code>"labels"</code>.
</details>

### Trou 4 — `une_epoque`
C'est la boucle de la mission 11. Seul le réseau a changé : il a cent millions de poids au lieu de quelques milliers.

<details><summary>Indice 1</summary>
Quatre gestes par lot, toujours dans cet ordre : <code>optimiseur.zero_grad()</code>, calculer la perte,
<code>perte.backward()</code>, <code>optimiseur.step()</code>.
</details>
<details><summary>Indice 2</summary>
La perte se lit sur la sortie du modèle : <code>modele(input_ids=..., attention_mask=..., labels=...).loss</code>.
Chaque tenseur du lot est envoyé sur la carte graphique par <code>.to(cible)</code>.
</details>
<details><summary>Indice 3</summary>
Commencez par <code>modele.train()</code>. Gardez <code>perte.item()</code> (la perte sous forme de nombre) dans une liste et renvoyez sa moyenne.
</details>

Puis, dans le cahier : `ajuster(...)` (fourni) enchaîne vos époques et s'arrête quand la validation ne progresse plus.
Deux époques suffisent. **Le jeu de test n'est lu qu'ensuite, une seule fois.**

### Trou 5 — `courbe_tfidf`
Combien de réclamations classées à la main faut-il ? On entraîne sur 250, 500, 1 000… exemples et on regarde.

<details><summary>Indice</summary>
Une boucle sur les tailles : <code>entrainement.sample(taille, random_state=graine)</code>, votre
<code>entrainer_tfidf</code>, puis <code>exactitude(...)</code> sur la validation. Une ligne par taille dans un tableau.
</details>

Entraîner six fois un transformeur ne tient pas dans la séance : sa courbe est fournie
(`ateliers/tests/reference/mission_12_courbe.csv`). Le cahier trace les deux courbes et y place votre point.

### Trou 6 — `confusion`
Une exactitude ne dit pas **quoi** est confondu avec quoi.

<details><summary>Indice</summary>
<code>pd.crosstab(vrai, predit, rownames=["vraie"], colnames=["prédite"])</code>. Passez par
<code>pd.Series(np.asarray(...))</code> pour que les deux séries s'alignent par position.
</details>

Puis lisez dix erreurs du transformeur, une par une. Lesquelles un agent aurait-il faites aussi ?

## Questions de clôture
1. Sur des formulations jamais vues, que valent les mots-clés, le TF-IDF, le transformeur ? Et avec un découpage au hasard ? Pourquoi cet écart ?
2. Quelle catégorie est la moins bien reconnue par chaque approche ? Quelles paires de catégories se confondent ?
3. À partir de combien d'exemples le TF-IDF dépasse-t-il les mots-clés ? Et le transformeur, le TF-IDF ?
4. Le TF-IDF a lu toutes les réclamations d'entraînement, comme le transformeur. Qu'est-ce que le transformeur sait de plus, et d'où le tient-il ?
5. Que faudrait-il pour traiter de vraies réclamations ? Qui relirait quoi ?
6. Un transformeur à 90 % se trompe une fois sur dix. Dans quel usage est-ce acceptable ? Dans lequel non ?

## Niveau 2
`python -m pytest ateliers/tests/test_mission_12_niveau2.py`

- **Trou 7 — `exactitude_par`** (testé) : l'exactitude par niveau de difficulté (`difficulte`) puis par registre. Où chaque approche échoue-t-elle : sur les négations ? les sous-entendus ?
- **Modèle de langage par API** (ouvert) : si un point d'accès est disponible, `python -m vigie tester-llm`, puis classez 50 réclamations du test avec `ClassifieurLLM` (`vigie/modeles/client_llm.py`). Il n'a vu aucun exemple : que vaut-il ? Combien de temps par réclamation ? Pourquoi `classer()` refuse-t-il de fonctionner sans `donnees_fictives=True` ?

## Extension
Un quart des réclamations ont deux motifs (`motif_secondaire`). Mesurez l'exactitude de chaque approche sur ces
réclamations-là. Laquelle retrouve le motif principal ?

## Sans carte graphique
Si Colab est indisponible : faites les trous 1, 2, 5 et 6 sur votre poste, et travaillez les questions avec les
prédictions pré-calculées du transformeur (`ateliers/tests/reference/mission_12_predictions_test.csv.gz`).

## Pour un usage réel
Trier et orienter des réclamations ou des courriers, repérer les urgences, suivre les motifs par organisme.
Il faut : des textes déjà classés par des agents, un modèle hébergé en interne, et une relecture humaine de tout ce
que le modèle classe avec peu d'assurance. Le modèle oriente ; l'agent instruit.
