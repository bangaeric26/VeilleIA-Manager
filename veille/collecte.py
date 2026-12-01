"""Étudiant 1 – Sources, collecte et prétraitement.

À faire :
- choisir et documenter les sources (flux RSS, API) ;
- compléter collecter_rss() ;
- nettoyer les champs, gérer les erreurs réseau, détecter les doublons.
"""
import hashlib
from concurrent.futures import ThreadPoolExecutor, wait
from html.parser import HTMLParser
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from veille.models import Publication

SOURCES_RSS: list[str] = [
    # IA et recherche
    "https://openai.com/news/rss.xml",
    "https://blog.google/technology/ai/rss/",
    "https://techcrunch.com/category/artificial-intelligence/feed/",
    "https://venturebeat.com/feed/",
    "https://the-decoder.com/feed/",
    "https://www.technologyreview.com/topic/artificial-intelligence/feed",
    "https://spectrum.ieee.org/feeds/topic/artificial-intelligence.rss",
    "https://aws.amazon.com/blogs/machine-learning/feed/",
    "https://huggingface.co/blog/feed.xml",
    "https://rss.arxiv.org/rss/cs.AI",
    # Management, strategie et RH
    "https://knowledge.wharton.upenn.edu/feed/",
    "https://www.strategy-business.com/leadership.xml",
    "https://www.strategy-business.com/strategy.xml",
    "https://www.strategy-business.com/transformation.xml",
    "https://www.mckinsey.com/insights/rss",
    "https://www.hcamag.com/us/rss",
    # IA en entreprise
    "https://news.sap.com/feed/",
    "https://www.cio.com/feed/",
    # Sources de veille sectorielle
    "https://www.briefia.fr/rss/dossier/agents-ia.xml",
    "https://www.briefia.fr/rss/secteur/rh.xml",
    "https://www.briefia.fr/rss/secteur/finance.xml",
    "https://www.briefia.fr/rss/secteur/industrie.xml",
    "https://www.lemondeinformatique.fr/flux/donnees-ia.xml",
    "https://www.actuia.com/feed/",
    "https://aiagentsdirectory.com/rss/news.xml",
]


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

    flux = feedparser.parse(lire_url(url))
    publications = []
    for entree in flux.entries:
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
            date=entree.get("published"),
            texte=contenu.texte(),
        )
        if lire_articles:
            publication.texte = texte_publication(publication)
        publications.append(publication)
    return publications


def texte_publication(publication: Publication) -> str:
    try:
        return lire_article(publication.url) or publication.texte
    except (OSError, ValueError) as erreur:
        print(f"[collecte] Article inaccessible ({publication.url}) : {erreur}")
        return publication.texte


def collecter(hors_ligne: bool = False) -> list[Publication]:
    """Point d'entrée appelé par le pipeline."""
    if hors_ligne or not SOURCES_RSS:
        return []
    publications = {}
    pool = ThreadPoolExecutor(max_workers=12)
    try:
        flux = {url: pool.submit(collecter_rss, url, lire_articles=False) for url in dict.fromkeys(SOURCES_RSS)}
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
        termines, _ = wait(articles, timeout=20)
        for futur in termines:
            articles[futur].texte = futur.result()
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    return list(publications.values())
