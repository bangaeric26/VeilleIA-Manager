"""python demonstration.py — journal indépendant et application d’origine."""
import os
from functools import partial
from html import escape
from http.server import SimpleHTTPRequestHandler, HTTPServer
from pathlib import Path
import secrets
import shutil
import sqlite3
from contextlib import closing
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from string import Template
from urllib.parse import parse_qs, urlsplit
import re
import xml.etree.ElementTree as ET

from veille.models import DOMAINES
from veille.collecte import DOSSIER_GITHUB, JOURNAL, adresse_site
from veille.demo import initialiser, publier
from veille.partage import JournalEquipe

JETON = secrets.token_hex(24)
RACINE = Path(__file__).resolve().parent
FORMULAIRE = Template((RACINE / "journal/formulaire.html").read_text(encoding="utf-8-sig"))


class Journal(SimpleHTTPRequestHandler):
    def synchroniser(self, modification=None):
        equipe = getattr(self.server, "equipe", None)
        if equipe is None:
            return True
        try:
            equipe.synchroniser(self.directory, adresse_site(8765), self.server.base_demo,
                                reinitialiser, modification)
            return True
        except (subprocess.SubprocessError, OSError, ValueError, KeyError, TypeError) as exc:
            print("Journal partagé indisponible", type(exc).__name__, flush=True)
            self.send_error(503, "Actualisez le journal et verifiez vos droits GitHub")
            return False

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def do_HEAD(self):
        self.send_error(405)

    def do_GET(self):
        chemin = urlsplit(self.path).path
        if chemin in ("/", "/flux.xml") and not self.synchroniser():
            return
        if chemin == "/flux.xml" or re.fullmatch(r"/[a-f0-9]{32}\.html", chemin):
            return super().do_GET()
        if chemin != "/":
            return self.send_error(404)
        items = ET.parse(Path(self.directory) / "flux.xml").findall("channel/item")
        liens = "".join(
            f'<article><small>{escape(item.findtext("category", ""))}</small>'
            f'<a href="/{Path(item.findtext("link")).name}">{escape(item.findtext("title"))}</a></article>'
            for item in items[:10])
        confirmation = ""
        if urlsplit(self.path).query == "publie" and items:
            confirmation = '<p role="status">Article en ligne. Le flux RSS est à jour.</p>'
        elif urlsplit(self.path).query == "session":
            confirmation = '<p role="status">Le journal a redémarré. Cette page est à jour, vous pouvez publier.</p>'
        corps = FORMULAIRE.substitute(
            mode="Journal partagé sur GitHub" if getattr(self.server, "equipe", None) else "Journal local",
            jeton=JETON, dashboard=escape(adresse_site(8517)), confirmation=confirmation,
            nombre=len(items), articles=liens or "<p>Le flux RSS est vide. Publiez votre premier article.</p>",
            options="".join(f"<option>{escape(d)}</option>" for d in DOMAINES),
        ).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def do_POST(self):
        chemin = urlsplit(self.path).path
        if chemin not in ("/publier", "/reinitialiser"):
            return self.send_error(404)
        # En-tête personnalisé et jeton secret. Aucune autorisation CORS.
        jeton = self.headers.get("X-Journal-Token", "")
        if not secrets.compare_digest(jeton.encode(), JETON.encode()):
            return self.send_error(409, "Session du journal expiree")
        if chemin == "/reinitialiser":
            if getattr(self.server, "equipe", None):
                if not self.synchroniser("vider"):
                    return
            else:
                reinitialiser(Path(self.directory), self.server.base_demo)
            self.send_response(204)
            self.end_headers()
            return
        try:
            taille = int(self.headers.get("Content-Length", "0"))
            if not 0 < taille < 40000:
                return self.send_error(400)
            champs = parse_qs(self.rfile.read(taille).decode(), max_num_fields=6)
        except ValueError:
            return self.send_error(400)
        valeurs = {}
        for cle, limite in dict(nom=60, titre=150, entreprise=80, texte=3000, domaine=60).items():
            valeur = " ".join(champs.get(cle, [""])[0].split())
            if not valeur or len(valeur) > limite or not valeur.isprintable() or "\uffff" in valeur:
                return self.send_error(400)
            valeurs[cle] = valeur
        if valeurs["domaine"] not in DOMAINES:
            return self.send_error(400)
        if getattr(self.server, "equipe", None):
            if not self.synchroniser(valeurs):
                return
        else:
            publier(self.directory, adresse_site(8765), **valeurs)
        self.send_response(204)
        self.end_headers()


