# Mission 11 — Un premier réseau de neurones : le défaut de versement des employeurs

**Jour 4 · 60 minutes · fichier à compléter : `vigie/mes_modeles/reseau.py` · cahier : `gpu/mission_11_reseau.ipynb` (Colab)**

**Question de contrôle.** Quels employeurs vont cesser de verser leurs cotisations dans les six mois qui viennent ?
Si on le sait à l'avance, on peut les appeler avant que la dette ne s'installe.

**Ce que vous avez.** Dans `donnees/apprentissage/`, la table `cotisations_mensuelles` : 5 000 employeurs suivis
pendant 72 mois, d'octobre 2020 à septembre 2026. Une ligne par employeur et par mois : secteur, effectif,
cotisations dues, cotisations versées, retard en jours. Données fictives.

**La définition du défaut (pédagogique).** Un employeur est en défaut quand il verse moins de la moitié de ce qu'il
doit pendant trois mois de suite. Un employeur sur cinq environ fait défaut au moins une fois en six ans.

**Ce que vous construisez.** Un réseau de neurones qui regarde les 12 derniers mois d'un employeur et donne un score
entre 0 et 1 : le risque que son défaut commence dans les 6 mois suivants. Ce score ordonne une liste d'employeurs à
contacter. Il ne prouve rien et ne décide rien.

**Pourquoi cette mission passe avant celle des textes.** Dans la mission 12, vous ajusterez un gros modèle de langue :
cent millions de poids, plusieurs minutes par époque. Sa boucle d'entraînement est la même que celle d'aujourd'hui.
Ici elle tient en quatre lignes et tourne en quelques secondes : on la regarde d'abord à cette taille.

**Où travailler.** PyTorch n'est pas installé avec le projet. Ouvrez le cahier `gpu/mission_11_reseau.ipynb` dans
Colab et suivez-le. Vous écrivez toujours dans `reseau.py` (dans Colab : double-clic sur le fichier, dans le panneau
*Fichiers*), jamais dans le cahier. Une carte graphique est inutile. Les trous 1 et 2 peuvent aussi se faire sur
votre poste.

```
python -m pytest ateliers/tests/test_mission_11.py        dans Colab : la même commande précédée d'un « ! »
python -m vigie.mes_modeles.reseau                        enchaîne vos fonctions et affiche le bilan
```

Sur un poste sans PyTorch, les tests des trous 3 à 5 sont « sautés » (lettre `s`) : ce n'est pas une erreur.

**Règle.** Colab est un service externe : on n'y dépose que des données fictives.

Les fonctions marquées « FOURNI » sont prêtes : lisez leur docstring. Chaque trou a son test, et le test d'un trou ne
dépend pas des trous précédents : si vous bloquez, passez au suivant.

## Cinq mots nouveaux

- **Tenseur.** Un tableau de nombres, comme un tableau numpy, que PyTorch sait manipuler. Sa « forme » donne ses
  dimensions : (256, 12, 3) veut dire 256 fenêtres de 12 mois et 3 séries.
- **Perte.** Un nombre qui mesure l'erreur du réseau sur des exemples dont on connaît la réponse. Plus il est bas,
  mieux le réseau répond ; entraîner, c'est faire baisser ce nombre.
- **Gradient.** Pour chaque poids du réseau, le gradient dit dans quel sens le modifier pour que la perte baisse.
  On déplace alors tous les poids d'un petit pas dans ce sens, et on recommence.
- **Époque.** Un passage complet de tous les exemples d'entraînement, par paquets de 256 (les « lots »).
  Il en faut ici une vingtaine ; chacune dure environ un dixième de seconde.
- **Arrêt précoce.** À force d'époques, le réseau finit par réciter ses exemples : sa perte d'entraînement baisse
  encore, mais sa perte sur la validation ne progresse plus, ou remonte. On s'arrête alors, et on revient au meilleur état.

## Partie A — fabriquer les exemples (25 minutes, sans PyTorch)

