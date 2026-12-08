"""Export Excel d'une campagne : une feuille de synthèse, une feuille par contrôle en anomalie, le manifeste."""
from __future__ import annotations

from pathlib import Path

import pandas as pd


def exporter_excel(campagne, chemin):
    """chemin : un nom de fichier, ou un tampon en mémoire (io.BytesIO) pour un téléchargement."""
    if isinstance(chemin, (str, Path)):
        chemin = Path(chemin)
    synthese = campagne.synthese()
    with pd.ExcelWriter(chemin, engine="xlsxwriter") as xl:
        classeur = xl.book
        entete = classeur.add_format({"bold": True, "bg_color": "#0B4F6C", "font_color": "#FFFFFF", "border": 1})
        rouge = classeur.add_format({"bg_color": "#FBEDEA", "font_color": "#C8553D"})
        vert = classeur.add_format({"bg_color": "#E6F4F2", "font_color": "#2A9D8F"})
        montant = classeur.add_format({"num_format": "#,##0"})

        def ecrire(df: pd.DataFrame, feuille: str):
            df.to_excel(xl, sheet_name=feuille, index=False)
            ws = xl.sheets[feuille]
            for i, col in enumerate(df.columns):
                longueurs = df[col].map(lambda v: len(str(v)) if pd.notna(v) else 0)
                largeur = max(len(str(col)), int(longueurs.quantile(0.9)) if len(df) else 0) + 2
                ws.set_column(i, i, min(largeur, 60))
                ws.write(0, i, col, entete)
            ws.freeze_panes(1, 0)
            if len(df):
                ws.autofilter(0, 0, len(df), len(df.columns) - 1)
            return ws

        ws = ecrire(synthese, "Synthèse")
        if len(synthese):
            n, c = len(synthese), list(synthese.columns).index("statut")
            ws.conditional_format(1, c, n, c, {"type": "cell", "criteria": "==", "value": '"Conforme"', "format": vert})
            ws.conditional_format(1, c, n, c, {"type": "cell", "criteria": "!=", "value": '"Conforme"', "format": rouge})
            e = list(synthese.columns).index("enjeu_dh")
            ws.set_column(e, e, 16, montant)
        for r in campagne.resultats:
            if r.nb:
                ecrire(r.anomalies, r.code[:31])
        m = campagne.manifeste()
        lignes = [(k, str(v)) for k, v in m.items() if k not in ("controles", "empreintes_sha256")]
        lignes += [(f"sha256 {f}", h) for f, h in m["empreintes_sha256"].items()]
        ecrire(pd.DataFrame(lignes, columns=["élément", "valeur"]), "Manifeste")
    return chemin
