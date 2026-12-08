# Fiche 03 — Rapprocher deux fichiers sans identifiant commun

**En une phrase.** Quand il n'y a pas de clé commune, on compare seulement les paires plausibles (blocage), on mesure
leur ressemblance, et on fixe un seuil en connaissant le coût d'une erreur dans chaque sens.

## Principe
1. **Normaliser** : majuscules, sans accents ni ponctuation (`normaliser_nom`).
2. **Bloquer** : ne comparer que les enregistrements qui partagent une information sûre (ici la date de naissance).
   Sans blocage, les actes sans identifiant croisés avec 9 000 pensionnés font environ 630 000 paires ; avec, 71.
3. **Comparer** : une similarité entre 0 et 1 qui tolère les fautes de frappe (`difflib.SequenceMatcher` ; Jaro-Winkler
   et Levenshtein sont les mesures classiques).
4. **Décider** : au-dessus du seuil, la paire est une *piste*.

## Choisir le seuil
On relit à la main un échantillon de paires autour du seuil et on compte : **précision** (parmi les paires retenues,
combien sont justes) et **rappel** (parmi les vraies, combien sont retenues). Monter le seuil améliore la première et
dégrade le second. Le bon réglage dépend de ce qui coûte le plus : une vérification inutile ou un décès manqué.

## Mesurer un rapprochement
Sans mesure, on ne sait ni combien de décès on manque, ni combien de fausses alertes on crée. Il faut une **vérité
terrain** : un échantillon de paires relues à la main, vraies et fausses. On en tire :
- le **rappel du blocage** : la part des vraies paires qui survivent au blocage. Un blocage sur la date de naissance
  exacte perd toutes les dates mal saisies, avant même de comparer les noms ;
- la **précision** et le **rappel** au seuil choisi ;
- le **coût** de chaque seuil : nombre de fausses alertes × coût d'une vérification inutile, plus nombre de décès
  manqués × coût d'un décès manqué. Le bon seuil est celui qui coûte le moins, et il change quand les coûts changent.

Plutôt que de fixer à la main le poids de chaque similarité (nom, prénom, date), on peut l'**apprendre** sur les paires
étiquetées, par une régression logistique. On juge alors le modèle sur des **personnes** qu'il n'a pas vues (fiche 11).

## Le modèle de référence
Fellegi et Sunter (1969) : chaque champ comparé apporte un poids selon qu'il concorde ou non, et la somme des poids donne
une probabilité que les deux enregistrements désignent la même personne. La bibliothèque libre **Splink** estime ce
modèle sans données étiquetées.

## Limites
Deux homonymes nés le même jour donnent un faux positif. Un rapprochement par nom n'est **jamais une preuve** : il
désigne un dossier à vérifier sur pièce (acte de décès, certificat de vie). Le seuil de 0,85 est pédagogique.

## Dans le projet
Contrôle `RET-02` dans `retraite.py` ; paramètre `seuil_similarite` dans `config/parametres.json`.
Mission 9 (`vigie/mes_modeles/rapprochement.py`) : blocage assoupli, trois similarités, précision et rappel, poids appris, seuil selon le coût.

## Référence
I. Fellegi, A. Sunter, « A Theory for Record Linkage », *Journal of the American Statistical Association*, 64 (328), 1969.
