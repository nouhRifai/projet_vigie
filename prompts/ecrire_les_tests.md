# Gabarit — faire écrire les tests d'un contrôle

---

Voici un contrôle écrit pour un projet Python. Écris ses tests avec pytest.

[COLLER le code du contrôle, avec les alias col_1, col_2… et non les vrais noms]

Les tests construisent eux-mêmes leurs données : un petit DataFrame inventé de 5 à 8 lignes, placé dans un jeu ainsi :

```python
from vigie import JeuDeDonnees
jeu = JeuDeDonnees({"table_a": petit_tableau}, parametres={"date_arrete": "2026-09-30"})
resultat = NomDuControle().executer(jeu)       # resultat.nb, resultat.anomalies, resultat.erreur, resultat.enjeu_dh
```

Écris au minimum :
1. un test où le nombre d'anomalies attendu se vérifie à la main sur le petit tableau ;
2. un test où tout est conforme (zéro anomalie, pas d'erreur) ;
3. un test qui change un paramètre et vérifie que le résultat évolue dans le bon sens ;
4. un test sur un tableau vide ;
5. un test avec une valeur manquante dans chaque colonne utilisée.

6. pour tout seuil, trois valeurs limites dans un même test paramétré (`@pytest.mark.parametrize`) : juste en dessous,
   exactement au seuil, juste au-dessus.

Chaque test suit trois temps, séparés par une ligne vide : préparer (*Arrange*), exécuter (*Act*), vérifier (*Assert*).
Il vérifie une seule chose et son nom dit laquelle. Le message de chaque `assert` dit ce qui était attendu.

Pour chaque test, explique en commentaire d'une ligne pourquoi le résultat attendu est celui-là.
Si l'un de ces tests révèle un défaut du contrôle, dis-le au lieu d'adapter le test.
