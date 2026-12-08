# Mission 8 — Un onglet de plus au tableau de bord

**Jour 5 · 50 minutes · fichiers à compléter : `vigie/restitution/tableaux.py` (les tableaux) et `vigie/restitution/app.py` (l'affichage)**

**Question de contrôle.** Quels employeurs laissent les plus gros impayés de cotisations ? Comment le montrer à un
responsable sans conclure à sa place ?

**Ce que vous avez.** `python -m vigie app` ouvre le tableau de bord ; son code est dans `vigie/restitution/app.py`
(un peu plus de 100 lignes). L'application lance la campagne puis affiche ses résultats. Le contrôle `RET-06` signale
50 lignes : une par employeur **et par exercice**. La table `employeurs` donne la raison sociale, le secteur et la ville.

**Ce que vous construisez.** Un onglet « Employeurs » : un graphique des dix plus gros impayés et, dessous, le tableau
de ces dix employeurs. Vous l'écrivez en deux temps :
1. dans `tableaux.py`, une fonction qui prépare le tableau. Elle reçoit des tableaux et en renvoie un : elle se teste comme un contrôle ;
2. dans `app.py`, quelques lignes qui l'affichent. L'application montre ; elle ne calcule pas.

```
python -m vigie app                                       le tableau de bord, dans votre navigateur
python -m pytest ateliers/tests/test_mission_8.py         rouge au départ, vert à la fin
```

Le test lance lui-même l'application, sans navigateur. Il vérifie que rien ne plante, que l'onglet existe, qu'il
contient un graphique et un tableau de dix lignes. Il ne juge pas l'allure du graphique : cela, c'est à vous de le regarder.

## Le socle

### 1. Lire `app.py`
Repérez dans `app.py` : où la campagne est lancée, où les onglets sont déclarés, où un graphique est tracé.

### 2. Trou 1 — `dix_plus_gros_impayes` (dans `tableaux.py`)
Les dix employeurs dont l'impayé est le plus élevé, avec leur raison sociale, leur secteur et leur ville.
La décision à prendre : `RET-06` donne une ligne par exercice, et l'on veut dix **employeurs**. Ici, on additionne les
impayés signalés de chaque employeur avant de classer. C'est un choix de présentation : il doit être écrit au-dessus du graphique.

<details><summary>Indice 1</summary>
Regardez d'abord les données : <code>campagne["RET-06"].anomalies</code> dans un cahier, ou l'onglet « Anomalies » du
tableau de bord. Combien d'employeurs différents parmi les dix plus grosses lignes ?
</details>
<details><summary>Indice 2</summary>
Trois étapes : un total par employeur (<code>groupby("id_employeur", as_index=False).agg(...)</code>), les dix plus gros
(<code>.nlargest(nombre, "impaye_dh")</code>), puis la jointure avec la table <code>employeurs</code>.
</details>
<details><summary>Indice 3</summary>
<code>.agg(nb_exercices=("exercice", "nunique"), impaye_dh=("impaye_dh", "sum"))</code> donne les deux colonnes calculées.
La jointure : <code>.merge(employeurs[[...]], on="id_employeur", how="left", validate="one_to_one")</code>.
Avec <code>how="left"</code>, un employeur absent du fichier des employeurs reste dans le classement.
Terminez en rangeant les colonnes dans l'ordre demandé par la docstring.
</details>

### 3. L'onglet « Employeurs » (dans `app.py`)
Ajoutez un onglet **« Employeurs »** pour le domaine prévoyance : les dix plus gros impayés de `RET-06` en barres
horizontales, et sous le graphique le tableau de ces dix employeurs avec leur raison sociale, leur secteur et leur
ville (jointure avec la table `employeurs` : c'est votre fonction qui la fait).

<details><summary>Indice 1</summary>
Trois endroits à modifier : l'import de votre fonction en haut du fichier
(<code>from vigie.restitution.tableaux import dix_plus_gros_impayes  # noqa: E402</code>), la liste <code>noms</code>
des onglets, et un nouveau bloc <code>with onglets[5]:</code> à la fin, à l'intérieur de <code>if domaine == "prevoyance":</code>.
</details>
<details><summary>Indice 2</summary>
<code>campagne["RET-06"].anomalies</code> est un DataFrame ; <code>jeu["employeurs"]</code> aussi.
<code>px.bar(tableau, x="impaye_dh", y="raison_sociale", orientation="h")</code> trace des barres horizontales.
</details>
<details><summary>Indice 3</summary>
Prenez modèle sur l'onglet « Mutuelles » : <code>fig = px.bar(...)</code>, puis <code>st.plotly_chart(fig)</code>, puis
<code>st.dataframe(tableau, hide_index=True)</code>. Pour que la plus grosse barre soit en haut, triez le tableau du
graphique avec <code>.sort_values("impaye_dh")</code>. Une phrase au-dessus : <code>st.caption("...")</code>.
</details>

### 4. Vos contrôles dans la synthèse
Vos contrôles des missions 1 à 5 apparaissent-ils dans l'onglet Synthèse sans que vous ayez touché à `app.py` ? Pourquoi ?

### 5. Le classeur
Téléchargez le classeur depuis l'application et comparez-le à celui de `python -m vigie lancer prevoyance`.

### 6. Un test du projet a changé de couleur
Relancez `python -m pytest -q`. Le test `test_tableau_de_bord_s_affiche_pour_chaque_domaine`
(dans `tests/test_collecte_et_cli.py`) est rouge. Lisez-le. A-t-il trouvé une erreur dans votre code, ou décrit-il une
application qui vient de changer ? Que vérifiait-il au juste, et que devrait-il vérifier pour rester utile ?
Les règles du projet (`AGENTS.md`) interdisent d'affaiblir un test pour le faire passer : avant d'y toucher, dites au
formateur ce que vous proposez et pourquoi ce ne serait pas l'affaiblir.

**Pour discuter.** Aucun de ces employeurs ne figure dans `RET-07` (sous-déclaration) : qu'en concluez-vous sur les deux
risques ? Un tableau de bord montre ; il ne conclut pas. Quelles trois phrases écririez-vous au-dessus du graphique ?

## Questions de clôture
1. Les dix plus grosses lignes de `RET-06` ne concernent que huit employeurs. Qu'aurait montré votre graphique sans le total par employeur ? Lequel des deux classements répond à la question de contrôle ?
2. Chaque employeur du tableau est signalé sur deux exercices. Est-ce la même information qu'un gros impayé sur un seul exercice ? Comment le feriez-vous voir ?
3. Un impayé signalé par `RET-06` est-il une créance établie ? Quelle pièce demanderiez-vous avant de l'écrire dans un rapport ?
4. Votre fonction garde un employeur absent de la table `employeurs`. Pourquoi est-ce préférable à le faire disparaître ?
5. Pourquoi tester la fonction de `tableaux.py` plutôt que cliquer dans l'application à chaque modification ?

## Niveau 2 — l'onglet « Priorisation », enrichi
`python -m pytest ateliers/tests/test_mission_8_niveau2.py`

L'onglet « Priorisation » existe déjà : il affiche la file des dossiers maladie à vérifier en premier. Lancez d'abord

```
python -m vigie score
```
qui écrit deux fichiers dans `resultats/` : `priorisation_dossiers.csv` (la file, 200 dossiers) et `fiche_modele.json`
(la fiche du modèle). Vous n'avez besoin de rien d'autre : cette partie ne dépend pas de la mission 10.
Un score ordonne une file d'attente ; il ne prouve rien. L'onglet doit le faire comprendre à celui qui l'ouvre.

- **Trou 2 — `file_avec_regles`** (dans `tableaux.py`). Deux colonnes de plus dans la file : `regles` (les codes des
  contrôles qui signalent déjà le dossier) et `signale_par_regle` (vrai ou faux). La jointure avec les anomalies de
  `MUT-04` et `MUT-05` est juste parce que la file et la campagne portent sur les **mêmes dossiers**, donc sur les mêmes identifiants.

<details><summary>Indice 1</summary>
Un dossier peut être signalé par les deux contrôles. Si vous joignez la file à la liste brute des signalements, ce
dossier apparaît deux fois. Il faut d'abord une ligne par dossier.
</details>
<details><summary>Indice 2</summary>
Empilez les identifiants avec leur code : <code>pd.concat([a[["id_dossier"]].assign(regles=code) for code, a in anomalies.items()])</code>.
Puis une ligne par dossier : <code>.groupby("id_dossier", as_index=False).regles.agg(", ".join)</code>.
</details>
<details><summary>Indice 3</summary>
<code>file.merge(par_dossier, on="id_dossier", how="left", validate="one_to_one")</code> garde tous les dossiers de la
file, dans leur ordre. Remplacez ensuite les vides par <code>.fillna("")</code> ; la seconde colonne est <code>regles != ""</code>.
</details>

- **Trou 3 — `filtrer_par_mutuelle`** (dans `tableaux.py`). Les dossiers des mutuelles choisies. Si aucune mutuelle
  n'est choisie, toute la file : un écran vide ferait croire qu'il n'y a rien à vérifier.

<details><summary>Indice</summary>
<code>if not mutuelles:</code> est vrai pour une liste vide. Sinon : <code>file[file.code_mutuelle.isin(mutuelles)]</code>.
</details>

- **L'affichage** (dans `app.py`, bloc `with onglets[4]:`). Le test attend quatre choses dans l'onglet :
  1. la **fiche du modèle**, lue dans `resultats/fiche_modele.json` : son objet, la période d'entraînement (les deux dates, telles qu'elles sont dans la fiche) et chacune de ses limites ;
  2. le tableau de la file avec la colonne `signale_par_regle` ;
  3. un filtre `st.multiselect` dont le libellé contient « Mutuelle » ;
  4. un bouton `st.download_button` qui télécharge la file **affichée**, donc filtrée.

<details><summary>Indice 1</summary>
Lire la fiche : <code>fiche = json.loads(chemin.read_text(encoding="utf-8"))</code>, avec <code>import json</code> en haut
du fichier. C'est un dictionnaire : <code>fiche["objet"]</code>, <code>fiche["entrainement"]["periode_soins"]</code>
(une liste de deux dates), <code>fiche["limites"]</code> (une liste de phrases). <code>st.markdown(...)</code> les affiche.
</details>
<details><summary>Indice 2</summary>
Les anomalies des deux contrôles : <code>{code: campagne[code].anomalies for code in ("MUT-04", "MUT-05")}</code>.
Le filtre : <code>choisies = st.multiselect("Mutuelle", sorted(file.code_mutuelle.unique()))</code> renvoie la liste des mutuelles choisies.
</details>
<details><summary>Indice 3</summary>
Dans cet ordre : <code>file = file_avec_regles(...)</code>, puis <code>visible = filtrer_par_mutuelle(file, choisies)</code>,
puis <code>st.dataframe(visible, hide_index=True)</code>, puis
<code>st.download_button("Télécharger la file affichée", visible.to_csv(index=False).encode("utf-8-sig"), file_name="file_a_verifier.csv")</code>.
</details>

**Questions du niveau 2.**
1. Quelle part de la file est déjà signalée par une règle ? Par laquelle surtout ? Qu'apportent les autres dossiers, et que vaut un score qui ne ferait que redire les règles ?
2. La fiche dit sur quelle période le modèle a appris. Regardez les dates de soins de la file : que sait le modèle des dossiers les plus récents ?
3. Votre contrôle `MUT-08` signale lui aussi des dossiers. Que faudrait-il changer pour l'ajouter à la colonne `regles` ? Est-ce une irrégularité de même nature que celles de `MUT-04` et `MUT-05` ?
4. Le test ne lit pas le contenu du fichier téléchargé. Comment vérifiez-vous vous-même qu'il contient bien la file filtrée ?

## Extension
Si vous avez terminé la mission 10, `resultats/priorisation_mission_10.csv` contient une seconde file. Ajoutez un
sélecteur (`st.radio` ou `st.selectbox`) pour afficher l'une ou l'autre. Deux différences à traiter :
- cette file porte sur la grande table d'apprentissage, pas sur les dossiers de la campagne : ses identifiants ne sont
  pas ceux de la campagne, et la jointure du trou 2 ne trouverait rien. Elle a déjà sa colonne `signale_par_regle` ;
- sa fiche, `fiche_modele_mission_10.json`, n'a pas les mêmes rubriques : lisez-la avant de l'afficher.

## Pour un usage réel
Ce qu'il faudrait : savoir qui ouvre le tableau de bord et quelle décision il y prend ; une date de mise à jour
affichée ; la fiche du modèle toujours à côté de la file ; et la trace de ce que deviennent les dossiers vérifiés,
pour mesurer plus tard si la file était utile. Un tableau de bord montre ; la décision reste à l'agent.
