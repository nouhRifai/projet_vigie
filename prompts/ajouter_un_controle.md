# Gabarit — ajouter un contrôle

Copiez tout ce qui suit dans l'assistant, après avoir rempli les trois zones entre crochets.

---

Tu écris un contrôle pour un projet Python existant. Respecte exactement cette interface, sans rien y ajouter :

```python
import pandas as pd
from vigie.noyau.controle import Controle, enregistrer
from vigie.noyau.resultat import Gravite

@enregistrer
class NomDuControle(Controle):
    code = "XXX-00"                    # je le remplirai
    nom = "..."                        # ce que le contrôle vérifie, en une ligne, en français
    domaine = "..."                    # je le remplirai
    gravite = Gravite.MOYENNE          # Gravite.INFO | MOYENNE | ELEVEE | CRITIQUE
    tables = ("table_a",)              # tables utilisées
    parametres_defaut = {"seuil": 0}   # TOUS les seuils ici, lus ensuite par self.p.seuil

    def verifier(self, jeu) -> pd.DataFrame:
        t = jeu["table_a"]             # un DataFrame pandas (déjà une copie, on peut y ajouter des colonnes)
        ...                            # renvoyer les lignes en anomalie (DataFrame vide si tout est conforme)

    def detail(self, ligne) -> str:    # une phrase courte par anomalie ; ligne est une ligne du DataFrame renvoyé
        ...

    def enjeu(self, anomalies) -> float | None:   # facultatif : enjeu financier total
        ...
```

Contraintes :
- pandas uniquement, opérations sur les colonnes entières : pas de boucle sur les lignes, pas de `apply(axis=1)` ;
- aucun nombre en dur dans `verifier` : tout seuil passe par `parametres_defaut` ;
- toute jointure porte l'argument `validate=` ;
- pas d'affichage, pas de lecture ni d'écriture de fichier ;
- noms de variables et commentaires en français ;
- les colonnes renvoyées commencent par l'identifiant de l'objet contrôlé.

Données disponibles (noms neutres, je ferai la correspondance moi-même) :

[COLLER ICI la sortie de : python -m vigie decrire <fichier.csv>]

Règle à programmer :

[DÉCRIRE la règle en une ou deux phrases avec les alias. Exemple : « signaler les lignes de table_a dont col_7 moins
col_5 dépasse un nombre de jours paramétrable, en ne gardant que celles où col_12 vaut la modalité "A" ».]

Exemple chiffré inventé pour lever toute ambiguïté :

[Exemple : « col_5 = 1er mars, col_7 = 15 juin, seuil = 90 jours → 106 jours, donc en anomalie ».]

Avant le code, reformule la règle en une phrase et signale toute ambiguïté. Après le code, liste les cas limites que tu
as traités (tableau vide, valeurs manquantes, doublons de clé) et ceux que tu n'as pas traités.
