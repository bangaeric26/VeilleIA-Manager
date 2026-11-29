
"""Étudiant 3 – Stockage des fiches (SQLite, inclus dans Python).

À faire : filtres (domaine, date, source), export CSV, gestion des doublons.
"""
import sqlite3
from dataclasses import fields
from pathlib import Path

from veille.models import Fiche

BASE = Path(__file__).parent.parent / "data" / "veille.db"
CHAMPS = [f.name for f in fields(Fiche)]


def _connexion(chemin: Path = BASE) -> sqlite3.Connection:
    con = sqlite3.connect(chemin)
    colonnes = ", ".join(f"{c} TEXT" for c in CHAMPS)
    con.execute(f"CREATE TABLE IF NOT EXISTS fiches (id INTEGER PRIMARY KEY, {colonnes})")
    return con


def sauvegarder(fiches: list[Fiche], chemin: Path = BASE) -> None:
    with _connexion(chemin) as con:
        # Une fiche par article : on remplace l'ancienne version au lieu de créer un doublon
        con.executemany("DELETE FROM fiches WHERE source = ?", [(f.source,) for f in fiches])
        con.executemany(
            f"INSERT INTO fiches ({', '.join(CHAMPS)}) VALUES ({', '.join('?' * len(CHAMPS))})",
            [tuple(f.en_dict().values()) for f in fiches],
        )


def lire_fiches(chemin: Path = BASE) -> list[Fiche]:
    with _connexion(chemin) as con:
        lignes = con.execute(f"SELECT {', '.join(CHAMPS)} FROM fiches").fetchall()
    return [Fiche(*ligne) for ligne in lignes]