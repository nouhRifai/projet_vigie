# Fiche 08 — Collecter des données publiques et les rendre utilisables

**En une phrase.** Une publication officielle en PDF devient une table exploitable en trois gestes : collecter poliment,
garder la provenance, nettoyer en vérifiant un total.

## Principe
1. **Collecter** : ne prendre que ce qui est publié pour être lu, lire `robots.txt`, s'identifier (User-Agent), espacer
   les requêtes, ne pas retélécharger ce qu'on a déjà (cache).
2. **Tracer** : pour chaque fichier, l'adresse, la date de collecte et l'empreinte SHA-256 (`provenance.json`). Un
   chiffre qui entre dans une analyse doit pouvoir être retrouvé dans sa source.
3. **Extraire** : `pdfplumber` détecte les tableaux d'un PDF qui contient du texte ; `pandas.read_excel` lit un classeur.
4. **Nettoyer** : en-têtes, espaces de milliers, virgules décimales, pourcentages, parenthèses pour les négatifs (`vers_nombre`).
5. **Vérifier** : la somme des lignes doit redonner la ligne « Ensemble ». C'est le test de l'extraction.

## Exemples de sources publiques
Les rapports annuels du secteur de la prévoyance sociale sont publiés sur le portail national de données ouvertes
(data.gov.ma, jeu « Rapport annuel du secteur de la prévoyance sociale ») et sur le site de l'Autorité. L'atelier se fait
d'abord hors ligne sur `donnees/publications/bulletin_statistique_fictif.pdf`, un document fabriqué pour la formation.

## Limites
Un PDF scanné est une image : il faut une reconnaissance de caractères, avec ses erreurs. Les tableaux sur plusieurs
pages ou à cellules fusionnées demandent une reprise à la main. Collecter les pages d'un site (prix, réseaux d'agences)
est un autre sujet, avec ses conditions d'utilisation et son cadre juridique : voir `OUVERTURES.md`.

## Dans le projet
`vigie/collecte/publications.py`, commande `python -m vigie collecter <adresse>`.

## Références
RFC 9309, « Robots Exclusion Protocol » (2022) ; documentation de pdfplumber.
