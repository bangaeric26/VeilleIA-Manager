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
from urllib.parse import parse_qs

from veille.collecte import JOURNAL
from veille.demo import initialiser, publier

JETON = secrets.token_hex(24)


class Journal(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/":
            return super().do_GET()
        articles = sorted(Path(self.directory).glob("*.html"), key=lambda p: -p.stat().st_mtime)
        liens = "".join(f'<li><a href="/{p.name}">{escape(p.read_text(encoding="utf8").split("<h1>")[1].split("</h1>")[0])}</a></li>' for p in articles)
        corps = f"""<!doctype html><html lang="fr"><meta charset="utf-8">
        <title>Journal EMINES</title><style>
        body{{max-width:720px;margin:6vh auto;background:#f5f7fc;color:#143156;font:17px/1.5 Arial}}
        form{{background:white;padding:24px;border-radius:12px}}input,textarea,button{{display:block;
        font:inherit;padding:10px;margin:8px 0 18px;width:100%;box-sizing:border-box;border:1px solid #aabbd0}}
        button{{background:#173c72;color:white;cursor:pointer}}a{{color:#19569a}}</style>
        EMINES · SOURCE FICTIVE <h1>Journal des agents IA</h1>
        <a href="/flux.xml" target="_blank">Flux RSS</a> · {len(articles)} publication(s)
        <ul>{liens}</ul>
        <form method="post"><input type="hidden" name="jeton" value="{JETON}">
        <label>Nom de l’agent<input name="nom" required maxlength="60" value="AtlasFacture"></label>
        <label>Article<textarea name="texte" rows="5" required maxlength="3000">Atlas Démo lance un agent IA pour la comptabilité. Il automatise le contrôle des factures avec validation humaine. Il vise à réduire les erreurs de saisie.</textarea></label>
        <button>Publier dans le journal</button></form></html>""".encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corps)

    def do_POST(self):
        if self.path != "/" or self.headers.get("Host") != JOURNAL.split("//")[1]:
            return self.send_error(403)
        taille = int(self.headers.get("Content-Length", "0"))
        if not 0 < taille < 40000:
            return self.send_error(400)
        champs = parse_qs(self.rfile.read(taille).decode())
        if champs.get("jeton") != [JETON]:
            return self.send_error(403)
        nom = champs.get("nom", [""])[0].strip()
        texte = champs.get("texte", [""])[0].strip()
        if not nom or not texte:
            return self.send_error(400)
        publier(self.directory, JOURNAL, nom, texte)
        self.send_response(303)
        self.send_header("Location", "/")
        self.end_headers()


if __name__ == "__main__":
    racine = Path(__file__).resolve().parent
    with TemporaryDirectory() as dossier:
        base = Path(dossier)
        journal = base / "journal"
        journal.mkdir()
        initialiser(journal, JOURNAL)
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
