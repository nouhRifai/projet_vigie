# Mission 13 — Écrire ses tests avec méthode

**Jour 5 · 65 minutes · vous écrivez dans `ateliers/mes_tests/` puis dans `mes_controles.py`**

Jusqu'ici, les tests vous étaient donnés. Après la formation, personne ne vous les donnera. Cette mission enseigne
une méthode en six étapes, celle que suivent la plupart des équipes de développement : **lister les cas, écrire le
test, le voir échouer, le faire passer, nettoyer, recommencer**.

```
python -m pytest ateliers/mes_tests -q                    vos tests
python -m pytest ateliers/tests/test_mission_13.py        la vérification de vos tests
```

## La méthode

| Étape | Ce que vous faites | Nom usuel |
|---|---|---|
| 1 | **Lister les cas** avant d'écrire une ligne de code : les situations typiques, puis les **valeurs limites** (juste avant le seuil, au seuil, juste après), puis les cas vides ou manquants | classes d'équivalence, valeurs limites |
| 2 | **Écrire un test** en trois temps : préparer un petit tableau, exécuter, vérifier **une** chose. Son nom dit ce qui est vérifié | AAA : *Arrange, Act, Assert* |
| 3 | **Lancer le test et le voir échouer**, pour la bonne raison. Un test qu'on n'a jamais vu rouge ne prouve rien | rouge |
| 4 | **Écrire le code le plus simple** qui le fait passer | vert |
| 5 | **Nettoyer** le code, tests au vert, puis revenir à l'étape 2 pour le cas suivant | remanier |
| 6 | **Outiller** : un tableau commun dans une fonction, plusieurs valeurs limites dans un seul test | fixtures, `parametrize` |

Les étapes 3, 4 et 5 forment un cycle : **rouge, vert, remanier**. C'est le développement piloté par les tests
(*test-driven development*, TDD).

## Partie A — RET-12, les tests d'abord (40 minutes)

**Le contrôle à écrire.** RET-12, « pension de droit propre liquidée avant l'âge de la retraite ».
- Une pension de **droit propre** est en anomalie si sa date de liquidation est **antérieure** au jour où son
  titulaire atteint l'âge de la retraite. Le jour même, elle est conforme.
