"""Tests de base. Lancer avec :  python -m pytest"""
import json
from pathlib import Path

from veille import analyse, collecte, stockage
from veille.models import NON_RENSEIGNE, Publication


def test_collecte_hors_ligne():
    assert collecte.collecter(hors_ligne=True) == []


def charger_exemples():
    chemin = Path(__file__).parent / "fixtures" / "publications.json"
    return [Publication(**donnees) for donnees in json.loads(chemin.read_text(encoding="utf-8"))]


def test_filtre_rejette_hors_sujet():
    fiches = analyse.analyser(charger_exemples())
    assert len(fiches) == 2


def test_classification():
    pubs = charger_exemples()
    assert analyse.classer_domaine(pubs[0]) == "RH"
    assert analyse.classer_domaine(pubs[1]) == "Marketing"


def test_pas_d_invention():
    fiche = analyse.extraire_fiche(charger_exemples()[0])
    assert fiche.entreprise == NON_RENSEIGNE


def test_stockage(tmp_path):
    base = tmp_path / "test.db"
    fiches = analyse.analyser(charger_exemples())
    stockage.sauvegarder(fiches, base)
    assert stockage.lire_fiches(base) == fiches


def test_collecte_article_et_fiche(monkeypatch, tmp_path):
    flux = "https://exemple.org/rss"
    article = "https://exemple.org/article"
    rss = f"""<rss version="2.0"><channel><title>Demo</title><item>
        <title>Acme launches an AI agent</title><link>{article}</link>
        <description>Announcement</description></item></channel></rss>"""
    page = """<article><p>Agent: RecruitBot</p>
        <p>It screens candidates for recruitment.</p>
        <p>Impact potentiel: could reduce processing time.</p>
        <p>It requires human approval.</p><p>MCP</p></article>"""
    pages = {flux: rss.encode(), article: page.encode()}
    monkeypatch.setattr(collecte, "SOURCES_RSS", [flux, flux])
    monkeypatch.setattr(collecte, "lire_url", pages.__getitem__)
    publications = collecte.collecter(hors_ligne=False)
    assert len(publications) == 1
    fiches = analyse.analyser(publications)
    assert len(fiches) == 1
    fiche = fiches[0]
    assert fiche.agent == "RecruitBot"
    assert fiche.entreprise == "Acme"
    assert fiche.technologie == "MCP / Agent IA"
    assert fiche.application == "RH"
    assert fiche.fonction == "screens candidates for recruitment"
    assert fiche.autonomie == "requires human approval"
    assert fiche.impact_potentiel == "could reduce processing time"
    assert fiche.source == article
    base = tmp_path / "articles.db"
    stockage.sauvegarder(fiches * 2, base)
    assert stockage.lire_fiches(base) == fiches


def test_analyse_rejette_un_tutoriel_sans_annonce():
    tuto = Publication("tuto", "An AI agent for marketing", "", "", None, "A tutorial.")
    assert not analyse.est_pertinent(tuto)
