"""Étudiant 2 – Filtrage, analyse IA, classification et extraction.

Version de départ par mots-clés. À faire :
- affiner les critères de pertinence ;
- comparer avec un modèle d'IA ;
- extraire les vrais champs (agent, entreprise, technologie...).
Règle : ne jamais inventer une information absente → laisser "Non renseigné".
"""
from veille.models import Fiche, Publication, NON_RENSEIGNE
import re
from urllib.parse import urlparse

MOTS_AGENT_IA = ["agent ia", "agent d'ia", "ai agent", "agents ia", "agentic", "agent autonome"]

MOTS_DOMAINES = {
    "Marketing": ["marketing", "client", "campagne", "publicité", "vente",
                  "customer", "campaign", "advertising", "sales", "brand", "e-commerce"],
    "RH": ["recrutement", "rh", "ressources humaines", "candidat", "salarié",
           "hiring", "recruit", "hr ", "human resources", "employee", "talent", "workforce"],
    "Finance et comptabilité": ["finance", "comptab", "facture", "audit", "trésorerie",
                                "accounting", "invoice", "banking", "financial", "fraud", "cfo"],
    "Stratégie": ["stratégie", "décision", "direction", "concurren",
                  "strategy", "strategic", "decision", "leadership", "executive", "ceo"],
    "Opérations": ["logistique", "supply chain", "production", "opération", "stock",
                   "logistics", "operations", "manufacturing", "inventory", "procurement", "workflow"],
}
def compter(texte: str, mot: str) -> int:
    """Compte un mot ENTIER (ne trouve pas 'rh' dans 'throughput')."""
    return len(re.findall(rf"(?<!\w){re.escape(mot)}(?!\w)", texte, re.IGNORECASE))
ENTREPRISES = ["OpenAI", "Salesforce", "SAP", "Microsoft", "Google", "Anthropic", "Amazon",
               "IBM", "Oracle", "Workday", "ServiceNow", "Nvidia", "Adobe", "HubSpot"]

EDITEURS = {"openai.com": "OpenAI", "salesforce.com": "Salesforce", "sap.com": "SAP",
            "microsoft.com": "Microsoft", "blog.google": "Google", "deepmind.google": "Google"}


def trouver_entreprise(pub: Publication) -> str:
    """1) entreprises citées dans l'article ; 2) sinon, l'éditeur du site."""
    texte = f"{pub.titre} {pub.texte}"
    citees = [e for e in ENTREPRISES if compter(texte, e) > 0]
    if citees:
        return ", ".join(citees[:3])
    site = urlparse(pub.url).netloc
    for domaine, nom in EDITEURS.items():
        if site.endswith(domaine):
            return nom
    return NON_RENSEIGNE


def est_pertinent(pub: Publication) -> bool:
    """Vrai si la publication parle d'agents IA."""
    texte = f"{pub.titre} {pub.texte}".lower()
    return any(mot in texte for mot in MOTS_AGENT_IA)


def classer_domaine(pub: Publication) -> str:
    """Renvoie le domaine managérial le plus cité, ou 'Non renseigné'."""
    texte = f"{pub.titre} {pub.texte}".lower()
    scores = {d: sum(compter(texte, m) for m in mots) for d, mots in MOTS_DOMAINES.items()}
    meilleur = max(scores, key=scores.get)
    return meilleur if scores[meilleur] > 0 else NON_RENSEIGNE


def extraire_fiche(pub: Publication) -> Fiche:
    """Transforme une publication en fiche. Les autres champs restent à extraire."""
    return Fiche(
        entreprise=trouver_entreprise(pub),
        fonction=classer_domaine(pub),
        date=pub.date or NON_RENSEIGNE,
        source=pub.url,
        resume=pub.texte[:300],
    )


def analyser(publications: list[Publication]) -> list[Fiche]:
    """Point d'entrée appelé par le pipeline."""
    return [extraire_fiche(p) for p in publications if est_pertinent(p)]
