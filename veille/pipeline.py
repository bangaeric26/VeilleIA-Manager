"""Étudiant 4 – Orchestration : collecte → analyse → stockage."""
from veille import analyse, collecte, stockage


def executer(hors_ligne: bool = False) -> dict:
    publications = collecte.collecter(hors_ligne=hors_ligne)
    fiches = analyse.analyser(publications, utiliser_ia=not hors_ligne)
    stockage.sauvegarder(fiches)
    bilan = {
        "publications_collectees": len(publications),
        "fiches_retenues": len(fiches),
        "rejetees": len(publications) - len(fiches),
    }
    return bilan
