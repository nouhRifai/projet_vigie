# Conception du projet Vigie

**But.** Un projet unique, réutilisable après la formation, dans lequel un agent métier ajoute un contrôle en écrivant
une classe d'une vingtaine de lignes, seul ou avec un assistant IA, sans toucher au reste.

**Choix retenus (cadrage du 2 décembre 2026).**

| Sujet | Choix | Raison |
|---|---|---|
| Format | projet avec classes ; Jupyter comme bac à sable | on repart avec un outil, pas avec des cahiers |
| Périmètre | noyau commun + prévoyance sociale approfondie ; assurance en exemple d'extension | profondeur sur un métier |
| Bases de Python | pré-travail (cahiers J1 et J2) + demi-journée | ne pas y passer la formation |
| Pédagogie | squelette fourni, extension par les participants avec l'IA | arriver au métier dès le jour 1 |
| Assistant IA | aucun accord formel : rien n'est divulgué, on décrit le besoin, on comprend, on teste | prudence chez un régulateur |
| Prédiction | score tabulaire en local + modèle de langage ouvert par API | les deux familles utiles au contrôle |
| Hébergement du modèle | RunPod (API), Colab en secours, machine interne si elle est accordée | données fictives uniquement à l'extérieur |
| Collecte | publications officielles publiques | cadre juridique le plus sûr |
| Restitution | Streamlit + export Excel | tout reste dans le projet |
| Théorie | capsules de 15 minutes + une fiche par méthode | garder l'exigence académique sans cours magistral |

**Architecture.** Trois couches : `noyau` (classe `Controle`, registre, jeu de données, moteur, rapport) ne connaît aucun
métier ; `domaines` contient les règles ; `modeles`, `collecte` et `restitution` sont des modules indépendants qui
utilisent le noyau. Ajouter un contrôle ne modifie qu'un fichier ; ajouter un domaine ajoute un dossier et une ligne.

**Ce que le noyau garantit.** Un contrôle défaillant n'arrête pas la campagne (statut « Erreur ») ; un contrôle ne peut
pas modifier les données d'un autre (copie à l'accès) ; chaque campagne produit un manifeste (version, date, paramètres,
empreinte des fichiers) qui permet de la refaire à l'identique.

**Ce qui est volontairement absent.** Base de données, ordonnanceur, authentification, interface de saisie : ce sont des
sujets de mise en production, hors du périmètre de la formation. Voir `OUVERTURES.md`.
