"""Génère les données FICTIVES des ateliers de prédiction (graine fixe, résultat reproductible).

    python scripts/generer_donnees_modeles.py

- donnees/prevoyance_sociale/audits_dossiers.csv : résultat d'audits passés sur un échantillon de dossiers maladie
  (étiquette « irrégulier » pour entraîner le score de risque).
- donnees/reclamations_texte.csv : réclamations en texte libre, avec leur catégorie (pour évaluer un classement).

Rien ici ne décrit une situation réelle : les irrégularités suivent une règle cachée écrite ci-dessous.
"""
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
PS = RACINE / "donnees" / "prevoyance_sociale"
rng = np.random.default_rng(2026)

# ------------------------------------------------------------------ 1. audits de dossiers maladie
d = pd.read_csv(PS / "dossiers_maladie.csv", parse_dates=["date_soins", "date_depot", "date_remboursement"])
d = d[d.statut == "Remboursé"].copy()
med_type = d.groupby("type_acte").montant_engage_dh.transform("median")
cles = ["id_adherent", "id_prestataire", "date_soins", "montant_engage_dh"]
bareme = (d.montant_rembourse_dh - d.montant_engage_dh * d.taux_bareme) > 1
double = d.sort_values("date_depot").duplicated(cles, keep="first").reindex(d.index) & (d.id_prestataire != "(inconnu)")
atypique = d.id_prestataire == "PR0183"
nb_prest = d.groupby("id_adherent").id_prestataire.transform("nunique")
dimanche = d.date_soins.dt.dayofweek == 6
depot_tardif = (d.date_depot - d.date_soins).dt.days > 45
cher = d.montant_engage_dh / med_type > 2
rond = d.montant_engage_dh % 100 == 0
# règle cachée : des facteurs qui se cumulent, plus du hasard (un auditeur ne trouve pas tout, et pas toujours pareil)
latent = (-5.3 + 1.9 * dimanche + 1.6 * cher + 1.3 * depot_tardif + 1.0 * (nb_prest >= 7) + 1.5 * (dimanche & rond)
          + 1.0 * (rond & cher))
proba = 1 / (1 + np.exp(-latent))
irregulier = (rng.random(len(d)) < proba) | bareme | double | (atypique & (rng.random(len(d)) < 0.85))
motif = np.select([bareme, double, irregulier], ["Barème dépassé", "Double remboursement", "Acte non justifié"], default="")

auditable = d[d.date_soins < "2026-04-01"]
aleatoire = auditable.sample(9000, random_state=1).index
reste = auditable.drop(aleatoire)
cible = reste.sort_values("montant_engage_dh", ascending=False).head(6000).sample(1500, random_state=2).index
audits = pd.DataFrame({
    "id_dossier": d.loc[aleatoire.append(cible), "id_dossier"].values,
    "mode_selection": ["Aléatoire"] * len(aleatoire) + ["Ciblé"] * len(cible),
    "irregulier": irregulier.loc[aleatoire.append(cible)].astype(int).values,
    "motif": pd.Series(motif, index=d.index).loc[aleatoire.append(cible)].values,
})
audits["date_audit"] = (d.set_index("id_dossier").loc[audits.id_dossier, "date_remboursement"].values
                        + pd.to_timedelta(rng.integers(30, 150, len(audits)), unit="D"))
audits = audits.sort_values("id_dossier").reset_index(drop=True)
audits.to_csv(PS / "audits_dossiers.csv", index=False)
print(f"audits : {len(audits)} dossiers, {audits.irregulier.mean():.1%} d'irréguliers "
      f"(aléatoire {audits[audits.mode_selection == 'Aléatoire'].irregulier.mean():.1%}, "
      f"ciblé {audits[audits.mode_selection == 'Ciblé'].irregulier.mean():.1%}) ; population entière {irregulier.mean():.1%}")

