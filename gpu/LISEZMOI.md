# Carte graphique : les cahiers de mission, puis un modèle de langage ouvert

## Les cahiers des missions 11 et 12 (Colab)

| Cahier | Mission | Carte graphique |
|---|---|---|
| `mission_11_reseau.ipynb` | un premier réseau de neurones | inutile : quelques secondes sur processeur |
| `mission_12_textes.ipynb` | ajuster un transformeur sur les réclamations | nécessaire : *Exécution → Modifier le type d'exécution → GPU T4* |

Marche à suivre, la même pour les deux :
1. prenez l'archive `projet_vigie.zip` remise par le formateur (ne compressez pas votre dossier : il contient `.venv`, trop lourd) ;
2. ouvrez le cahier dans Colab (colab.research.google.com → *Importer*) ;
3. déposez `projet_vigie.zip` dans le panneau *Fichiers*, puis lancez la première cellule ;
4. complétez les trous dans `vigie/mes_modeles/` avec l'éditeur de Colab (double-clic sur le fichier), lancez les tests depuis le cahier ;
5. à la fin, la dernière cellule télécharge votre fichier : remettez-le dans votre projet.

PyTorch et transformers sont déjà installés dans Colab. Pour travailler sur votre poste : `pip install -r requirements-dl.txt`.

> **Colab et le site d'où vient le modèle sont des services externes : données fictives uniquement.**

**Sans réseau ou sans carte graphique.** La mission 11 se fait sur n'importe quel poste où PyTorch est installé.
Pour la mission 12, les trous 1, 2, 5 et 6 se font sans PyTorch, et les prédictions du transformeur sont fournies
(`ateliers/tests/reference/mission_12_predictions_test.csv.gz`) pour travailler les questions.

# Faire tourner un modèle de langage ouvert

Le projet parle à n'importe quel serveur compatible avec l'API « chat completions » d'OpenAI. Trois variables suffisent :

```
VIGIE_LLM_URL      adresse du serveur, terminée par /v1
VIGIE_LLM_CLE      clé ou jeton (vide pour un Ollama local)
VIGIE_LLM_MODELE   nom du modèle servi
```

Windows (PowerShell) : `$env:VIGIE_LLM_URL="..."` — macOS, Linux : `export VIGIE_LLM_URL="..."`

Vérifier : `python -m vigie tester-llm` (affiche les modèles servis et une réponse), puis `python -m vigie classer --moteur api --n 50`.

> **Tous ces serveurs sauf le dernier sont externes : données fictives uniquement.**

## Option A — Point d'accès RunPod (recommandé pour la séance)

1. Console RunPod → Serverless → nouveau point d'accès à partir du modèle « vLLM » du Hub.
2. Renseigner le modèle Hugging Face à servir (variable `MODEL_NAME`) et choisir une carte dont la mémoire suffit.
3. Régler **1 worker maximum** et un **délai d'inactivité court** : la facturation court à la seconde tant qu'un worker
   tourne, démarrage à froid et délai d'inactivité compris.
4. L'adresse est `https://api.runpod.ai/v2/<ENDPOINT_ID>/openai/v1` ; la clé est votre clé d'API RunPod.
5. `python -m vigie tester-llm` : le nom à mettre dans `VIGIE_LLM_MODELE` est l'un de ceux que la commande affiche.

Le premier appel après une pause peut prendre une à plusieurs minutes (démarrage à froid) : lancez un appel dix minutes
avant l'atelier. Le client attend jusqu'à 120 secondes et réessaie trois fois.

### Donner l'accès aux participants sans donner votre clé
Votre clé RunPod ouvre votre compte : ne la distribuez pas. Lancez le relais fourni sur votre poste (ou sur un serveur à vous) :

```
export RELAIS_CIBLE_URL="https://api.runpod.ai/v2/<ENDPOINT_ID>/openai/v1"
export RELAIS_CIBLE_CLE="<votre clé RunPod>"
export RELAIS_JETONS="groupe-a-7f3k,groupe-b-9x2m"
python gpu/relais_api.py --port 8080
```

Chaque participant utilise `VIGIE_LLM_URL=http://<votre-machine>:8080/v1` et son jeton comme clé. Le relais plafonne la
longueur des réponses (400 jetons) et le nombre d'appels par jeton (500), et n'enregistre aucun contenu.
Le poste du formateur et ceux des participants doivent être sur le même réseau, et le pare-feu doit laisser passer le port.

## Option B — GPU gratuite d'un cahier en ligne (secours, démonstration)

`gpu/colab_modele_ouvert.ipynb` installe Ollama dans un cahier Colab avec GPU, télécharge un modèle et classe les
réclamations depuis le cahier. La GPU gratuite n'est pas garantie : elle peut être indisponible ou coupée en cours de
séance. À réserver à ce qui n'est pas critique.

## Option C — Ollama sur un poste

`ollama pull <modèle>` puis `VIGIE_LLM_URL=http://localhost:11434/v1`, `VIGIE_LLM_CLE` vide. Sans carte graphique, un
petit modèle répond en plusieurs secondes par réclamation : suffisant pour dix exemples, pas pour trois cents.

## Option D — Machine interne (la seule pour des données réelles)

Même principe que l'option C, sur une machine de l'organisme, une fois les accords nécessaires obtenus. À vérifier
**avant** de la promettre : selon la carte graphique de la machine, l'accélération n'est pas acquise ; le modèle peut
tourner sur le processeur, lentement. Faire un essai chronométré sur dix réclamations.

## Quel modèle ?

Les noms changent vite : vérifiez-les sur Hugging Face et sur ollama.com/library le jour où vous configurez.

| Carte | Ordre de grandeur | Exemples à vérifier |
|---|---|---|
| 24 Go et plus (RunPod) | modèle d'environ 24 milliards de paramètres | Mistral Small (licence Apache 2.0) |
| 15-16 Go (Colab) | 8 à 12 milliards de paramètres, quantifié | Mistral Nemo, Gemma, Qwen |
| Processeur seul | 1 à 4 milliards de paramètres | petits modèles Gemma, Qwen, Phi |

Critères de choix pour ce cas d'usage : bonne tenue en français, respect d'un format JSON, licence compatible avec
l'usage visé. Mesurez sur les 300 réclamations de test plutôt que de vous fier à un classement.

## Ce qui a été testé et ce qui ne l'a pas été

Testé automatiquement (`tests/test_modeles.py`) : le client, les réessais, le cache, l'analyse des réponses mal formées,
le refus d'envoi sans confirmation, le relais — contre un faux serveur local.
**Non testé pendant la préparation du projet** : un vrai point d'accès RunPod, le cahier Colab, Ollama, la machine interne.
Faites un essai complet avant la séance.
