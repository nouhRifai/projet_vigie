# Fiche 07 — Classer du texte libre avec un modèle de langage

**En une phrase.** Un modèle de langage classe des réclamations sans exemple préalable, à condition de lui imposer une
liste de catégories, de vérifier sa réponse et de le comparer à une référence simple.

## Principe
- **Classement « zéro exemple »** : on décrit les catégories dans la demande ; le modèle n'a jamais vu nos textes.
- **Sortie structurée** : on exige un objet JSON, on l'extrait, et on **refuse toute catégorie hors liste** (« Non classé »).
  Un modèle peut inventer : le code ne lui fait pas confiance.
- **Température 0** et **cache** : la même question donne la même réponse et ne coûte qu'une fois.
- **API compatible OpenAI** : le même code appelle un point d'accès RunPod, un Ollama local ou sur Colab, ou un serveur interne.

## Toujours comparer à une référence
| Méthode | Besoin | Sur les données de la formation |
|---|---|---|
| Mots-clés (simulateur) | écrire les règles | environ 91 % d'exactitude |
| TF-IDF + régression logistique | des réclamations déjà classées | environ 65 % avec 30 exemples, 89 % avec 100, 95 % avec 600 |
| Modèle de langage | aucun exemple, un serveur avec GPU | à mesurer en séance sur votre point d'accès |

La question utile n'est pas « le modèle de langage est-il bon ? » mais « combien d'exemples classés à la main faut-il
pour qu'un modèle simple fasse aussi bien, et qu'est-ce qui coûte le moins ? ». Les textes de la formation sont fabriqués
à partir de gabarits : ils sont plus faciles à classer que de vraies réclamations.

## Où faire tourner le modèle
Un modèle ouvert de quelques milliards de paramètres demande une carte graphique. Trois options, de la plus simple à la
plus souveraine : GPU gratuite d'un cahier en ligne (démonstration), point d'accès loué à la seconde (formation, essais),
serveur interne (seule option pour des réclamations réelles). Voir `gpu/LISEZMOI.md`.

## Limites
Le modèle peut se tromper avec assurance, suivre une consigne cachée dans le texte d'une réclamation, ou changer de
comportement d'une version à l'autre : on fige le nom du modèle et on réévalue à chaque changement.
`classer()` refuse d'envoyer quoi que ce soit sans la confirmation `donnees_fictives=True`.

## Dans le projet
`vigie/modeles/client_llm.py`, commandes `python -m vigie tester-llm` et `python -m vigie classer --moteur api`.
Mission 12 (`vigie/mes_modeles/textes.py`) : entre le comptage de mots et le modèle de langage par API, une troisième
voie, le transformeur pré-entraîné qu'on ajuste soi-même sur des exemples classés. Voir la fiche 12.

## Références
Documentation de vLLM et d'Ollama (API compatible OpenAI) ; guide utilisateur de scikit-learn, « Working with text data ».
