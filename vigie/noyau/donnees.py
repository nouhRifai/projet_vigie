"""Le jeu de données d'un contrôle et son contrat (ce que chaque table doit respecter)."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd


@dataclass(frozen=True)
class Table:
    """Contrat d'une table : clé, colonnes obligatoires, colonnes de dates, colonnes qui ne peuvent pas être négatives."""

    cle: str | None = None
    obligatoires: tuple[str, ...] = ()
    dates: tuple[str, ...] = ()
    positives: tuple[str, ...] = ()


class JeuDeDonnees:
    """Ensemble de tables (DataFrame) et de paramètres. jeu["pensionnes"] renvoie une copie : un contrôle ne peut pas
    abîmer les données d'un autre."""

    def __init__(self, tables: dict[str, pd.DataFrame], parametres: dict | None = None,
                 contrat: dict[str, Table] | None = None, source: Path | None = None):
        self._tables = dict(tables)
        self.parametres = dict(parametres or {})
        self.contrat = dict(contrat or {})
        self.source = source

    # ---------------------------------------------------------------- chargement
    @classmethod
    def charger(cls, dossier, contrat: dict[str, Table] | None = None) -> "JeuDeDonnees":
        """Lit tous les CSV du dossier (un fichier = une table) et le fichier parametres*.json s'il existe."""
        dossier = Path(dossier)
        if not dossier.is_dir():
            raise FileNotFoundError(f"dossier de données introuvable : {dossier}")
        contrat = contrat or {}
        tables = {}
        for f in sorted(dossier.glob("*.csv")):
            df = pd.read_csv(f)
            for col in contrat.get(f.stem, Table()).dates:
                if col in df.columns:
                    df[col] = pd.to_datetime(df[col], errors="coerce")
            tables[f.stem] = df
        parametres = {}
        for f in sorted(dossier.glob("parametres*.json")):
            parametres.update(json.loads(f.read_text(encoding="utf-8")))
        return cls(tables, parametres, contrat, source=dossier)

    # ---------------------------------------------------------------- accès
    def __getitem__(self, nom: str) -> pd.DataFrame:
        if nom not in self._tables:
            raise KeyError(f"table « {nom} » absente ; tables disponibles : {self.tables}")
        return self._tables[nom].copy()

    def __contains__(self, nom: str) -> bool:
        return nom in self._tables

    @property
    def tables(self) -> list[str]:
        return sorted(self._tables)

    @property
    def date_arrete(self) -> pd.Timestamp:
        if "date_arrete" not in self.parametres:
            raise KeyError("le paramètre « date_arrete » est absent du jeu de données")
        return pd.Timestamp(self.parametres["date_arrete"])

    def __repr__(self) -> str:
        return f"<JeuDeDonnees {len(self._tables)} tables, {sum(len(t) for t in self._tables.values()):,} lignes>"

    # ---------------------------------------------------------------- contrat
    def verifier_contrat(self) -> pd.DataFrame:
        """Écarts entre les données et le contrat. Un tableau vide signifie que le contrat est respecté."""
        ecarts = []

        def noter(table, regle, nb, detail=""):
            ecarts.append({"table": table, "regle": regle, "nb": int(nb), "detail": detail})

        for nom, t in self.contrat.items():
            if nom not in self._tables:
                noter(nom, "table absente", 1)
                continue
            df = self._tables[nom]
            absentes = [c for c in (*t.obligatoires, *t.dates, *t.positives, *([t.cle] if t.cle else []))
                        if c not in df.columns]
            if absentes:
                noter(nom, "colonne absente", len(absentes), ", ".join(dict.fromkeys(absentes)))
            if t.cle and t.cle in df.columns:
                if df[t.cle].isna().any():
                    noter(nom, "clé vide", df[t.cle].isna().sum(), t.cle)
                if df[t.cle].duplicated().any():
                    noter(nom, "clé en double", df[t.cle].duplicated().sum(), t.cle)
            for c in t.obligatoires:
                if c in df.columns and df[c].isna().any():
                    noter(nom, "valeur obligatoire manquante", df[c].isna().sum(), c)
            for c in t.positives:
                if c in df.columns and (df[c] < 0).any():
                    noter(nom, "valeur négative", (df[c] < 0).sum(), c)
        return pd.DataFrame(ecarts, columns=["table", "regle", "nb", "detail"])

    # ---------------------------------------------------------------- traçabilité
    def empreintes(self) -> dict[str, str]:
        """Empreinte SHA-256 de chaque fichier source : prouve sur quelles données la campagne a tourné."""
        if self.source is None:
            return {}
        return {f.name: hashlib.sha256(f.read_bytes()).hexdigest()
                for f in sorted(self.source.iterdir()) if f.suffix in (".csv", ".json")}
