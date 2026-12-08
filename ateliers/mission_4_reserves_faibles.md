# Mission 4 — MUT-09 : réserves inférieures au niveau cible

**Question de contrôle.** Une mutuelle a-t-elle assez de réserves pour faire face à ses prestations ?

**Règle (pédagogique).** Sur le dernier exercice, anomalie si les réserves représentent moins de 12 mois de prestations.
Le seuil est un paramètre, `mois_min`.

**Table.** `comptes_mutuelles`. **Domaine.** `prevoyance.mutuelles`. **Gravité.** élevée.

**Indice.** Ne recalculez rien : `from vigie.domaines.prevoyance.mutuelles import ratios` fournit déjà la colonne
`reserves_en_mois_de_prestations`. Réutiliser, c'est aussi garantir que deux contrôles calculent le ratio de la même façon.

**Vérifier.** `python -m pytest ateliers/tests/test_mission_4.py` — une mutuelle.

## Niveau 2 — qui sera sous le seuil demain ?

```
python -m pytest ateliers/tests/test_mission_4_niveau2.py
```

MUT-09 photographie le dernier exercice. Une mutuelle à 13,7 mois de réserves est conforme ; si elle en perd près de
trois par an, elle ne le restera pas longtemps. Vous écrivez une **fonction** (pas un contrôle) dans `mes_controles.py` :

```python
def trajectoire(comptes: pd.DataFrame, mois_min: float = 12.0) -> pd.DataFrame:
```

`comptes` est la table `jeu["comptes_mutuelles"]` : tous les exercices de toutes les mutuelles. Le résultat a **une
ligne par mutuelle** et ces colonnes :

| Colonne | Contenu |
|---|---|
| `code_mutuelle` | la mutuelle |
| `dernier_exercice` | son dernier exercice connu |
| `reserves_en_mois_de_prestations` | ses réserves à ce dernier exercice, en mois de prestations (fonction `ratios`) |
| `pente_mois_par_an` | le rythme annuel : la pente de la droite d'ajustement de ses réserves (en mois) sur ses exercices |
| `exercice_franchissement` | le premier exercice où, à ce rythme et en partant du dernier niveau connu, elle passerait sous `mois_min` |

Trois précisions sur `exercice_franchissement` :
- la pente n'est pas négative (réserves stables ou en hausse) : la valeur est **vide** (valeur manquante) ;
- la mutuelle est déjà sous le seuil au dernier exercice et sa pente est négative : on renvoie ce dernier exercice ;
- sinon : `dernier_exercice` + le nombre d'années **entières** nécessaires, arrondi vers le haut.

Exemple : 21 mois en 2025, pente de −2 mois par an. 13 mois en 2029 (encore au-dessus de 12), 11 mois en 2030 :
franchissement en 2030. Le seuil de 12 mois est pédagogique ; cette projection est une règle de trois, pas une prévision.

<details><summary>Indice 1</summary>
Chaque mutuelle a sa propre trajectoire. Une seule pente calculée sur les dix mutuelles ensemble donnerait le même
rythme à celle qui s'effondre et à celle qui se renforce : elle ne décrit aucune des deux.
</details>
<details><summary>Indice 2</summary>
<code>np.polyfit(x, y, 1)[0]</code> donne la pente de la droite qui passe au plus près des points (ajoutez
<code>import numpy as np</code> en tête du fichier). Elle tient compte de tous les exercices, pas seulement du premier
et du dernier. <code>np.ceil(...)</code> arrondit vers le haut.
</details>
<details><summary>Indice 3</summary>
Écrivez une petite fonction <code>pente_par_an(g)</code>, où <code>g</code> est le tableau des comptes d'une seule
mutuelle, qui renvoie <code>np.polyfit(g.exercice, g.reserves_en_mois_de_prestations, 1)[0]</code>. Appliquez-la à chaque mutuelle :
<code>r.groupby("code_mutuelle")[["exercice", "reserves_en_mois_de_prestations"]].apply(pente_par_an)</code>.
Le dernier exercice de chaque mutuelle : trier, puis <code>r.groupby("code_mutuelle").tail(1)</code>.
Rapprochez les deux par <code>merge(..., on="code_mutuelle", validate="one_to_one")</code>.
</details>
<details><summary>Indice 4</summary>
Nombre d'années : <code>np.ceil((niveau - mois_min) / -pente).clip(lower=0)</code> ; le <code>clip</code> traite la
mutuelle déjà sous le seuil. Puis <code>(dernier_exercice + annees).where(pente < 0)</code> vide les lignes dont la
pente n'est pas négative, et <code>.astype("Int64")</code> donne des années entières qui acceptent le vide.
</details>

## Questions à discuter

1. Rapprochez le résultat de `MUT-01`, `MUT-02` et `MUT-07`. Quelle mutuelle cumule les signaux ?
2. Quelle mutuelle, conforme aujourd'hui, passerait sous le seuil dès le prochain exercice ? MUT-09 la voit-il ?
3. Une mutuelle perd dix mois de réserves la dernière année, après quatre années calmes. La droite d'ajustement
   décrit-elle bien son rythme ? Que donnerait une pente calculée entre le premier et le dernier exercice ? Laquelle
   écririez-vous dans un rapport, et avec quelle réserve ?
4. Cinq points par mutuelle : quelle confiance accorder à une date de franchissement en 2046 ?
