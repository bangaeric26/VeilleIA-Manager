"""Étudiant 1 – Sources, collecte et prétraitement.

À faire :
- choisir et documenter les sources (flux RSS, API) ;
- compléter collecter_rss() ;
- nettoyer les champs, gérer les erreurs réseau, détecter les doublons.
"""
import hashlib
import os
import time
from concurrent.futures import ThreadPoolExecutor, wait
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from veille.models import Publication

SOURCES_RSS: list[str] = [
    # Niveau A – éditeurs d'agents IA (sources primaires)
    "https://openai.com/news/rss.xml",
    "https://blog.google/technology/ai/rss/",
    "https://aws.amazon.com/blogs/machine-learning/feed/",
    "https://news.sap.com/feed/",
    "https://www.salesforce.com/news/feed/",
    "https://blogs.microsoft.com/feed/",
    # Niveau B – revues de management et cabinets reconnus
    "https://sloanreview.mit.edu/feed/",
    "https://cmr.berkeley.edu/feed.xml",
    "https://knowledge.wharton.upenn.edu/feed/",
    "https://www.mckinsey.com/insights/rss",
    "https://www.strategy-business.com/strategy.xml",
    "https://www.strategy-business.com/leadership.xml",
    "https://www.strategy-business.com/transformation.xml",
    "https://www.technologyreview.com/topic/artificial-intelligence/feed",
    # Niveau C – spécialistes et startups
     "https://www.hrdive.com/feeds/news/",           # RH
    "https://www.cfodive.com/feeds/news/",          # Finance
    "https://martech.org/feed/",                    # Marketing
    "https://www.supplychaindive.com/feeds/news/",  # Opérations
        # RH – sources spécialisées (à tester)
    "https://joshbersin.com/feed/",        # analyste RH reconnu
    # RH – recherche ciblée "agent IA + RH" (agrégateur, l'IA filtre ensuite)
    "https://news.google.com/rss/search?q=%22AI+agent%22+(recruiting+OR+%22human+resources%22+OR+HR)&hl=en-US&gl=US&ceid=US:en",
]


# Le site lit la copie du flux fournie par le dernier deploiement GitHub.
JOURNAL = "http://127.0.0.1:8765"
JOURNAL_ACTIF = os.getenv("VEILLE_JOURNAL_LOCAL") == "1"
DOSSIER_GITHUB = "https://github.com/bangaeric26/VeilleIA-Manager/blob/main/journal/"
FLUX_GITHUB = DOSSIER_GITHUB + "flux.xml"
FICHIER_RSS = Path(__file__).resolve().parents[1] / "journal" / "flux.xml"


def adresse_site(port: int) -> str:
    nom = os.getenv("CODESPACE_NAME")
    domaine = os.getenv("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "app.github.dev")
    return f"https://{nom}-{port}.{domaine}" if nom else f"http://127.0.0.1:{port}"


def flux_journal() -> str:
    return adresse_site(8765) + "/flux.xml" if JOURNAL_ACTIF else FLUX_GITHUB


SOURCES_RSS.insert(0, flux_journal())


def article_demo(url: str) -> bool:
    if JOURNAL_ACTIF and url.startswith(adresse_site(8765) + "/"):
        return True
    prefixe = JOURNAL + "/" if JOURNAL_ACTIF else DOSSIER_GITHUB
    return url.startswith(prefixe)


class TexteArticle(HTMLParser):
    """Extrait les paragraphes du contenu principal ou d’un flux HTML."""

    def __init__(self, fragment: bool = False):
        super().__init__()
        self.fragment = fragment
        self.zone = None
        self.paragraphe = False
        self.morceaux = []

    def handle_starttag(self, tag, attrs):
        if tag in {"article", "main"} and self.zone is None:
            self.zone = tag
        if tag == "p":
            self.paragraphe = True

    def handle_endtag(self, tag):
        if tag == "p":
            self.morceaux.append("\n")
            self.paragraphe = False
        if tag == self.zone:
            self.zone = None

    def handle_data(self, data):
        if self.fragment or (self.zone and self.paragraphe):
            self.morceaux.append(data)

    def texte(self):
        return "\n".join(" ".join(ligne.split()) for ligne in "".join(self.morceaux).splitlines()).strip()


def lire_url(url: str) -> bytes:
    requete = Request(url, headers={"User-Agent": "VeilleIA-Manager/1.0"})
    with urlopen(requete, timeout=8) as reponse:
        return reponse.read(2_000_000)


def lire_article(url: str) -> str:
    contenu = TexteArticle()
    contenu.feed(lire_url(url).decode("utf-8", errors="replace"))
    return contenu.texte()


def collecter_rss(url: str, lire_articles: bool = True) -> list[Publication]:
    """Récupère les publications d'un flux RSS. Nécessite : pip install feedparser"""
    import feedparser

    # Le navigateur utilise le port transféré. Le serveur lit le même flux en interne.
    if JOURNAL_ACTIF and url == flux_journal():
        url = JOURNAL + "/flux.xml"
    donnees_flux = FICHIER_RSS.read_bytes() if url == FLUX_GITHUB else lire_url(url)
    flux = feedparser.parse(donnees_flux)
    publications = []
    for entree in flux.entries[:30]:  # les 30 plus récents par source
        lien = entree.get("link", "").strip()
        adresse = urlsplit(lien)
        if adresse.scheme not in {"http", "https"} or not adresse.hostname:
            continue
        contenu = TexteArticle(fragment=True)
        donnees = entree.get("content", [])
        contenu.feed(donnees[0].get("value", "") if donnees else entree.get("summary", ""))
        publication = Publication(
            id=hashlib.md5(lien.encode()).hexdigest()[:12],
            titre=entree.get("title", "").strip(),
            url=lien,
            source=flux.feed.get("title", url),
            date=time.strftime("%Y-%m-%d", entree.published_parsed) if entree.get("published_parsed") else None,
            texte=contenu.texte(),
        )
        if lire_articles:
            publication.texte = texte_publication(publication)
        publications.append(publication)
    return publications


def texte_publication(publication: Publication) -> str:
    if article_demo(publication.url):
        return publication.texte
    try:
        return lire_article(publication.url) or publication.texte
    except (OSError, ValueError) as erreur:
        print(f"[collecte] Article inaccessible ({publication.url}) : {erreur}")
        return publication.texte


def collecter(hors_ligne: bool = False, *, sources: list[str] | None = None) -> list[Publication]:
    """Point d'entrée appelé par le pipeline."""
    if sources is None:
        sources = SOURCES_RSS
    if hors_ligne or not sources:
        return []
    publications = {}
    pool = ThreadPoolExecutor(max_workers=12)
    try:
        flux = {url: pool.submit(collecter_rss, url, lire_articles=False) for url in dict.fromkeys(sources)}
        termines, _ = wait(flux.values(), timeout=10)
        for url, futur in flux.items():
            if futur not in termines:
                futur.cancel()
                print(f"[collecte] Délai dépassé pour {url}")
                continue
            try:
                for publication in futur.result():
                    publications[publication.url] = publication
            except Exception as erreur:  # une source en panne ne doit pas tout bloquer
                print(f"[collecte] Erreur sur {url} : {erreur}")

        articles = {pool.submit(texte_publication, publication): publication for publication in publications.values()}
        termines, _ = wait(articles, timeout=60)
        for futur in termines:
            articles[futur].texte = futur.result()
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    return list(publications.values())
