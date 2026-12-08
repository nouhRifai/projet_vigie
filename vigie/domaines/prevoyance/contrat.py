"""Contrat de données du domaine : ce que chaque table doit contenir pour que les contrôles soient fiables."""
from vigie.noyau.donnees import Table

CONTRAT = {
    "affilies": Table(cle="id_affilie", obligatoires=("id_employeur", "salaire_annuel_dh"),
                      dates=("date_naissance", "date_affiliation"), positives=("salaire_annuel_dh", "annees_validees")),
    "employeurs": Table(cle="id_employeur", obligatoires=("raison_sociale",)),
    "declarations_employeurs": Table(obligatoires=("id_employeur", "exercice", "cotisations_dues_dh"),
                                     dates=("date_limite_versement", "date_versement"),
                                     positives=("masse_salariale_declaree_dh", "cotisations_dues_dh", "cotisations_versees_dh")),
    "pensionnes": Table(cle="id_pensionne", obligatoires=("type_pension", "pension_mensuelle_dh", "statut_paiement"),
                        dates=("date_naissance", "date_demande", "date_liquidation", "date_dernier_certificat_vie",
                               "date_dernier_paiement"), positives=("pension_mensuelle_dh", "annees_validees")),
    "registre_deces_fictif": Table(cle="id_acte", obligatoires=("nom", "date_deces"), dates=("date_naissance", "date_deces")),
    "demandes_en_instance": Table(cle="id_demande", dates=("date_demande",)),
    "mutuelles": Table(cle="code_mutuelle"),
    "comptes_mutuelles": Table(obligatoires=("code_mutuelle", "exercice"),
                               positives=("cotisations_kdh", "prestations_kdh", "frais_gestion_kdh")),
    "prestataires_soins": Table(cle="id_prestataire"),
    "dossiers_maladie": Table(cle="id_dossier", obligatoires=("code_mutuelle", "id_adherent", "montant_engage_dh", "statut"),
                              dates=("date_soins", "date_depot", "date_remboursement"),
                              positives=("montant_engage_dh", "montant_rembourse_dh")),
    "provisions_declarees": Table(cle="code_mutuelle", dates=("date_arrete",)),
}
