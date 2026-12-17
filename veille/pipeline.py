"""Orchestration de la collecte, de l’analyse et du stockage."""
from veille import analyse, collecte, stockage


def executer(hors_ligne: bool = False, *, sur_journal=None) -> dict:
    sources = [] if hors_ligne else list(collecte.SOURCES_RSS)
    journal = collecte.JOURNAL + "/flux.xml" if collecte.JOURNAL_ACTIF else collecte.FLUX_GITHUB
    articles = []
    resultats = []
    if journal in sources:
        sources = [url for url in sources if url != journal]
        try:
            articles = collecte.collecter_rss(journal)
        except (OSError, ValueError) as erreur:
            print(f"[journal] {erreur}")
            if sur_journal:
                sur_journal(None)
        else:
            resultats = analyse.analyser(articles, utiliser_ia=True)
            # Une collecte longue ou interrompue ne doit pas perdre le journal.
            if resultats:
                stockage.sauvegarder(resultats)
            if sur_journal:
                sur_journal(resultats)

    publications = collecte.collecter(hors_ligne=hors_ligne, sources=sources)
    fiches = analyse.analyser(publications, utiliser_ia=not hors_ligne)
    bilan = {
        "publications_collectees": len(articles) + len(publications),
        "fiches_retenues": len(resultats) + len(fiches),
        "rejetees": len(articles) + len(publications) - len(resultats) - len(fiches),
    }
    stockage.sauvegarder(fiches, bilan=bilan)
    return bilan
