"""Tableau de bord de la campagne de contrôle.     streamlit run vigie/restitution/app.py     (ou : python -m vigie app)

Toutes les données sont fictives. L'application ne calcule rien elle-même : elle affiche ce que produit le moteur.
"""
import io
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))

from vigie import JeuDeDonnees, Moteur  # noqa: E402
from vigie.__main__ import lire_parametres  # noqa: E402
from vigie.domaines import DOMAINES  # noqa: E402
from vigie.domaines.prevoyance.mutuelles import ratios  # noqa: E402
from vigie.domaines.prevoyance.retraite import delais_de_liquidation  # noqa: E402
from vigie.noyau.rapport import exporter_excel  # noqa: E402

BLEU, ROUGE, GRIS, VERT = "#0B4F6C", "#C8553D", "#8D99AE", "#2A9D8F"
st.set_page_config(page_title="Vigie — contrôle sur pièces", layout="wide")


@st.cache_resource(show_spinner="Exécution des contrôles…")
def executer(domaine: str):
    d = DOMAINES[domaine]
    jeu = JeuDeDonnees.charger(RACINE / "donnees" / d.dossier, d.contrat)
    return jeu, Moteur(jeu).lancer(domaine=domaine, parametres=lire_parametres(None))


def dh(x) -> str:
    return "—" if x is None or pd.isna(x) else f"{x / 1e6:,.1f} MDH".replace(",", " ").replace(".", ",")


domaine = st.sidebar.selectbox("Domaine", list(DOMAINES), format_func=lambda k: DOMAINES[k].libelle)
jeu, campagne = executer(domaine)
synthese = campagne.synthese()
st.sidebar.caption(f"{len(jeu.tables)} tables · {len(synthese)} contrôles · données fictives")

st.title(f"Contrôle sur pièces — {DOMAINES[domaine].libelle}")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Contrôles exécutés", len(synthese))
c2.metric("Contrôles en anomalie", int((synthese.statut == "Anomalies").sum()))
c3.metric("Anomalies à examiner", f"{int(synthese.nb_anomalies.sum()):,}".replace(",", " "))
c4.metric("Enjeu estimé", dh(synthese.enjeu_dh.sum(min_count=1)))
if (synthese.statut == "Erreur").any():
    st.error("Un contrôle n'a pas pu s'exécuter : " + " ; ".join(synthese[synthese.statut == "Erreur"].erreur))

noms = ["Synthèse", "Anomalies"] + (["Mutuelles", "Délais de liquidation", "Priorisation"] if domaine == "prevoyance" else [])
onglets = st.tabs(noms)

with onglets[0]:
    gauche, droite = st.columns([3, 2])
    graphe = synthese.sort_values("nb_anomalies")
    fig = px.bar(graphe, x="nb_anomalies", y="controle", orientation="h", color="gravite",
                 color_discrete_map={"Critique": ROUGE, "Élevée": "#F4A261", "Moyenne": GRIS, "Information": VERT},
                 labels={"nb_anomalies": "Anomalies", "controle": "", "gravite": "Gravité"}, title="Anomalies par contrôle")
    fig.update_layout(height=520, margin=dict(l=0, r=0, t=40, b=0))
    gauche.plotly_chart(fig)
    droite.dataframe(synthese[["code", "gravite", "statut", "nb_anomalies", "enjeu_dh"]], hide_index=True, height=520,
                     column_config={"enjeu_dh": st.column_config.NumberColumn("Enjeu (DH)", format="%.0f")})
    tampon = io.BytesIO()
    exporter_excel(campagne, tampon)
    st.download_button("Télécharger le classeur Excel", tampon.getvalue(), file_name=f"campagne_{domaine}.xlsx")

with onglets[1]:
    en_anomalie = [r for r in campagne.resultats if r.nb]
    if en_anomalie:
        code = st.selectbox("Contrôle", [r.code for r in en_anomalie],
                            format_func=lambda c: f"{c} — {campagne[c].nom} ({campagne[c].nb})")
        choix = campagne[code]
        st.caption(f"Gravité : {choix.gravite.libelle} · paramètres : {choix.parametres or 'aucun'} · enjeu estimé : {dh(choix.enjeu_dh)}")
        st.dataframe(choix.anomalies, hide_index=True)
    else:
        st.success("Aucune anomalie.")

if domaine == "prevoyance":
    with onglets[2]:
        r = ratios(jeu["comptes_mutuelles"])
        fig = px.line(r, x="exercice", y="prestations_sur_cotisations_pct", color="code_mutuelle", markers=True,
                      labels={"prestations_sur_cotisations_pct": "Prestations / cotisations (%)", "exercice": "Exercice", "code_mutuelle": "Mutuelle"},
                      title="Équilibre technique des mutuelles")
        fig.add_hline(y=100, line_dash="dash", line_color=ROUGE)
        fig.update_xaxes(dtick=1)
        st.plotly_chart(fig)
        st.dataframe(r[r.exercice == r.exercice.max()].drop(columns="exercice"), hide_index=True)

    with onglets[3]:
        delais = delais_de_liquidation(jeu)
        a, b = st.columns(2)
        a.metric("Délai médian, dossiers clos seulement", f"{delais['mediane_dossiers_clos_j']:.0f} jours")
        b.metric("Délai médian avec les demandes en instance", f"{delais['mediane_kaplan_meier_j']:.0f} jours",
                 delta=f"{delais['mediane_kaplan_meier_j'] - delais['mediane_dossiers_clos_j']:+.0f} j", delta_color="inverse")
        courbe = delais["courbe"].assign(pct=lambda x: 100 * x.encore_en_attente)
        fig = px.line(courbe[courbe.duree <= 365], x="duree", y="pct", line_shape="hv",
                      labels={"duree": "Jours depuis la demande", "pct": "Demandes encore en attente (%)"},
                      title="Part des demandes encore en attente (Kaplan-Meier)")
        fig.add_vline(x=90, line_dash="dash", line_color=ROUGE)
        fig.update_traces(line_color=BLEU)
        st.plotly_chart(fig)
        st.caption(f"{delais['nb_clos']} demandes liquidées et {delais['nb_en_instance']} en instance depuis juillet 2025. "
                   "Ignorer les demandes en instance sous-estime le délai.")

    with onglets[4]:
        fichier = RACINE / "resultats" / "priorisation_dossiers.csv"
        if fichier.exists():
            st.caption("Dossiers à vérifier en premier selon le score de risque. Le score ordonne une file d'attente ; il ne prouve rien.")
            st.dataframe(pd.read_csv(fichier), hide_index=True)
        else:
            st.info("Aucun score calculé. Lancez d'abord :  python -m vigie score")
