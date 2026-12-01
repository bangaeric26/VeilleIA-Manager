"""Étudiant 1 – Sources, collecte et prétraitement.

À faire :
- choisir et documenter les sources (flux RSS, API) ;
- compléter collecter_rss() ;
- nettoyer les champs, gérer les erreurs réseau, détecter les doublons.
"""
import hashlib
import json
import time
from pathlib import Path

from veille.models import Publication

FICHIER_EXEMPLES = Path(__file__).parent.parent / "data" / "exemples" / "publications.json"

# Sources à compléter par l'étudiant 1
SOURCES_RSS = [
    "https://openai.com/news/rss.xml",
    "https://sloanreview.mit.edu/feed/",
]


def charger_exemples() -> list[Publication]:
    """Jeu d'essai local : permet de travailler sans connexion internet."""
    donnees = json.loads(FICHIER_EXEMPLES.read_text(encoding="utf-8"))
    return [Publication(**d) for d in donnees]


def collecter_rss(url: str) -> list[Publication]:
    """Récupère les publications d'un flux RSS. Nécessite : pip install feedparser"""
    import feedparser

    flux = feedparser.parse(url)
    publications = []
    for entree in flux.entries[:30]:
        lien = entree.get("link", "")
        publications.append(Publication(
            id=hashlib.md5(lien.encode()).hexdigest()[:12],
            titre=entree.get("title", "").strip(),
            url=lien,
            source=flux.feed.get("title", url),
            date=time.strftime("%Y-%m-%d", entree.published_parsed) if entree.get("published_parsed") else None,
            texte=entree.get("summary", ""),
        ))
    return publications


def collecter(hors_ligne: bool = True) -> list[Publication]:
    """Point d'entrée appelé par le pipeline."""
    if hors_ligne or not SOURCES_RSS:
        return charger_exemples()
    publications = []
    for url in SOURCES_RSS:
        try:
            publications += collecter_rss(url)
        except Exception as erreur:  # une source en panne ne doit pas tout bloquer
            print(f"[collecte] Erreur sur {url} : {erreur}")
    return publications
