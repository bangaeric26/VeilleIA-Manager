"""Tests de base. Lancer avec :  python -m pytest"""
from veille import analyse, collecte, stockage
from veille.models import NON_RENSEIGNE


def test_collecte_hors_ligne():
    assert len(collecte.collecter(hors_ligne=True)) == 3


def test_filtre_rejette_hors_sujet():
    fiches = analyse.analyser(collecte.charger_exemples())
    assert len(fiches) == 2


def test_classification():
    pubs = collecte.charger_exemples()
    assert analyse.classer_domaine(pubs[0]) == "RH"
    assert analyse.classer_domaine(pubs[1]) == "Marketing"


def test_pas_d_invention():
    fiche = analyse.extraire_fiche(collecte.charger_exemples()[0])
    assert fiche.entreprise == NON_RENSEIGNE


def test_stockage(tmp_path):
    base = tmp_path / "test.db"
    fiches = analyse.analyser(collecte.charger_exemples())
    stockage.sauvegarder(fiches, base)
    assert stockage.lire_fiches(base) == fiches
