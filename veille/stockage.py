
"""Étudiant 3 – Stockage des fiches (SQLite, inclus dans Python).

À faire : filtres (domaine, date, source), export CSV, gestion des doublons.
"""
import sqlite3
from contextlib import closing
from dataclasses import fields
from pathlib import Path

from veille.models import DOMAINES, Fiche

BASE = Path(__file__).parent.parent / "data" / "veille.db"
CHAMPS = [f.name for f in fields(Fiche)]


def _connexion(chemin: Path = BASE) -> sqlite3.Connection:
    con = sqlite3.connect(chemin)
    colonnes = ", ".join(f"{c} TEXT" for c in CHAMPS)
    with con:
        con.execute("BEGIN IMMEDIATE")
        con.execute(f"CREATE TABLE IF NOT EXISTS fiches (id INTEGER PRIMARY KEY, {colonnes})")
        if con.execute("PRAGMA user_version").fetchone()[0] == 0:
            categories = ", ".join("?" for _ in DOMAINES)
            con.execute(
                f"UPDATE fiches SET application = fonction, fonction = application "
                f"WHERE fonction IN ({categories})",
                DOMAINES,
            )
            con.execute("PRAGMA user_version = 1")
    return con


def sauvegarder(fiches: list[Fiche], chemin: Path = BASE, *, bilan=None) -> None:
    fiches = list({fiche.source: fiche for fiche in fiches}.values())
    with closing(_connexion(chemin)) as con, con:
        con.execute("BEGIN IMMEDIATE")
        if bilan is not None:
            con.execute("CREATE TABLE IF NOT EXISTS bilan (id INTEGER PRIMARY KEY, traites INTEGER, retenus INTEGER)")
            con.execute("INSERT OR REPLACE INTO bilan VALUES (1, ?, ?)",
                        (bilan["publications_collectees"], bilan["fiches_retenues"]))
        # Une fiche par article : on remplace l'ancienne version au lieu de créer un doublon
        con.executemany("DELETE FROM fiches WHERE source = ?", [(f.source,) for f in fiches])
        con.executemany(
            f"INSERT INTO fiches ({', '.join(CHAMPS)}) VALUES ({', '.join('?' * len(CHAMPS))})",
            [tuple(f.en_dict().values()) for f in fiches],
        )


def lire_tableau(chemin: Path = BASE):
    with closing(_connexion(chemin)) as con:
        con.execute("BEGIN")
        bilan = None
        if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='bilan'").fetchone():
            ligne = con.execute("SELECT traites, retenus FROM bilan WHERE id=1").fetchone()
            if ligne:
                bilan = dict(publications_collectees=ligne[0], fiches_retenues=ligne[1])
        lignes = con.execute(f"SELECT {', '.join(CHAMPS)} FROM fiches").fetchall()
    return [Fiche(*ligne) for ligne in lignes], bilan


def lire_fiches(chemin: Path = BASE) -> list[Fiche]:
    return lire_tableau(chemin)[0]