- L'âge vient du régime : `jeu.parametres["age_retraite"]`. Le paramètre `age_min` du contrôle vaut `None` par
  défaut (on prend l'âge du régime) ; s'il est renseigné, il le remplace.
- Les pensions de **réversion** ne sont pas concernées.
- Table `pensionnes`, domaine `prevoyance.retraite`, gravité moyenne. Colonnes renvoyées : au moins `id_pensionne`,
  `date_naissance`, `date_liquidation` et `jours_d_avance`. `detail` dit de combien de jours la liquidation est en avance.

La règle est pédagogique : dans un régime réel, un départ anticipé peut être prévu par les textes. Le contrôle signale,
il ne conclut pas.

**Votre travail, dans cet ordre.**

1. **Listez les cas** sur papier. Combien en trouvez-vous ? (Il en faut au moins cinq.)
2. Ouvrez `ateliers/mes_tests/test_ret_12.py`. La fonction `pensions(...)` fabrique un petit tableau ; l'exemple en
   commentaire montre la forme d'un test.
3. Écrivez votre **premier test**, le cas le plus simple. Lancez-le : il doit être **rouge**, puisque RET-12 n'existe pas.
4. Écrivez dans `mes_controles.py` le contrôle le plus simple qui le fait passer. **Vert.**
5. Test suivant. Rouge, vert. Et ainsi de suite, un cas à la fois.
6. Quand trois tests se ressemblent à une date près, regroupez-les avec `@pytest.mark.parametrize`.

<details><summary>Indice : les cas à ne pas oublier</summary>
Nettement trop tôt · la veille de l'anniversaire · le jour même · après · une réversion liquidée tôt · un autre âge
passé en paramètre · un tableau où tout est conforme.
</details>
<details><summary>Indice : calculer le jour où l'âge est atteint</summary>
<code>date_naissance + pd.DateOffset(years=age)</code> ajoute des années entières à une colonne de dates.
Diviser un nombre de jours par 365,25 donne un âge approché, qui se trompe justement près de la borne.
</details>
<details><summary>Indice : plusieurs valeurs limites dans un seul test</summary>
<pre>
@pytest.mark.parametrize("liquidation, attendu", [("2020-03-14", ["P1"]), ("2020-03-15", []), ("2020-03-16", [])])
def test_la_borne_est_le_jour_de_l_anniversaire(petit_jeu, lancer_sur, liquidation, attendu):
    ...
</pre>
</details>

**La vérification.** `test_mission_13.py` relance vos tests sur votre contrôle **volontairement abîmé** de quatre
façons : il oublie d'écarter les réversions, il se trompe d'un jour à la borne, il ignore le paramètre, il ne signale
plus rien. Chaque défaut doit faire échouer au moins un de vos tests. Si un défaut passe inaperçu, c'est qu'il vous
manque un cas. Ce procédé s'appelle le **test par mutation**.

**Sur les données du projet.** Combien de pensions RET-12 signale-t-il ? De combien de jours sont-elles en avance ?
Qu'ont-elles en commun ? Que demanderiez-vous à la caisse ?

## Partie B — trois tests pour un modèle (25 minutes)

Un modèle se teste aussi, mais pas sur « un nombre attendu » : sur des **propriétés** qui doivent toujours tenir.
Écrivez les **trois premières** pour votre score de la mission 10, dans `ateliers/mes_tests/test_mon_score.py`.
La vérification abîme votre modèle de trois façons : chacun de ces trois tests doit repérer son défaut.

| Test | La propriété | Ce qu'il attrape | |
|---|---|---|---|
| **Fuite** | ajouter des dossiers postérieurs ne change pas les variables d'un dossier passé | une variable qui regarde le futur | à écrire |
| **Découpage** | tout l'entraînement précède la validation, qui précède le test | des jeux qui se chevauchent | à écrire |
| **Reproductibilité** | deux entraînements identiques, avec la même graine, donnent les mêmes scores | un résultat qu'on ne saura pas refaire | à écrire |
| Non-régression | le modèle fait mieux que le score des règles sur la validation | un modèle qui n'apporte plus rien | extension |
| Direction | un dossier rendu plus suspect (dix actes de plus dans le mois) ne voit pas son score baisser | un modèle qui a appris à l'envers | extension |
| Invariance | changer l'identifiant d'un dossier ne change pas son score | un modèle qui a appris des identifiants | extension |

Si votre mission 10 n'est pas terminée, écrivez ces tests pour la classe fournie `ScoreRisque`
(`vigie/modeles/score_risque.py`).

<details><summary>Indice : un test de reproductibilité en six lignes</summary>
Fabriquez 400 lignes avec <code>np.random.default_rng(0)</code>, entraînez deux fois <code>score.modele(graine=3)</code>
sur ces lignes, et comparez les deux séries de scores avec <code>np.array_equal</code>.
</details>

## Ce que les tests ne prouvent pas
Des tests verts prouvent que le programme fait ce que les tests décrivent. Ils ne prouvent pas que la règle programmée
est la bonne : cela, seule la relecture par le métier le garantit (fiche 10).

## Questions de clôture
1. Lequel de vos tests a échoué pour une mauvaise raison à sa première exécution ? Qu'avez-vous appris ?
2. Quel défaut votre première série de tests laissait-elle passer ?
3. Pour un contrôle à seuil, quelles sont toujours les trois valeurs à tester ?
4. Vous confiez l'écriture d'un contrôle à un assistant IA. Qui écrit les tests, et pourquoi ?

## Pour un usage réel
Tout contrôle versé au projet arrive avec ses tests : les cas typiques, les valeurs limites, l'effet du paramètre,
le cas conforme. Le gabarit `prompts/ecrire_les_tests.md` reprend cette liste.
