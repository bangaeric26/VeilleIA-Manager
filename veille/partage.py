"""Journal commun des Codespaces, sur une branche de données indépendante."""
import json
import xml.etree.ElementTree as ET
import os
from pathlib import Path
import re
import subprocess
from datetime import datetime, timezone
from uuid import uuid4

from veille.demo import initialiser, publier

BRANCHE = "journal-partage"
IDENTITE = ["-c", "user.name=VeilleIA Manager", "-c", "user.email=journal@veilleia.invalid"]


class JournalEquipe:
    def __init__(self, repo):
        self.repo = repo
        self.version = None

    def git(self, *args, contenu=None):
        return subprocess.run(
            ["git", *IDENTITE, *args], cwd=self.repo, input=contenu.encode() if contenu else None,
            capture_output=True,
            check=True, timeout=15,
            env=dict(os.environ, GIT_TERMINAL_PROMPT="0"),
        ).stdout.decode().strip()

    def lire(self):
        ref = "refs/remotes/origin/" + BRANCHE
        self.git("fetch", "--no-tags", "--no-write-fetch-head", "origin",
                 f"refs/heads/{BRANCHE}:{ref}")
        version = self.git("rev-parse", ref)
        return version, json.loads(self.git("show", version + ":publications.json"))

    def ecrire(self, version, articles):
        # Construire uniquement le fichier du journal, sans toucher à l’index de main.
        texte = json.dumps(articles, ensure_ascii=False, indent=2) + "\n"
        blob = self.git("hash-object", "-w", "--stdin", contenu=texte)
        arbre = self.git("mktree", contenu=f"100644 blob {blob}\tpublications.json\n")
        parent = ["-p", version] if version else []
        message = "Publier un article" if articles else "Initialiser le journal partagé"
        commit = self.git("commit-tree", arbre, *parent, "-m", message)
        self.git("push", "origin", f"{commit}:refs/heads/{BRANCHE}")
        return commit

    def synchroniser(self, dossier, url, base, reinitialiser, modification=None):
        version, articles = self.lire()
        if modification is not None:
            if modification == "vider":
                if version != self.version:
                    raise ValueError("Le journal a changé. Actualisez avant de confirmer.")
                articles = []
            else:
                articles.insert(0, dict(modification, identifiant=uuid4().hex,
                                        date_iso=datetime.now(timezone.utc).isoformat()))
            version = self.ecrire(version, articles)
        if version == self.version:
            return
        if not isinstance(articles, list) or any(
            not re.fullmatch("[a-f0-9]{32}", a["identifiant"]) for a in articles
        ):
            raise ValueError("Journal invalide")
        dossier = Path(dossier)
        anciens = {Path(n.text).stem for n in ET.parse(dossier / "flux.xml").findall("channel/item/link")}
        if anciens - {a["identifiant"] for a in articles}:
            reinitialiser(dossier, base)
        else:
            initialiser(dossier, url)
        for article in reversed(articles):
            publier(dossier, url, **article)
        self.version = version
