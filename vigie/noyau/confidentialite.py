"""Demander de l'aide à un assistant IA sans rien divulguer.

Règle de la formation : on ne transmet à un assistant externe NI données, NI noms de colonnes, NI noms de tables.
SchemaAnonyme fabrique une description neutre d'un tableau (col_1 : date, col_2 : nombre...) à coller dans la demande,
puis retraduit le code reçu vers les vrais noms, localement.

    s = SchemaAnonyme.depuis(jeu["pensionnes"], alias_table="table_a")
    print(s.description())                  # à coller dans la demande
    code_reel = s.traduire(code_recu)       # sur le poste, jamais chez l'assistant
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import pandas as pd


def _nature(serie: pd.Series) -> str:
    if pd.api.types.is_datetime64_any_dtype(serie):
        return "date"
    if pd.api.types.is_bool_dtype(serie):
        return "booléen"
    if pd.api.types.is_integer_dtype(serie):
        return "nombre entier"
    if pd.api.types.is_numeric_dtype(serie):
        return "nombre décimal"
    n = serie.nunique(dropna=True)
    if n == len(serie.dropna()) and n > 1:
        return "texte, identifiant unique"
    if n <= 20:
        return f"texte, catégorie ({n} modalités)"
    return "texte libre"


@dataclass
class SchemaAnonyme:
    alias_table: str
    correspondance: dict[str, str]          # vrai nom -> alias
    natures: dict[str, str]                 # alias -> nature
    nb_lignes_ordre: str

    @classmethod
    def depuis(cls, df: pd.DataFrame, alias_table: str = "table_a") -> "SchemaAnonyme":
        corr = {col: f"col_{i}" for i, col in enumerate(df.columns, start=1)}
        natures = {}
        for col, alias in corr.items():
            nature = _nature(df[col])
            if df[col].isna().any():
                nature += ", peut être vide"
            natures[alias] = nature
        n = len(df)
        ordre = "moins de 10" if n < 10 else f"de l'ordre de {10 ** (len(str(n)) - 1):,}".replace(",", " ")
        return cls(alias_table, corr, natures, ordre)

    def description(self) -> str:
        """Texte à coller dans la demande : aucun vrai nom, aucune valeur, seulement la structure."""
        lignes = [f"DataFrame pandas « {self.alias_table} » ({self.nb_lignes_ordre} lignes) :"]
        lignes += [f"  - {alias} : {nature}" for alias, nature in self.natures.items()]
        return "\n".join(lignes)

    def vers_alias(self, df: pd.DataFrame) -> pd.DataFrame:
        """Le même tableau avec les noms neutres : pour tester en local le code reçu, tel qu'il a été écrit."""
        return df.rename(columns=self.correspondance)

    def traduire(self, code: str) -> str:
        """Remplace les alias par les vrais noms dans le code reçu de l'assistant."""
        inverse = {alias: vrai for vrai, alias in self.correspondance.items()}
        return re.sub(r"\bcol_\d+\b", lambda m: inverse.get(m.group(0), m.group(0)), code)

    def fuite(self, texte: str) -> list[str]:
        """Vrais noms de colonnes présents dans un texte : à appeler sur la demande AVANT de l'envoyer."""
        return [vrai for vrai in self.correspondance if re.search(rf"\b{re.escape(vrai)}\b", texte)]
