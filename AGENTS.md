# Conventions du projet Vigie — à lire par tout assistant IA (et tout humain) avant de modifier le code

## Ce qu'est le projet
Moteur de contrôle sur pièces pour un superviseur des assurances et de la prévoyance sociale. Projet de formation :
données fictives, seuils pédagogiques. Les utilisateurs sont des agents métier, pas des développeurs : le code doit
rester lisible par eux.

## Règles non négociables
1. **Aucune donnée, aucun nom de colonne ou de table réels dans une demande à un service externe.** Travailler sur la
   description neutre produite par `python -m vigie decrire` (alias `col_1`, `col_2`…).
2. **Un contrôle = une classe** qui hérite de `Controle`, décorée par `@enregistrer`, dans le fichier de son domaine.
   Ne jamais modifier `vigie/noyau/` pour ajouter un contrôle.
3. **`verifier(self, jeu)` renvoie un DataFrame** : les lignes en anomalie, vide si tout est conforme. Pas d'affichage,
   pas d'écriture de fichier, pas d'accès réseau dans un contrôle.
4. **Tout seuil est un paramètre** déclaré dans `parametres_defaut` et lu par `self.p.<nom>`. Aucun nombre magique dans `verifier`.
5. **Tout contrôle a un test** qui vérifie un nombre d'anomalies connu, un cas conforme et l'effet d'un paramètre.
6. **Ne pas ajouter de dépendance** sans le dire : la liste est dans `requirements.txt`.

## Style
- Français pour les noms de classes, de méthodes, de colonnes et pour les commentaires. Pas d'abréviations obscures.
  Exception : les noms imposés par une bibliothèque restent tels quels (`forward`, `fit`, `Dataset`, `__getitem__`…).
- pandas « en tableau » : filtres booléens, `groupby`, `merge(validate=...)`. Pas de boucle `for` sur les lignes, pas de `apply(axis=1)`.
  Exception : les boucles sur des époques, des lots, des réglages ou des tirages ne sont pas des boucles sur les lignes d'un tableau.
- `jeu["table"]` renvoie déjà une copie : inutile de recopier, et on peut y ajouter des colonnes.
- Toute jointure porte `validate=` ("one_to_one", "many_to_one"…) pour qu'une clé en double provoque une erreur visible.
- Les colonnes renvoyées par un contrôle commencent par l'identifiant de l'objet contrôlé.
- Une docstring d'une ligne par fonction publique. Annotations de type sur les signatures.

## Interface à respecter
```python
class Controle(ABC):
    code: str                     # "RET-09" — unique
    nom: str                      # ce que le contrôle vérifie, en une ligne
    domaine: str                  # "prevoyance.retraite", "prevoyance.mutuelles", "assurance.solvabilite"
    gravite: Gravite              # Gravite.INFO | MOYENNE | ELEVEE | CRITIQUE
    tables: tuple[str, ...]       # tables requises
    parametres_defaut: dict       # seuils, accessibles par self.p.<nom>

    def verifier(self, jeu) -> pd.DataFrame      # obligatoire
    def detail(self, ligne) -> str               # facultatif : une phrase par anomalie
    def enjeu(self, anomalies) -> float | None   # facultatif : enjeu en DH

jeu["nom_de_table"]      # DataFrame (copie)
jeu.parametres           # dict des paramètres du régime
jeu.date_arrete          # pd.Timestamp
```

## Les modèles (`vigie/mes_modeles/`)
Les missions 9 à 12 et 14 s'écrivent dans `vigie/mes_modeles/`, pas dans `mes_controles.py`. Un modèle n'est pas un contrôle :
1. **Une fonction de modèle renvoie un objet pandas indexé comme son entrée** (une Series ou un DataFrame), ou un nombre.
   Pas d'affichage ni d'écriture de fichier dans une fonction à compléter ; seule la fonction d'assemblage de fin de fichier écrit dans `resultats/`.
2. **Aucune variable ne regarde le futur.** Une variable de contexte ne dépend que de ce qui est antérieur à la ligne décrite.
3. **Trois jeux, dans l'ordre du temps** : entraînement, validation, test. On règle sur la validation ; le test n'est lu qu'une fois.
4. **Tout tirage a une graine explicite** (`graine=` en argument, `np.random.default_rng(graine)`, `random_state=graine`).
5. **Un modèle se compare toujours à une ligne de base** : les règles existantes, ou la méthode la plus simple.
6. **PyTorch et transformers sont facultatifs** (`requirements-dl.txt`). Un fichier qui s'en sert doit rester importable sans eux,
   et ses tests commencent par `pytest.importorskip("torch")`.
7. Les tables d'apprentissage se lisent par `vigie.mes_modeles.donnees.charger(nom)`. Elles sont hors du contrat de données de la campagne.
8. Aucun texte réel n'est envoyé à un modèle téléchargé ou à un service en ligne : données fictives uniquement.

## Vérifier avant de dire que c'est fini
```
python -m pytest -q
python -m vigie lister
python -m vigie lancer prevoyance
```
Une modification n'est terminée que si ces trois commandes passent et si le nombre d'anomalies trouvé a été expliqué.
Elles doivent passer sur un poste où PyTorch n'est pas installé.

Les tests des missions sont à part : `python -m pytest ateliers/tests/test_mission_N.py`. Ils sont rouges tant que la
mission n'est pas faite : c'est voulu. `python -m pytest -q` ne les lance pas.

## Ce qu'un assistant ne doit pas faire
- Inventer une règle de gestion, un seuil réglementaire ou une référence de texte : demander au métier.
- Affaiblir ou supprimer un test pour le faire passer.
- Présenter un score ou un rapprochement par nom comme une preuve : ce sont des pistes à vérifier sur pièce.
- Annoncer une performance qui n'a pas été mesurée, ou mesurée sur des données qui ont servi à régler le modèle.
- Donner la solution d'un trou d'une mission à la place du participant : expliquer, donner un indice, relire son code.