# ------------------------------------------------------------------ 2. réclamations en texte libre
MODELES = {
    "Délai de remboursement": [
        "J'ai déposé mon dossier de {acte} il y a {n} {unite} et je n'ai toujours rien reçu.",
        "Cela fait {n} {unite} que j'attends le remboursement de mes frais de {acte}. Personne ne me répond.",
        "Dossier de {acte} déposé le mois de {mois}, toujours pas de virement. Combien de temps faut-il encore attendre ?",
        "Mon remboursement traîne depuis {n} {unite}. J'ai avancé les frais de {acte} et j'en ai besoin.",
        "Aucune nouvelle de mon dossier maladie depuis {n} {unite}, malgré {k} relances au guichet.",
    ],
    "Refus de prise en charge": [
        "La mutuelle refuse de prendre en charge mon {acte} alors que j'ai fourni toutes les pièces.",
        "On m'a notifié un rejet de mon dossier de {acte} sans aucune explication valable.",
        "Ma demande de prise en charge pour une {acte} a été refusée au motif que l'acte ne serait pas couvert. Je conteste.",
        "Dossier rejeté pour pièce manquante alors que l'ordonnance était jointe. Je demande le réexamen de ma demande.",
        "Refus d'accord préalable pour {acte} : je ne comprends pas cette décision.",
    ],
    "Montant remboursé contesté": [
        "J'ai payé {m} DH pour {acte} et on ne m'a remboursé que {r} DH. Le taux appliqué n'est pas le bon.",
        "Le montant remboursé pour ma {acte} est très inférieur à ce que prévoit le barème.",
        "Remboursement de {r} DH seulement sur une facture de {m} DH : je demande le détail du calcul.",
        "On m'a appliqué un taux de remboursement plus bas que celui de mon contrat pour {acte}.",
        "Erreur sur le montant versé : il manque une partie du remboursement de ma facture de {acte}.",
    ],
    "Retard de liquidation de pension": [
        "J'ai déposé ma demande de pension de retraite il y a {n} {unite} et elle n'est toujours pas liquidée.",
        "Je suis à la retraite depuis {mois} et je n'ai encore touché aucune pension. Mon dossier est complet.",
        "Ma demande de pension de réversion après le décès de mon époux est en instance depuis {n} {unite}.",
        "Dossier de retraite déposé depuis {n} {unite}, on me dit toujours qu'il est en cours de traitement.",
        "Toujours sans pension {n} {unite} après mon départ à la retraite. Je n'ai plus de revenu.",
    ],
    "Montant de pension contesté": [
        "Le montant de ma pension ne correspond pas à mes {a} années de cotisation.",
        "Ma pension a été calculée sur {a} années alors que j'ai cotisé plus longtemps. Je demande un recalcul.",
        "Je conteste le salaire de référence retenu pour le calcul de ma pension de retraite.",
        "Des périodes de travail n'ont pas été prises en compte dans ma pension : il manque plusieurs années validées.",
        "La pension qu'on me verse est inférieure à l'estimation que la caisse m'avait remise.",
    ],
    "Pension suspendue": [
        "Ma pension n'a pas été versée ce mois-ci, sans aucun préavis.",
        "Le paiement de ma pension est suspendu depuis {n} {unite} alors que j'ai envoyé mon certificat de vie.",
        "On a arrêté de me verser ma retraite. On me réclame un certificat de vie que j'ai déjà déposé.",
        "Pension bloquée depuis {mois} : la banque dit n'avoir rien reçu de la caisse.",
        "Ma mère, âgée, ne reçoit plus sa pension depuis {n} {unite}. Elle ne peut pas se déplacer pour le contrôle de vie.",
    ],
    "Défaut d'information": [
        "Impossible de joindre qui que ce soit au téléphone pour connaître l'état de mon dossier.",
        "Je n'ai jamais reçu ma carte d'adhérent ni le règlement de la mutuelle.",
        "Personne n'a su m'expliquer quelles pièces fournir. On m'a fait revenir {k} fois.",
        "Aucune réponse à mes {k} courriers. Je demande simplement un relevé de mes droits.",
        "Le site ne fonctionne pas et l'agence ne donne aucune information sur mes cotisations.",
    ],
}
ACTES = ["hospitalisation", "radiologie", "soins dentaires", "consultation", "analyses de laboratoire", "optique", "pharmacie", "chirurgie"]
MOIS = ["janvier", "mars", "mai", "juin", "septembre", "novembre"]
DEBUTS = ["", "", "Bonjour, ", "Madame, Monsieur, ", "Bonjour. ", "A qui de droit, ", "URGENT. "]
FINS = ["", "", " Merci de faire le nécessaire.", " Je vous prie d'intervenir.", " Cordialement.", " J'attends une réponse rapide.",
        " Je me réserve le droit de saisir qui de droit.", " Merci."]
