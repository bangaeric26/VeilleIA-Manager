"""python demonstration.py — journal indépendant et application d’origine."""
import os
from functools import partial
from html import escape
from http.server import SimpleHTTPRequestHandler, HTTPServer
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from string import Template
from urllib.parse import parse_qs, urlsplit
import re
import xml.etree.ElementTree as ET

from veille.models import DOMAINES
from veille.collecte import JOURNAL, adresse_site
from veille.demo import initialiser, publier

JETON = secrets.token_hex(24)
RACINE = Path(__file__).resolve().parent
FORMULAIRE = Template((RACINE / "journal/formulaire.html").read_text(encoding="utf-8-sig"))


class Journal(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def do_HEAD(self):
        self.send_error(405)

    def do_GET(self):
        chemin = urlsplit(self.path).path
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
            confirmation = '<p role="status">Article en ligne. Le flux RSS est ? jour.</p>'
        corps = FORMULAIRE.substitute(
            jeton=JETON, dashboard=escape(adresse_site(8517)), confirmation=confirmation,
            nombre=len(items), articles=liens or "<p>Votre premier article appara?tra ici.</p>",
            options="".join(f"<option>{escape(d)}</option>" for d in DOMAINES),
        ).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def do_POST(self):
        if self.path != "/" or self.headers.get("Origin") not in (None, JOURNAL, adresse_site(8765)):
            return self.send_error(403)
        try:
            taille = int(self.headers.get("Content-Length", "0"))
            if not 0 < taille < 40000:
                return self.send_error(400)
            champs = parse_qs(self.rfile.read(taille).decode(), max_num_fields=6)
        except ValueError:
            return self.send_error(400)
        if champs.get("jeton") != [JETON]:
            return self.send_error(403)
        valeurs = {}
        for cle, limite in dict(nom=60, titre=150, entreprise=80, texte=3000, domaine=60).items():
            valeur = " ".join(champs.get(cle, [""])[0].split())
            if not valeur or len(valeur) > limite or not valeur.isprintable() or "\uffff" in valeur:
                return self.send_error(400)
            valeurs[cle] = valeur
        if valeurs["domaine"] not in DOMAINES:
            return self.send_error(400)
        publier(self.directory, adresse_site(8765), **valeurs)
        self.send_response(303)
        self.send_header("Location", "/?publie")
        self.end_headers()


if __name__ == "__main__":
    racine = Path(__file__).resolve().parent
    with TemporaryDirectory() as dossier:
        base = Path(dossier)
        journal = racine / ".journal-test"
        journal.mkdir(exist_ok=True)
        if not (journal / "flux.xml").exists():
            initialiser(journal, adresse_site(8765))
        print("Journal", adresse_site(8765), "VeilleIA", adresse_site(8517), flush=True)
        # Chaque séance travaille sur une copie indépendante des archives.
        shutil.copytree(racine / "veille", base / "veille", ignore=shutil.ignore_patterns("__pycache__"))
        (base / "data").mkdir()
        for fichier in ("veille.db", "cache_ia.json"):
            shutil.copy2(racine / "data" / fichier, base / "data" / fichier)
        with HTTPServer(("127.0.0.1", 8765), partial(Journal, directory=str(journal))) as serveur:
            Thread(target=serveur.serve_forever, daemon=True).start()
            try:
                subprocess.run([
                    sys.executable, "-m", "streamlit", "run", str(base / "veille/interface.py"),
                    "--server.address=127.0.0.1", "--server.port=8517",
                    "--server.headless=true", "--browser.gatherUsageStats=false",
                ], cwd=racine, env=dict(os.environ, VEILLE_JOURNAL_LOCAL="1"), check=True)
            finally:
                serveur.shutdown()
