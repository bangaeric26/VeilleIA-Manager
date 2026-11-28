"""Étudiant 2 – Filtrage, analyse IA, classification et extraction.

Version de départ par mots-clés. À faire :
- affiner les critères de pertinence ;
- comparer avec un modèle d'IA ;
- extraire les vrais champs (agent, entreprise, technologie...).
Règle : ne jamais inventer une information absente → laisser "Non renseigné".
"""
from veille.models import Fiche, Publication, NON_RENSEIGNE

MOTS_AGENT_IA = ["agent ia", "agent d'ia", "ai agent", "agents ia", "agentic", "agent autonome"]

MOTS_DOMAINES = {
    "Marketing": ["marketing", "client", "campagne", "publicité", "vente"],
    "RH": ["recrutement", "rh", "ressources humaines", "candidat", "salarié"],
    "Finance et comptabilité": ["finance", "comptab", "facture", "audit", "trésorerie"],
    "Stratégie": ["stratégie", "décision", "direction", "concurren"],
    "Opérations": ["logistique", "supply chain", "production", "opération", "stock"],
}


def est_pertinent(pub: Publication) -> bool:
    """Vrai si la publication parle d'agents IA."""
    texte = f"{pub.titre} {pub.texte}".lower()
    return any(mot in texte for mot in MOTS_AGENT_IA)


def classer_domaine(pub: Publication) -> str:
    """Renvoie le domaine managérial le plus cité, ou 'Non renseigné'."""
    texte = f"{pub.titre} {pub.texte}".lower()
    scores = {d: sum(texte.count(m) for m in mots) for d, mots in MOTS_DOMAINES.items()}
    meilleur = max(scores, key=scores.get)
    return meilleur if scores[meilleur] > 0 else NON_RENSEIGNE


def extraire_fiche(pub: Publication) -> Fiche:
    """Transforme une publication en fiche. Les autres champs restent à extraire."""
    return Fiche(
        fonction=classer_domaine(pub),
        date=pub.date or NON_RENSEIGNE,
        source=pub.url,
        resume=pub.texte[:300],
    )


def analyser(publications: list[Publication]) -> list[Fiche]:
    """Point d'entrée appelé par le pipeline."""
    return [extraire_fiche(p) for p in publications if est_pertinent(p)]
