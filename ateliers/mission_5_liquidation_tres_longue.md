# Mission 5 — RET-11 : pension liquidée plus d'un an après la demande

**Question de contrôle.** Des affiliés ont-ils attendu leur pension plus d'un an ?

**Règle (pédagogique).** Anomalie si plus de 365 jours séparent la demande de la liquidation. Paramètre `delai_max_j`.

**Table.** `pensionnes`. **Domaine.** `prevoyance.retraite`. **Gravité.** moyenne.

**Enjeu.** Les pensions attendues pendant le délai : délai en mois (jours / 30,44) × pension mensuelle, sommé.

**Vérifier.** `python -m pytest ateliers/tests/test_mission_5.py` — 7 pensions, environ 540 000 DH.

## Niveau 2 — le délai, sans oublier ceux qui attendent encore

```
python -m pytest ateliers/tests/test_mission_5_niveau2.py
```

RET-11 ne voit que les pensions **déjà liquidées**. Les demandes qui attendent encore sont dans une autre table,
`demandes_en_instance`. Les laisser de côté flatte le délai : on ne mesure que les dossiers qui ont abouti.
La fiche 04 et la classe `KaplanMeier` du projet traitent ce cas. L'indicateur `delais_de_liquidation`, dans
`vigie/domaines/prevoyance/retraite.py`, le fait pour l'ensemble du régime : lisez-le, vous allez le refaire **par groupe**.

Vous écrivez une **fonction** (pas un contrôle) dans `mes_controles.py` :

```python
def delais_par_groupe(jeu, colonne: str = "type_pension", depuis: str = "2025-07-01",
                      nb_tirages: int = 200, graine: int = 0) -> pd.DataFrame:
```

- `colonne` : la colonne qui définit les groupes. Elle doit exister dans `pensionnes` et dans `demandes_en_instance`.
- `depuis` : on ne garde que les demandes déposées à partir de cette date, liquidées ou non, comme `delais_de_liquidation`.
- Délai d'une pension liquidée : de la demande à la liquidation. Délai d'une demande en instance : de la demande à la
  date d'arrêté (`jeu.date_arrete`) ; on sait seulement que son délai final sera **plus long**.

Le résultat a **une ligne par groupe** et ces colonnes :

| Colonne | Contenu |
|---|---|
| la colonne de groupe (ici `type_pension`) | le groupe |
| `nb_clos` | le nombre de pensions liquidées du groupe |
| `nb_en_instance` | le nombre de demandes qui attendent encore |
| `mediane_dossiers_clos_j` | la médiane des délais des seules pensions liquidées (`.median()`) |
| `mediane_kaplan_meier_j` | la médiane de Kaplan-Meier, pensions liquidées **et** demandes en instance ensemble |
| `bas_j`, `haut_j` | un intervalle à 90 % pour `mediane_kaplan_meier_j`, par rééchantillonnage |

**Rééchantillonner** : dans un groupe de n dossiers, tirer n dossiers au hasard **avec remise**, refaire le calcul de
la médiane de Kaplan-Meier, recommencer `nb_tirages` fois ; `bas_j` et `haut_j` sont les quantiles 5 % et 95 % des
médianes obtenues. Le tirage part d'une graine explicite : même graine, même résultat.

<details><summary>Indice 1</summary>
Faites une seule table des dossiers, liquidés et en instance, avec trois colonnes : le groupe, <code>delai</code> (en
jours) et <code>clos</code> (1 si la pension est liquidée, 0 si la demande attend encore). Tout le reste se calcule
groupe par groupe sur cette table.
</details>
<details><summary>Indice 2</summary>
<code>from vigie.domaines.prevoyance.statistiques import KaplanMeier</code>, puis
<code>KaplanMeier().ajuster(durees, clos).mediane()</code>. <code>pd.concat([a, b], ignore_index=True)</code> empile
deux tables qui ont les mêmes colonnes.
</details>
<details><summary>Indice 3</summary>
Le tirage : <code>rng = np.random.default_rng(graine)</code> une seule fois, avant la boucle ; puis, pour un groupe
<code>g</code>, <code>g.iloc[rng.choice(len(g), len(g))]</code> est un rééchantillon. L'intervalle :
<code>np.nanquantile(medianes, 0.05)</code> et <code>np.nanquantile(medianes, 0.95)</code>.
</details>
<details><summary>Indice 4</summary>
La structure : <code>for groupe, g in dossiers.groupby(colonne):</code> (une boucle sur les groupes, pas sur les
lignes) ; dans la boucle, une liste de <code>nb_tirages</code> médianes, puis un dictionnaire par groupe ajouté à une
liste ; à la fin, <code>pd.DataFrame(liste)</code>. Écrivez d'abord une petite fonction qui calcule la médiane de
Kaplan-Meier d'une table : vous l'appellerez pour le groupe entier et pour chaque rééchantillon.
</details>

## Questions à discuter

1. Ce contrôle ne voit que les dossiers **déjà liquidés**. Quels dossiers lui échappent, et quel contrôle existant les
   couvre ? (Fiche 04.)
2. Pour quel type de pension l'écart entre les deux médianes est-il le plus grand ? Rapprochez-le de la part des
   demandes en instance dans chaque groupe.
3. Les intervalles des deux types de pension se recouvrent-ils ? Qu'écririez-vous si c'était le cas ?
4. Pourquoi ne compter que les demandes déposées depuis une date récente ? Que se passerait-il si l'on mélangeait
   vingt ans de pensions liquidées avec les demandes en instance d'aujourd'hui ?
5. Les sept pensions de RET-11 sont toutes de droit propre. Est-ce cohérent avec ce que vous venez de mesurer ?