def reinitialiser(journal, base_demo):
    liens = [noeud.text or "" for noeud in ET.parse(journal / "flux.xml").findall("channel/item/link")]
    url = adresse_site(8765)
    pages = [lien for lien in liens if re.fullmatch(re.escape(url) + r"/[a-f0-9]{32}\.html", lien)]
    with closing(sqlite3.connect(base_demo)) as copie, copie:
        copie.executemany("DELETE FROM fiches WHERE source = ?", [(lien,) for lien in pages])
        initialiser(journal, url)
    for lien in pages:
        (journal / lien.rsplit("/", 1)[1]).unlink(missing_ok=True)


def preparer_seance(base, racine):
    journal = racine / "journal"
    journal.mkdir(exist_ok=True)
    flux = journal / "flux.xml"
    if not flux.exists() or not flux.read_bytes().decode("utf-8-sig").strip():
        initialiser(journal, adresse_site(8765))
    (base / "data").mkdir()
    shutil.copy2(racine / "data/cache_ia.json", base / "data/cache_ia.json")
    # Filtrer les anciennes fiches de test uniquement dans la copie temporaire.
    with closing(sqlite3.connect((racine / "data/veille.db").as_uri() + "?mode=ro", uri=True)) as source, \
            closing(sqlite3.connect(base / "data/veille.db")) as copie:
        source.backup(copie)
        with copie:
            for prefixe in {DOSSIER_GITHUB, JOURNAL + "/", adresse_site(8765) + "/"}:
                copie.execute("DELETE FROM fiches WHERE source LIKE ?", (prefixe + "%",))
    return journal


if __name__ == "__main__":
    racine = Path(__file__).resolve().parent
    with TemporaryDirectory() as dossier:
        base = Path(dossier)
        journal = preparer_seance(base, racine)
        equipe = JournalEquipe(racine) if os.getenv("CODESPACE_NAME") else None
        if equipe:
            # Préserver les anciens articles locaux sans les publier automatiquement.
            sauvegarde = racine / ".journal-test" / "avant-partage"
            if not sauvegarde.exists():
                sauvegarde.mkdir(parents=True)
                for fichier in journal.iterdir():
                    if fichier.name == "flux.xml" or re.fullmatch(r"[a-f0-9]{32}\.html", fichier.name):
                        shutil.copy2(fichier, sauvegarde)
        print("Journal", adresse_site(8765), "VeilleIA", adresse_site(8517), flush=True)
        # Chaque séance travaille sur une copie indépendante des archives.
        shutil.copytree(racine / "veille", base / "veille", ignore=shutil.ignore_patterns("__pycache__"))
        with HTTPServer(("127.0.0.1", 8765), partial(Journal, directory=str(journal))) as serveur:
            serveur.base_demo = base / "data/veille.db"
            serveur.equipe = equipe
            Thread(target=serveur.serve_forever, daemon=True).start()
            try:
                subprocess.run([
                    sys.executable, "-m", "streamlit", "run", str(base / "veille/interface.py"),
                    "--server.address=127.0.0.1", "--server.port=8517",
                    "--server.headless=true", "--browser.gatherUsageStats=false",
                ], cwd=racine, env=dict(os.environ, VEILLE_JOURNAL_LOCAL="1"), check=True)
            finally:
                serveur.shutdown()
