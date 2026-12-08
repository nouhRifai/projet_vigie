# Programme — Python pour l'analyse de données de contrôle

**Format.** Cinq jours, un projet unique (« Vigie ») que chaque participant étend. Théorie en capsules courtes, suivies
de pratique : environ trois heures d'atelier par jour. Jupyter sert de bac à sable ; ce qui est validé entre dans le
projet sous forme de code testé.

**Public.** Agents métier du contrôle. **Prérequis.** Le cahier de préparation (environ 4 heures ; sa troisième partie,
facultative, est vivement conseillée).

**Ce que couvre le programme demandé.**

| Objectif du plan de formation | Où il est traité |
|---|---|
| Comprendre les bases de Python et manipuler des données | préparation, jour 1 matin, tous les ateliers |
| Créer des fonctions et modules, automatiser des tâches simples | jours 1 à 3 : classes, registre, moteur, ligne de commande, paramètres ; jour 5 : tests |
| Exploiter et préparer les données pour le contrôle | jour 2 : contrat de données, jointures, rapprochement mesuré, recalcul |
| Réaliser des analyses orientées contrôle et détection des risques | jours 2 à 4 : contrôles, délais censurés, provisions, score de risque, réseaux de neurones, textes |
| Analyser et visualiser des données | cahiers du bac à sable, jours 4 et 5 |
| Concevoir des tableaux de bord de reporting décisionnel | jour 5 : application Streamlit, export Excel |
| Valoriser les résultats des travaux de contrôle | jour 5 : classeur, manifeste, présentation d'un contrôle ou d'un modèle |

**Les missions.** Chacune a un socle (pour tous), un niveau 2 (pour la majorité) et une extension (pour les plus
rapides). Les tests disent quand c'est terminé : voir `ateliers/LISEZMOI.md`.

## Jour 1 — Les fondations : Python et le projet
| Horaire | Contenu |
|---|---|
| 09:00 | Cadre : données fictives, règle sur l'IA, ce qu'on emporte |
| 09:20 | **Remise à niveau guidée** : lire du code pandas (cahier 01, sections 1 à 4) |
| 10:45 | Capsule — pourquoi des classes ; lecture guidée de `controle.py` et de `RET-01` |
| 11:45 | Visite du projet : campagne en ligne de commande, classeur Excel, tableau de bord, paramètres |
| 14:00 | Capsule — se faire aider par un assistant IA sans rien divulguer ; démonstration de `decrire` |
| 14:25 | **Atelier** — mission 1 (MUT-08), socle |
| 15:40 | **Atelier** — mission 1, niveau 2 |
| 16:30 | Tour de table |

Livrable : un premier contrôle ajouté au projet et validé par un test automatique.

## Jour 2 — Exploiter et préparer les données pour le contrôle
| Horaire | Contenu |
|---|---|
| 09:00 | Retour sur le jour 1 ; capsule — contrat et qualité des données |
| 09:45 | Jointures validées, doublons (RET-01, RET-04) |
| 10:35 | Agréger, comparer au sein d'un groupe, recalculer, réconcilier (RET-05, RET-07) |
| 11:20 | **Ateliers** — missions 2 (RET-09) et 3 (RET-10) |
| 14:00 | Capsule — rapprocher sans identifiant : blocage, plusieurs similarités, vérité terrain, précision et rappel, coût d'une erreur, premier modèle appris |
| 14:35 | **Atelier** — mission 9 : rapprocher un registre de décès, et mesurer ce rapprochement |
| 16:30 | Mise en commun |

Livrables : RET-09 et RET-10 validés par leurs tests ; un rapprochement dont on connaît la précision et le rappel.

## Jour 3 — Analyses de contrôle et détection des risques
| Horaire | Contenu |
|---|---|
| 09:00 | Retour sur le jour 2 ; indicateur, référence, statistiques robustes (MUT-01, MUT-03, MUT-06) |
| 09:40 | Délais censurés (Kaplan-Meier) et provision a posteriori (Chain Ladder) : une estimation se juge sur ce qui arrive ensuite |
| 10:35 | **Ateliers** — missions 4 (MUT-09) et 5 (RET-11) |
| 11:35 | Capsule — apprendre des audits passés : formuler, étiquettes non biaisées, variables sans fuite, découper en trois dans le temps |
| 14:00 | **Atelier** — mission 10, partie A : variables, découpage, ligne de base des règles, fuite |
| 14:55 | Capsule — arbres et boosting, mesurer un phénomène rare, incertitude d'une mesure, régler sur la validation, calibrer ; tester, tracer, automatiser |
| 15:40 | **Atelier** — mission 10, partie B : régler, mesurer, choisir un seuil ; écrire un test |
| 16:35 | Mise en commun |

Livrables : MUT-09 et RET-11 ; un score de risque comparé aux règles ; un test écrit par vous.

## Jour 4 — Prédire, classer, collecter
| Horaire | Contenu |
|---|---|
| 09:00 | Retour sur le jour 3 ; capsule — du neurone au réseau : perte, gradient, époque, sur-apprentissage, arrêt précoce |
| 09:55 | **Atelier** — mission 11 : un premier réseau de neurones, le défaut de versement des employeurs |
| 11:10 | Capsule — le texte : mots-clés, TF-IDF, transformeur pré-entraîné, ajustement ; modèle de langage par API ; garde-fous |
| 11:50 | **Atelier** — mission 12, partie A : découper par formulation, lignes de base |
| 14:00 | **Atelier** — mission 12, partie B : ajuster un transformeur sur carte graphique (Colab), courbe d'apprentissage, lecture des erreurs |
| 15:10 | Encadrer un modèle : fiche de modèle, réentraînement, décision humaine, données fictives sur service externe |
| 15:40 | Capsule — collecte de publications publiques ; **atelier** mission 7 |
| 16:25 | Mise en commun |

Livrables : un réseau entraîné et comparé à une méthode classique ; quatre approches de classement de textes
comparées ; une table vérifiée issue d'une publication.

## Jour 5 — Tableaux de bord et valorisation
| Horaire | Contenu |
|---|---|
| 09:00 | Retour sur le jour 4 ; capsule — écrire ses tests avec méthode : cas et valeurs limites, AAA, rouge-vert-remanier, tests de modèles |
| 09:45 | **Atelier** — mission 13 : RET-12 écrit à partir de ses tests ; trois tests de modèle |
| 11:05 | Visualiser pour décider ; le tableau de bord : lecture de `app.py` |
| 11:40 | **Atelier** — mission 8 : un onglet de plus, et l'onglet « Priorisation » enrichi |
| 14:00 | Du classeur à la note : constat, enjeu, limite, suite à donner ; préparation des présentations |
| 14:45 | Présentations : chaque participant présente un contrôle ou un modèle qu'il a ajouté (5 minutes) |
| 16:00 | Passer à de vraies données : cinq étapes ; ouvertures ; bilan |

Livrables : un onglet ajouté au tableau de bord ; la présentation d'un de vos travaux.

**Extension libre, du jour 3 au jour 5.** Mission 14 : mortalité observée et engagements du régime.

Toutes les données sont fictives ; tous les seuils sont pédagogiques.
