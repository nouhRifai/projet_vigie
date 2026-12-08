"""Fabrique une publication statistique FICTIVE (PDF + Excel) pour l'atelier de collecte hors ligne.

    python scripts/generer_publication_fictive.py
"""
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

DOSSIER = Path(__file__).resolve().parents[1] / "donnees" / "publications"
DOSSIER.mkdir(parents=True, exist_ok=True)

regimes = [["Régime", "Cotisants (milliers)", "Pensionnés (milliers)", "Cotisations (MDH)", "Prestations (MDH)", "Rapport démographique"],
           ["Régime A", "1 245,3", "612,8", "28 410", "31 975", "2,0"],
           ["Régime B", "3 880,1", "745,2", "36 120", "29 640", "5,2"],
           ["Régime C", "512,6", "148,9", "7 905", "8 330", "3,4"],
           ["Régime D", "96,4", "71,5", "2 140", "3 015", "1,3"],
           ["Ensemble", "5 734,4", "1 578,4", "74 575", "72 960", "3,6"]]
mutuelles = [["Exercice", "Adhérents (milliers)", "Cotisations (MDH)", "Prestations (MDH)", "Prestations / cotisations"],
             ["2021", "1 512", "4 120", "3 502", "85,0 %"], ["2022", "1 548", "4 310", "3 750", "87,0 %"],
             ["2023", "1 590", "4 495", "4 046", "90,0 %"], ["2024", "1 633", "4 702", "4 373", "93,0 %"],
             ["2025", "1 671", "4 888", "4 644", "95,0 %"]]

styles = getSampleStyleSheet()
style_table = TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B4F6C")),
                          ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTSIZE", (0, 0), (-1, -1), 8), ("ALIGN", (1, 1), (-1, -1), "RIGHT")])
doc = SimpleDocTemplate(str(DOSSIER / "bulletin_statistique_fictif.pdf"), pagesize=A4, title="Bulletin statistique fictif")
doc.build([
    Paragraph("Bulletin statistique de la prévoyance sociale — document FICTIF", styles["Title"]),
    Paragraph("Document fabriqué pour une formation. Les régimes, les chiffres et l'éditeur n'existent pas.", styles["Normal"]),
    Spacer(1, 14), Paragraph("Tableau 1 — Indicateurs des régimes de retraite, exercice 2025", styles["Heading3"]),
    Table(regimes, style=style_table), Spacer(1, 18),
    Paragraph("Tableau 2 — Mutuelles : évolution 2021-2025", styles["Heading3"]), Table(mutuelles, style=style_table),
])
with pd.ExcelWriter(DOSSIER / "bulletin_statistique_fictif.xlsx") as xl:
    pd.DataFrame(regimes).to_excel(xl, sheet_name="Retraite", index=False, header=False)
    pd.DataFrame(mutuelles).to_excel(xl, sheet_name="Mutuelles", index=False, header=False)
print("écrit :", *(f.name for f in sorted(DOSSIER.glob("bulletin*"))))
