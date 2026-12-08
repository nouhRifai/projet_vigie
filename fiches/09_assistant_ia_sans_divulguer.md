# Fiche 09 — Se faire aider par un assistant IA sans rien divulguer

**En une phrase.** L'assistant écrit du code pour un tableau qu'il ne voit pas : on lui décrit la forme des données et la
règle voulue, puis on comprend et on teste ce qu'il rend avant de s'en servir.

## La règle
Vers un assistant externe : **aucune donnée, aucun nom de colonne, aucun nom de table, aucun nom d'organisme**.
Seulement la structure neutre et la règle, formulée de façon générale.

## La méthode en cinq temps
1. **Formuler** la règle en français, avec un exemple chiffré inventé. Si on ne sait pas l'écrire, l'assistant ne la devinera pas.
2. **Décrire** les données : `python -m vigie decrire <fichier.csv>` produit `col_1 : date`, `col_2 : nombre décimal`…
   On garde pour soi la correspondance entre alias et vrais noms.
3. **Demander** avec le gabarit `prompts/ajouter_un_controle.md`, qui contient l'interface à respecter.
4. **Comprendre** : relire le code ligne à ligne. Trois questions : que renvoie-t-il si le tableau est vide ? si une
   valeur manque ? si la clé est en double ? Ce qu'on ne comprend pas, on le fait expliquer.
5. **Tester** : remplacer les alias par les vrais noms (`SchemaAnonyme.traduire`), lancer les tests de la mission, puis
   vérifier trois anomalies à la main. L'assistant peut aussi écrire les tests, à partir d'un petit tableau inventé.

## Avant d'envoyer
`SchemaAnonyme.fuite(texte)` renvoie les vrais noms de colonnes restés dans une demande. La liste doit être vide.

## Ce que l'assistant fait bien, et mal
Bien : écrire du pandas idiomatique, proposer des cas limites, écrire des tests, expliquer une erreur.
Mal : connaître votre règle de gestion, votre réglementation, vos données. Il invente volontiers un seuil ou une
référence : toute règle métier vient de vous.

## Limites
Cette méthode protège les données, pas la qualité du code : seul le test le fait. Un assistant qui aurait accès au
dossier du projet (assistant de programmation intégré à l'éditeur) verrait les fichiers : il n'est utilisable que sur
des données fictives, ou avec un modèle hébergé en interne, dans un cadre validé.

## Dans le projet
`vigie/noyau/confidentialite.py`, dossier `prompts/`, fichier `AGENTS.md`.
