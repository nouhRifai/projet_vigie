# Ouvertures — ce que la formation n'a pas le temps de couvrir

Pour chaque piste : à quoi elle sert en contrôle, par où commencer, et ce qu'il faut savoir avant de s'y engager.

## Données et volume
- **DuckDB** : un moteur SQL qui lit directement des CSV et des fichiers Parquet de plusieurs gigaoctets, sans serveur.
  À regarder dès qu'un fichier ne tient plus confortablement dans pandas.
- **Polars** : une alternative à pandas, plus rapide et plus stricte sur les types. Utile sur de gros volumes ; pandas
  reste la langue commune.
- **Parquet** : un format de fichier typé et compressé. Remplace avantageusement le CSV entre deux étapes d'un traitement.

## Qualité et rapprochement
- **Pointblank**, **pandera** : décrire un contrat de données et obtenir un rapport de validation lisible.
- **Splink** : rapprochement probabiliste de fichiers sans identifiant, selon le modèle de Fellegi et Sunter (fiche 03).

## Prédiction
- **LightGBM, XGBoost, CatBoost** : les implémentations de référence du gradient boosting, pour aller au-delà de scikit-learn.
- **Modèles pré-entraînés pour données tabulaires** (famille TabPFN) : une piste de recherche active sur de petits jeux de données.
- **Explicabilité** (valeurs de Shapley, bibliothèque shap) : expliquer pourquoi un dossier précis a un score élevé.
- **Séries temporelles** : prévoir cotisations et prestations, détecter une rupture. Commencer par des modèles simples
  (saisonnalité, lissage) avant tout modèle complexe.
- **Suivi de la dérive** : mesurer mois après mois si le modèle vieillit, et décider quand le réentraîner.
- **Réseaux sur des relations** (graphes) : adhérents et prestataires forment un réseau ; certains schémas ne se voient que là.

## Modèles de langage
- **Extraction d'informations** dans des documents (rapports, courriers, PDF scannés) avec sortie structurée.
- **Recherche augmentée (RAG)** : interroger une base documentaire interne (textes, circulaires, rapports) en citant les sources.
- **Agents** : un modèle qui enchaîne des outils (lancer un contrôle, lire un résultat, rédiger une note). Demande des
  garde-fous sérieux et une supervision humaine.
- **Adaptation légère d'un grand modèle** (LoRA) : la mission 12 ajuste un petit transformeur ; pour un grand modèle de
  langage, on n'ajuste qu'une fraction des poids. Rarement nécessaire avant d'avoir épuisé les consignes et les exemples.
- **Hébergement interne** : la condition pour traiter des données réelles. Matériel, gouvernance, journalisation : un projet à part entière.
- **Assistants de programmation intégrés à l'éditeur** : ils lisent le projet et lancent les tests. Très efficaces,
  mais ils voient les fichiers : données fictives ou modèle interne uniquement. `AGENTS.md` est écrit pour eux.

## Collecte
- **Collecte de pages web** (tarifs affichés, réseaux d'agences, mentions légales) : conditions d'utilisation des
  sites, droit des bases de données, protection des données personnelles à examiner avec le juridique avant toute collecte.
- **Interfaces de données ouvertes** (API) : toujours préférables à l'aspiration de pages quand elles existent.
- **Reconnaissance de caractères** pour les PDF scannés.

## Mise en production
- **Git** : historique, relecture, retour arrière. Le premier pas après la formation.
- **Ordonnancement** : relancer la campagne chaque mois sans intervention.
- **Base de données** plutôt que des fichiers ; droits d'accès ; journal d'audit.
- **Intégration continue** : les tests se lancent seuls à chaque modification.

## Méthode
- **Échantillonnage statistique** : extrapoler un taux d'anomalie avec un intervalle de confiance.
- **Loi de Benford** : un indice sur des montants, jamais une preuve, et pas sur n'importe quelles données.
- **Bilan actuariel complet** : le module `actuariat.py` du projet n'en montre que la mécanique.