GRAVES = [" Je suis sans ressources.", " Je suis hospitalisé et je ne peux plus payer mes soins.", " J'ai dû emprunter pour payer.",
          " Je suis une personne âgée et malade."]
ORGANISMES = [f"M{i:02d}" for i in range(1, 11)] + ["CAR"]
RETRAITE = {"Retard de liquidation de pension", "Montant de pension contesté", "Pension suspendue"}


def abimer(t: str) -> str:
    """Rend le texte moins propre : minuscules, accents oubliés, abréviations, ponctuation."""
    if rng.random() < 0.25:
        t = t.lower()
    if rng.random() < 0.25:
        t = t.translate(str.maketrans("éèêàùç", "eeeauc"))
    if rng.random() < 0.15:
        t = t.replace("remboursement", "rembst").replace("dossier", "dossier n°" + str(rng.integers(10000, 99999)))
    if rng.random() < 0.10:
        t = t.replace(".", " !!")
    return t


lignes = []
cats = list(MODELES)
poids = np.array([0.24, 0.13, 0.15, 0.14, 0.10, 0.10, 0.14])
for i in range(900):
    cat = rng.choice(cats, p=poids)
    n = int(rng.choice([3, 4, 5, 6, 8, 10, 14]))
    unite = "mois" if rng.random() < 0.7 else "semaines"
    m = int(rng.choice([450, 800, 1200, 2500, 6000, 15000]))
    champs = dict(acte=rng.choice(ACTES), n=n, unite=unite, mois=rng.choice(MOIS), k=int(rng.integers(2, 6)),
                  m=m, r=int(m * rng.choice([0.2, 0.3, 0.45])), a=int(rng.integers(18, 38)))
    texte = rng.choice(MODELES[cat]).format(**champs)
    if rng.random() < 0.12:                                    # réclamation à deux motifs : le premier reste le principal
        autre = rng.choice([c for c in cats if c != cat and (c in RETRAITE) == (cat in RETRAITE)])
        texte += " Par ailleurs, " + rng.choice(MODELES[autre]).format(**champs).lower()
    grave = rng.random() < 0.15
    urgence = "Haute" if grave or (unite == "mois" and n >= 8 and cat in ("Délai de remboursement", "Retard de liquidation de pension", "Pension suspendue")) else "Normale"
    texte = abimer(rng.choice(DEBUTS) + texte + (rng.choice(GRAVES) if grave else "") + rng.choice(FINS))
    org = "CAR" if cat in RETRAITE else (rng.choice(ORGANISMES[:10]) if cat != "Défaut d'information" else rng.choice(ORGANISMES))
    date = pd.Timestamp("2025-10-01") + pd.Timedelta(days=int(rng.integers(0, 360)))
    lignes.append((f"RT{i + 1:04d}", date.date().isoformat(), org, texte, cat, urgence))
rec = pd.DataFrame(lignes, columns=["id_reclamation", "date_reception", "code_organisme", "texte", "categorie", "urgence"])
rec.to_csv(RACINE / "donnees" / "reclamations_texte.csv", index=False)
print(f"réclamations : {len(rec)} textes, {rec.categorie.nunique()} catégories, {(rec.urgence == 'Haute').mean():.0%} urgentes")
print(rec.sample(4, random_state=0).texte.to_string())
