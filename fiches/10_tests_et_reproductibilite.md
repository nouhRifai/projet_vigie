# Fiche 10 — Tests et reproductibilité

**En une phrase.** Un résultat de contrôle n'est opposable que si l'on peut le refaire à l'identique et montrer que le
programme fait ce qu'il prétend.

## Tester un contrôle
Trois tests suffisent le plus souvent :
1. **un nombre connu** : sur des données où l'on sait combien d'anomalies existent, le contrôle les retrouve ;
2. **un cas conforme** : sur des données saines, il ne trouve rien ;
3. **l'effet d'un paramètre** : durcir le seuil change le résultat dans le bon sens.

Pour une méthode statistique, on ajoute **un exemple calculable à la main** (voir les tests de Kaplan-Meier et de Chain Ladder).
`python -m pytest -q` lance tout ; un test qui échoue dit quoi, où, et avec quelles valeurs.

## Une méthode en six étapes (mission 13)
1. **Lister les cas** avant de coder : les situations typiques, puis les **valeurs limites** (juste sous le seuil, au
   seuil, juste au-dessus), puis le vide et le manquant.
2. **Écrire un test en trois temps (AAA)** : *Arrange*, préparer un petit tableau écrit à la main ; *Act*, exécuter ;
   *Assert*, vérifier une seule chose. Le nom du test dit ce qui est vérifié.
3. **Rouge** : lancer le test et le voir échouer, pour la bonne raison.
4. **Vert** : écrire le code le plus simple qui le fait passer.
5. **Remanier** : nettoyer, tests au vert, puis cas suivant. Rouge, vert, remanier : c'est le développement piloté par
   les tests (TDD).
6. **Outiller** : `@pytest.mark.parametrize` pour plusieurs valeurs limites, une fonction commune pour les tableaux,
   `pytest.approx` pour les montants.

Pour savoir si des tests valent quelque chose, on abîme volontairement le code (un `<` devenu `<=`, un filtre oublié)
et on les relance : chaque défaut doit en faire échouer un. C'est le **test par mutation**.

## Tester un modèle
Un modèle ne se teste pas sur « un nombre attendu », mais sur des propriétés qui doivent toujours tenir :
| Test | Ce qu'il attrape |
|---|---|
| Fuite : des lignes postérieures ne changent pas les variables d'une ligne passée | une variable qui regarde le futur |
| Découpage : entraînement, validation et test se suivent sans se chevaucher | un score flatté |
| Reproductibilité : même graine, mêmes scores | un résultat qu'on ne saura pas refaire |
| Non-régression : le modèle fait mieux que la ligne de base | un modèle qui n'apporte plus rien |
| Direction : un cas rendu plus suspect ne voit pas son score baisser | un modèle qui a appris à l'envers |
| Invariance : changer un identifiant ne change pas le score | un modèle qui a appris des identifiants |

## Écrire le test d'abord
Les missions des ateliers fournissent les tests avant le code : ils définissent « terminé ». C'est aussi la meilleure
façon de travailler avec un assistant IA : le test est la spécification, et il ne se laisse pas convaincre.

## Refaire à l'identique
Chaque campagne écrit un **manifeste** : version de l'outil et des bibliothèques, date, paramètres de chaque contrôle,
empreinte SHA-256 de chaque fichier source. Si un fichier change d'un octet, l'empreinte change.
Les seuils vivent dans `config/parametres.json`, pas dans le code : on sait avec quels seuils un résultat a été obtenu.

## Limites
Des tests verts prouvent que le programme fait ce que les tests décrivent, pas que la règle programmée est la bonne
règle : cela, seule la relecture par le métier le garantit.

## Dans le projet
Dossier `tests/`, `ateliers/tests/`, `Campagne.manifeste()` dans `vigie/noyau/moteur.py`. Vos propres tests : `ateliers/mes_tests/` (mission 13).

## Référence
Documentation de pytest (docs.pytest.org), « Get started » et « How to parametrize ».
K. Beck, *Test-Driven Development: By Example*, Addison-Wesley, 2002.