La fonction fournie `series_par_employeur()` range les données en tableaux. `series[e, m]` contient trois nombres
pour l'employeur numéro `e` et le mois numéro `m` : la part du dû qui a été versée, le retard, l'effectif.
`debut_defaut[e]` est le numéro du mois où le défaut de l'employeur commence, ou `JAMAIS`.

### Trou 1 — `fenetres`
Un exemple, c'est une **fenêtre** de 12 mois d'un employeur, et une **cible** : son défaut commence-t-il dans les
6 mois qui suivent ? La fenêtre s'arrête au mois `t`. La cible regarde les mois `t + 1` à `t + 6`.
Le jour où l'on score un employeur, ces six mois n'existent pas encore : la fenêtre ne doit en contenir aucun.

Trois décisions à prendre : où commence et où finit la fenêtre ; quels employeurs on garde au mois `t` ;
à quel mois `t` on s'arrête.

<details><summary>Indice 1</summary>
Avec 72 mois, une fenêtre de 12 mois et 6 mois d'horizon : la première fenêtre finit au mois numéro 11, la dernière
au mois numéro 65. Après, on ne connaît plus les six mois suivants : on ne peut pas écrire « pas de défaut ».
</details>
<details><summary>Indice 2</summary>
<code>series[garde, debut:fin]</code> prend les lignes où <code>garde</code> est vrai et les mois de <code>debut</code>
à <code>fin - 1</code>. Pour aller jusqu'au mois <code>t</code> inclus, la borne de droite est <code>t + 1</code>.
<code>np.flatnonzero(garde)</code> donne les numéros des employeurs gardés ; <code>np.full(n, t)</code> répète
<code>t</code> n fois.
</details>
<details><summary>Indice 3</summary>
Quatre listes vides, une boucle <code>for t in range(premier, dernier + 1)</code>. Dans la boucle :
<code>garde = debut_defaut > t</code>, puis on ajoute à chaque liste le morceau du mois <code>t</code> (la fenêtre, la
cible <code>(debut_defaut[garde] <= t + horizon).astype(int)</code>, les numéros d'employeurs, le mois de fin).
À la fin, <code>np.concatenate(liste)</code> colle les morceaux de chaque liste.
</details>

### Trou 2 — `decouper`
Trois jeux, comme dans la mission 10, avec **deux précautions à la fois**.

| Précaution | Pourquoi |
|---|---|
| par **date** | on prédit l'avenir : le test vient après la validation, qui vient après l'entraînement |
| par **employeur** | deux fenêtres voisines du même employeur ont 11 mois en commun : si l'une sert à apprendre et l'autre à juger, le réseau la reconnaît |

Chaque employeur est tiré au sort dans un groupe (la moitié en entraînement, 20 % en validation, 30 % en test).
Chaque fenêtre a une période, d'après son mois de fin : avant octobre 2023, d'octobre 2023 à septembre 2024, à partir
d'octobre 2024. Une fenêtre est gardée si le groupe de son employeur et sa période sont les mêmes. Les autres sont
écartées : c'est le prix d'une mesure honnête. Ces dates et ces parts sont pédagogiques.

<details><summary>Indice 1</summary>
Le tirage se fait une fois par employeur, pas une fois par fenêtre : le tableau tiré a <code>nb_employeurs</code> cases.
</details>
<details><summary>Indice 2</summary>
<code>rng = np.random.default_rng(graine)</code>, puis <code>rng.choice(JEUX, size=nb_employeurs, p=PARTS_DES_EMPLOYEURS)</code>.
Si <code>tirage</code> est ce tableau, <code>tirage[employeur]</code> donne le groupe de chaque fenêtre.
</details>
<details><summary>Indice 3</summary>
La période : <code>np.select([fin < fin_entrainement, fin < fin_validation], ["entrainement", "validation"], "test")</code>.
Le résultat : <code>np.where(groupe == periode, groupe, "ecarte")</code>.
</details>

**À vérifier.** `reseau.jeux_de_fenetres()` enchaîne vos deux trous sur les données. Avec le tirage de l'indice 2,
vous devez trouver 60 699 fenêtres d'entraînement dont 1 443 positives, 10 704 de validation dont 285, et 23 156 de
test dont 616. Avec un autre tirage, des nombres voisins.

## Partie B — le réseau et sa boucle (35 minutes, dans Colab)

### Trou 3 — `Reseau.forward`
Le réseau a trois couches, déjà créées dans `__init__`. Vous écrivez le calcul : la fenêtre entre, un nombre sort.
Entre deux couches, `torch.relu` remplace les valeurs négatives par zéro. Sans lui, trois couches n'en vaudraient
qu'une. Après la dernière couche, on ne met rien : la sortie est un nombre quelconque, que la perte sait lire.

<details><summary>Indice 1</summary>
Une fenêtre a 12 mois et 3 séries ; la première couche attend 36 nombres à la suite. <code>x.flatten(1)</code> met
chaque fenêtre à plat.
</details>
<details><summary>Indice 2</summary>
Quatre lignes : mettre à plat ; <code>x = torch.relu(self.couche_1(x))</code> ; la même chose avec
<code>couche_2</code> ; <code>return self.sortie(x).squeeze(1)</code>.
</details>

### Trou 4 — `pas_d_entrainement`
Les quatre gestes de tout entraînement sont écrits dans la docstring, dans le désordre. À vous de les ranger :
que faut-il avoir calculé avant de pouvoir déplacer les poids ? Puis renvoyez la perte.

Le test fait le calcul à la main sur un réseau à un seul poids : le poids doit passer de 8 à 4, puis 2, puis 1.

<details><summary>Indice 1</summary>
On ne peut déplacer les poids qu'une fois les gradients calculés, et on ne peut calculer les gradients qu'une fois la
perte mesurée. Avant tout cela, on efface les gradients du pas précédent.
</details>
<details><summary>Indice 2</summary>
<code>optimiseur.zero_grad()</code>, <code>perte = fonction_de_perte(reseau(x), y)</code>, <code>perte.backward()</code>,
<code>optimiseur.step()</code>, <code>return perte.item()</code>. Si le test trouve 8, 4, -2 : il manque
<code>zero_grad()</code>, les gradients de deux pas se sont additionnés.
</details>

### Trou 5 — `entrainer`
La boucle des époques, avec l'arrêt précoce. La fonction `une_epoque()` est prête : chaque appel fait une époque et
renvoie deux pertes, celle de l'entraînement et celle de la validation. **Laquelle surveiller pour s'arrêter ?**
L'une des deux baisse presque toujours, même quand le réseau n'apprend plus rien d'utile.

À la fin, le réseau doit se retrouver dans l'état de sa meilleure époque, pas de la dernière.

<details><summary>Indice 1</summary>
Il faut retenir quatre choses d'une époque à l'autre : la meilleure perte de validation vue, l'état du réseau à ce
moment, le nombre d'époques écoulées depuis, et le journal.
</details>
<details><summary>Indice 2</summary>
<code>reseau.state_dict()</code> donne les poids du réseau. Attention : ce n'est pas une photo, les poids continuent de
changer dedans. Pour garder une photo : <code>copy.deepcopy(reseau.state_dict())</code>. Pour y revenir :
<code>reseau.load_state_dict(meilleur_etat)</code>.
</details>
<details><summary>Indice 3</summary>
<pre>
meilleure_perte, meilleur_etat, attente, journal = float("inf"), None, 0, []
for epoque in range(1, epoques_max + 1):
    perte_entrainement, perte_validation = une_epoque()
    journal.append({"epoque": ..., "perte_entrainement": ..., "perte_validation": ...})
    if ... < meilleure_perte:
        (nouveau record : on le note, on garde une copie de l'état, attente revient à 0)
    else:
        (attente augmente de 1 ; si elle atteint patience : break)
(retour au meilleur état)
return pd.DataFrame(journal)
</pre>
</details>

## Lancer l'ensemble

Dans le cahier, la section 3 lance `reseau.chaine_complete()` : fenêtres, découpage, entraînement, mesure sur le
test. Elle trace ensuite les deux pertes, époque par époque. L'entraînement dure quelques secondes.

La mesure est la **précision moyenne** de la mission 10 : elle vaut 1 si tous les employeurs qui vont faire défaut
sont en tête de liste, et environ 0,03 si la liste est dans un ordre quelconque.

## Questions de clôture
1. Combien de fenêtres de test sont positives, en pourcentage ? Quelle exactitude aurait un modèle qui répond toujours
   « pas de défaut » ? Pourquoi ne mesure-t-on pas l'exactitude ?
2. Sur la courbe, à quelle époque la perte de validation est-elle la plus basse ? Que font les deux pertes après
   cette époque ? Quel état du réseau auriez-vous gardé sans l'arrêt précoce ?
3. La règle simple ne regarde que le dernier mois. Combien obtient-elle ? Qu'est-ce que le réseau voit en plus ?
4. Relancez avec `chaine_complete(graine=1)`, puis `graine=2`. De combien la précision moyenne bouge-t-elle ?
   Retenez cet écart : un progrès plus petit que lui n'est pas un progrès.
5. Une fenêtre d'entraînement qui finit en septembre 2023 a une cible qui court jusqu'en mars 2024, pendant la
   période de validation. Est-ce gênant ici ? Le serait-ce si les mêmes employeurs étaient dans les deux jeux ?
6. Certains défauts arrivent sans aucun signe avant-coureur. Qu'en déduisez-vous sur le meilleur score possible ?

## Niveau 2
`python -m pytest ateliers/tests/test_mission_11_niveau2.py` (ces tests n'ont pas besoin de PyTorch)

- **Trou 6 — `comparer_au_gradient_boosting`** (testé) : le gradient boosting de la mission 10, entraîné sur les mêmes
  fenêtres et mesuré sur le même jeu de test. Relancez ensuite la section 3 du cahier : la comparaison s'affiche.
- **Conclure** (ouvert, trois lignes) : qui gagne, et de combien ? Comparez cet écart à celui de la question 4.
  Lequel des deux modèles est le plus rapide à entraîner, le plus simple à expliquer à un collègue ?
  Concluez honnêtement, quel que soit le gagnant : « le réseau ne fait pas mieux » est un résultat.

## Extension
Le réseau dense reçoit les 36 nombres en vrac. Un **réseau récurrent** les lit mois après mois, dans l'ordre, en
gardant une mémoire. Écrivez une classe `ReseauRecurrent` sur le modèle de `Reseau`, avec
`self.memoire = nn.GRU(input_size=3, hidden_size=32, batch_first=True)` et `self.sortie = nn.Linear(32, 1)`.
Dans `forward` : `_, dernier_etat = self.memoire(x)`, puis `self.sortie(dernier_etat[-1]).squeeze(1)`.
Lancez `chaine_complete(classe_du_reseau=ReseauRecurrent)` : comptez une à deux secondes par époque.
Fait-il mieux que le réseau dense ? Que le boosting ? Un secteur est en retard chaque été sans jamais faire défaut :
lequel de vos modèles s'y trompe le moins ?

## Pour un usage réel
La méthode vaut pour tout suivi dans le temps : dépôts tardifs, sinistres, réclamations, réserves. Trois gestes :
des **fenêtres glissantes** sur le passé, une **cible dans le futur** que la fenêtre ne voit jamais, un **découpage
sans chevauchement**, par date et par entité suivie. Ce qu'il faudrait en plus : une définition du défaut arrêtée
avec le métier (celle-ci est pédagogique), la date à laquelle chaque information a été connue, et une comparaison
avec une règle simple et un gradient boosting avant de retenir un réseau. Et toujours : le score ordonne une liste,
la décision reste à l'agent.
