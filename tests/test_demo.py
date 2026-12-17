from functools import partial
from http.server import HTTPServer
from threading import Thread
from urllib.parse import urlencode
from urllib.request import urlopen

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
        initialiser(journal, url)
        monkeypatch.setattr(demonstration, "JOURNAL", url)
        monkeypatch.setattr(collecte, "JOURNAL", url)
        monkeypatch.setattr(collecte, "JOURNAL_ACTIF", True)
        monkeypatch.setattr(collecte, "SOURCES_RSS", [url + "/flux.xml"])
        Thread(target=serveur.serve_forever, daemon=True).start()
        try:
            assert pipeline.executer()["publications_collectees"] == 0
            article = urlencode(dict(jeton=demonstration.JETON, nom="AtlasFacture",
                texte="Atlas Démo lance un agent IA qui automatise le contrôle des factures."))
            with urlopen(url, article.encode(), timeout=5) as page:
                assert b"AtlasFacture" in page.read()
            assert stockage.lire_fiches(base) == []
            for _ in range(2):
                assert pipeline.executer()["fiches_retenues"] == 1
                fiche, = stockage.lire_fiches(base)
                assert fiche.agent == "AtlasFacture"
                assert fiche.application == "Finance et comptabilité"
        finally:
            serveur.shutdown()


def test_flux_deploye(tmp_path, monkeypatch):
    base = tmp_path / "test.db"
    monkeypatch.setattr(stockage, "sauvegarder", partial(stockage.sauvegarder, chemin=base))
    monkeypatch.setattr(collecte, "JOURNAL_ACTIF", False)
    monkeypatch.setattr(collecte, "SOURCES_RSS", [collecte.FLUX_GITHUB])
    flux = tmp_path / "flux.xml"
    monkeypatch.setattr(collecte, "FICHIER_RSS", flux)
    canal = """<rss version="2.0"><channel>{}</channel></rss>"""
    flux.write_text(canal.format(""), encoding="utf8")
    assert pipeline.executer()["publications_collectees"] == 0
    item = f"""<item><title>Atlas lance un agent IA pour la finance</title>
    <link>{collecte.DOSSIER_GITHUB}Test.md</link>
    <description>Agent : TestFinance</description></item>"""
    flux.write_text(canal.format(item), encoding="utf8")

    def verifier_enregistrement(**options):
        assert options["sources"] == []
        assert len(stockage.lire_fiches(base)) == 1
        return []

    monkeypatch.setattr(collecte, "collecter", verifier_enregistrement)
    for _ in range(2):
        assert pipeline.executer()["fiches_retenues"] == 1
        fiche, = stockage.lire_fiches(base)
        assert fiche.agent == "TestFinance"
