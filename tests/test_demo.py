from functools import partial
from http.server import HTTPServer
from threading import Thread
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import pytest
import sqlite3
import xml.etree.ElementTree as ET
import re

import demonstration
from veille import collecte, pipeline, stockage
from veille.demo import initialiser


def test_journal(tmp_path, monkeypatch):
    journal = tmp_path / "journal"
    journal.mkdir()
    base = tmp_path / "test.db"
    enregistrer = stockage.sauvegarder
    monkeypatch.setattr(stockage, "sauvegarder", partial(enregistrer, chemin=base))
    with HTTPServer(("127.0.0.1", 0), partial(demonstration.Journal, directory=str(journal))) as serveur:
        url = f"http://127.0.0.1:{serveur.server_port}"
        serveur.base_demo = base
        initialiser(journal, url)
        monkeypatch.setattr(demonstration, "JOURNAL", url)
        monkeypatch.setattr(collecte, "JOURNAL", url)
        monkeypatch.setattr(collecte, "JOURNAL_ACTIF", True)
        monkeypatch.setenv("CODESPACE_NAME", "journal-test")
        monkeypatch.setattr(collecte, "SOURCES_RSS", [collecte.flux_journal()])
        Thread(target=serveur.serve_forever, daemon=True).start()
        try:
            assert pipeline.executer()["publications_collectees"] == 0
            with urlopen(url, timeout=5) as accueil:
                html = accueil.read().decode()
                jeton = re.search('name="jeton" value="([^"]+)"', html)[1]
            assert "Journal de test · V2" in html
            article = urlencode(dict(nom="AgentTest",
                titre="Nouveau service de gestion", entreprise="Atlas & Co",
                domaine="Finance et comptabilit\u00e9",
                texte="Atlas Démo lance un agent IA qui automatise le contrôle des factures."))
            endpoint = url + "/publier"
            for headers in ({"Sec-Fetch-Site": "cross-site"}, {"X-Journal-Token": "ancien"}):
                with pytest.raises(HTTPError) as refus:
                    urlopen(Request(endpoint, article.encode(), headers), timeout=5)
                assert refus.value.code == 409
            assert collecte.collecter_rss(url + "/flux.xml") == []
            headers = {"Origin": "http://localhost:8765", "Sec-Fetch-Site": "same-site",
                       "X-Journal-Token": jeton}
            with urlopen(Request(endpoint, article.encode(), headers), timeout=5) as response:
                assert response.status == 204
            with urlopen(url + "/?publie", timeout=5) as page:
                assert b"Nouveau service" in page.read()
            assert len(collecte.collecter_rss(url + "/flux.xml")) == 1
            assert stockage.lire_fiches(base) == []
            for _ in range(2):
                assert pipeline.executer()["fiches_retenues"] == 1
                fiche, = stockage.lire_fiches(base)
                assert fiche.agent == "AgentTest"
                assert fiche.entreprise == "Atlas & Co"
                assert fiche.application == "Finance et comptabilité"
            with urlopen(Request(url + "/reinitialiser", b"", headers), timeout=5) as page:
                assert page.status == 204
            assert not stockage.lire_fiches(base)
            assert not collecte.collecter_rss(url + "/flux.xml")
            assert not list(journal.glob("*.html"))
        finally:
            serveur.shutdown()


def test_nouvelle_seance(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    (data / "cache_ia.json").write_text("{}")
    db = sqlite3.connect(data / "veille.db")
    try:
        db.execute("CREATE TABLE fiches (source TEXT)")
        db.executemany("INSERT INTO fiches VALUES (?)",
                       [(collecte.DOSSIER_GITHUB + "AgentTest.md",), ("https://example.org/",)])
        db.commit()
        (tmp_path / "journal").mkdir()
        (tmp_path / "journal/flux.xml").touch()
        for nom in ("premiere", "seconde"):
            base = tmp_path / nom
            base.mkdir()
            journal = demonstration.preparer_seance(base, tmp_path)
            assert journal == tmp_path / "journal"
            items = ET.parse(journal / "flux.xml").findall("channel/item")
            if nom == "premiere":
                assert not items
                page = demonstration.publier(journal, collecte.JOURNAL, "Stock", "test",
                                              titre="Gestion", entreprise="Atlas", domaine="RH")
            else:
                assert len(items) == 1 and items[0].findtext("title") == "Gestion"
                assert (journal / page).exists()
            copie = sqlite3.connect(base / "data/veille.db")
            try:
                assert copie.execute("SELECT source FROM fiches").fetchall() == [("https://example.org/",)]
            finally:
                copie.close()
        assert db.execute("SELECT count(*) FROM fiches").fetchone() == (2,)
    finally:
        db.close()


def test_sources_normales_sans_journal(monkeypatch):
    monkeypatch.delenv("VEILLE_JOURNAL_LOCAL", raising=False)
    import subprocess
    import sys
    subprocess.run([sys.executable, "-c",
                    "from veille import collecte as c; "
                    "assert c.flux_journal() not in c.SOURCES_RSS; "
                    "assert not any(u.startswith(c.DOSSIER_GITHUB) for u in c.SOURCES_RSS)"],
                   check=True)


def test_liens_codespaces(tmp_path, monkeypatch):
    from veille.demo import publier

    monkeypatch.setenv("CODESPACE_NAME", "journal-test")
    monkeypatch.setenv("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "app.github.dev")
    monkeypatch.setattr(collecte, "JOURNAL_ACTIF", True)
    url = collecte.adresse_site(8765)
    assert url == "https://journal-test-8765.app.github.dev"
    initialiser(tmp_path, url)
    page = publier(tmp_path, url, "AtlasStock", "Un agent pour le stock.",
                   entreprise="Atlas", titre="Gestion des stocks", domaine="Stratégie")
    monkeypatch.setattr(collecte, "lire_url", lambda _: (tmp_path / "flux.xml").read_bytes())
    article, = collecte.collecter_rss(collecte.JOURNAL + "/flux.xml")
    assert article.url == url + "/" + page
    fiche, = pipeline.analyse.analyser([article], utiliser_ia=True)
    assert fiche.application == "Stratégie"
    assert fiche.agent == "AtlasStock"


def test_deux_codespaces(tmp_path):
    import subprocess
    from veille.partage import JournalEquipe

    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    git("init", "--bare", "commun.git")
    clients = []
    for nom in ("alice", "bob"):
        git("init", nom)
        git("-C", nom, "remote", "add", "origin", str(tmp_path / "commun.git"))
        dossier = tmp_path / nom
        initialiser(dossier, "https://" + nom)
        db = sqlite3.connect(dossier / "test.db")
        db.execute("CREATE TABLE fiches (source TEXT)")
        db.close()
        clients.append(JournalEquipe(dossier))

    def sync(client, modification=None):
        dossier = client.repo
        client.synchroniser(dossier, "https://" + dossier.name, dossier / "test.db",
                            demonstration.reinitialiser, modification)
        return ET.parse(dossier / "flux.xml").findall("channel/item")

    alice, bob = clients
    alice.ecrire(None, [])
    assert sync(bob) == []
    article = dict(nom="Agent", texte="Contrôle des stocks", entreprise="Test",
                   domaine="Opérations", titre="Annonce")
    premier, = sync(alice, article)
    second, = sync(bob)
    assert second.findtext("link").startswith("https://bob/")
    assert second.findtext("link").split("/")[-1] == premier.findtext("link").split("/")[-1]
    assert len(sync(bob, article)) == 2
    with pytest.raises(ValueError):
        sync(alice, "vider")
    assert len(sync(alice)) == 2
    assert sync(alice, "vider") == []
    assert sync(bob) == []
