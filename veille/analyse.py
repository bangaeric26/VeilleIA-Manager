"""Filtrage et extraction des informations explicites dans les articles."""
import re

from veille import collecte
from veille.models import DOMAINES, Fiche, Publication, NON_RENSEIGNE

MOTS_AGENT_IA = ["agent ia", "agent d'ia", "ai agent", "agents ia", "agentic", "agent autonome"]
MOTS_NOUVEAUTE = r"\b(?:nouve(?:au|lle|aux|lles)|déploi\w*|lanc\w*|annonce\w*|introdu\w*|présent\w*|new|launch\w*|releas\w*|unveil\w*|deploy\w*|introduc\w*|announc\w*)\b"

MOTS_DOMAINES = {
    "Marketing": ["marketing", "client", "campagne", "publicité", "vente"],
    "RH": ["recrutement", "rh", "ressources humaines", "candidat", "salarié", "recruit", "hiring", "human resources"],
    "Finance et comptabilité": ["finance", "comptab", "facture", "audit", "trésorerie", "accounting", "invoice"],
    "Stratégie": ["stratégie", "décision", "direction", "concurren", "strategy", "decision-making"],
    "Opérations": ["logistique", "supply chain", "production", "opération", "stock", "logistics", "operations"],
}


def est_pertinent(pub: Publication) -> bool:
    """Retient une annonce ou un déploiement concernant un agent de management."""
    texte = f"{pub.titre} {pub.texte}"
    technologies = technologie(texte)
    return (
        bool(re.search(MOTS_NOUVEAUTE, texte, re.IGNORECASE))
        and any(marqueur in technologies for marqueur in ("Agent IA", "Multi-agent"))
        and classer_domaine(pub) != NON_RENSEIGNE
    )


def classer_domaine(pub: Publication) -> str:
    """Renvoie le domaine managérial le plus cité, ou 'Non renseigné'."""
    texte = f"{pub.titre} {pub.texte}".lower()
    if collecte.article_demo(pub.url):
        domaine_saisi = extraire_champ(pub.texte, r"^Domaine : ([^\n]+)")
        if domaine_saisi in DOMAINES:
            return domaine_saisi
    scores = {
        domaine: sum(len(re.findall(r"\b" + re.escape(mot) + (r"\b" if mot == "rh" else ""), texte))
                     for mot in mots)
        for domaine, mots in MOTS_DOMAINES.items()
    }
    meilleur = max(scores, key=scores.get)
    return meilleur if scores[meilleur] > 0 else NON_RENSEIGNE


def technologie(texte: str) -> str:
    marqueurs = {
        "Multi-agent": r"\bmulti[ -]?agents?\b",
        "MCP": r"\b(?:MCP|Model Context Protocol)\b",
        "Agent IA": r"\b(?:" + "|".join(map(re.escape, MOTS_AGENT_IA)) + r"|ai agents?)\b",
    }
    valeurs = [nom for nom, motif in marqueurs.items() if re.search(motif, texte, re.IGNORECASE)]
    return " / ".join(valeurs) or NON_RENSEIGNE


def extraire_champ(texte: str, motif: str) -> str:
    resultat = re.search(motif, texte, re.IGNORECASE | re.MULTILINE)
    return resultat[1].strip(" .") if resultat else NON_RENSEIGNE


def extraire_fiche(pub: Publication) -> Fiche:
    """Remplit la fiche à partir d’indices textuels explicites."""
    texte = f"{pub.titre}\n{pub.texte}"
    agent = extraire_champ(
        texte, r"^(?:agent)\s*:\s*([^\n]+)"
    )
    if agent == NON_RENSEIGNE:
        agent = extraire_champ(
            texte, r"(?:agent IA|AI agent)\s+(?:nommé|baptisé|called|named)\s+[«“\"']?([^»”\"'\n,.:;]+)"
        )
    fonction = extraire_champ(
        texte, r"^(?:fonction|function)\s*:\s*([^\n]+)"
    )
    if fonction == NON_RENSEIGNE:
        fonction = extraire_champ(
            texte, r"(?:il |it )?\b((?:automatise|automates|présélectionne|screens|génère|generates|planifie|schedules)\b[^.\n:;!?]*)"
        )
    autonomie = extraire_champ(
        texte, r"^niveau d['’]autonomie\s*:\s*([^\n]+)"
    )
    if autonomie == NON_RENSEIGNE:
        autonomie = extraire_champ(
            texte, r"\b(avec validation humaine|requires human approval|agent IA autonome|autonomous AI agent)\b"
        )
    entreprise = extraire_champ(texte, r"^(?:entreprise|company)\s*:\s*([^\n]+)")
    if entreprise == NON_RENSEIGNE:
        entreprise = extraire_champ(
            texte,
            r"(?:^|[.!?] )((?-i:[A-Z][\w&.-]*(?: [A-Z][\w&.-]*){0,3})) "
            r"(?:lance|déploie|launches|deploys|unveils) (?:son|un|its|an) ",
        )
        if entreprise.lower() in {"une entreprise", "une", "un", "a", "an"}:
            entreprise = NON_RENSEIGNE
    impact = extraire_champ(
        texte, r"^(?:impact(?: managérial)? potentiel|potential impact)\s*:\s*([^\n]+)"
    )
    if impact == NON_RENSEIGNE:
        impact = extraire_champ(
            texte, r"\b((?:pourrait|vise à|could|aims to) (?:réduire|améliorer|accélérer|reduce|improve|accelerate) [^.\n!?]+)"
        )
    resume = extraire_champ(texte, r"^(?:résumé|summary)\s*:\s*([^\n]+)")
    if resume == NON_RENSEIGNE:
        resume = " ".join(pub.texte.split())[:350] or pub.titre or NON_RENSEIGNE
    return Fiche(
        agent=agent,
        entreprise=entreprise,
        technologie=technologie(texte),
        application=classer_domaine(pub),
        fonction=fonction,
        autonomie=autonomie,
        date=pub.date or NON_RENSEIGNE,
        source=pub.url,
        resume=resume,
        impact_potentiel=impact,
    )


def analyser(publications: list[Publication], utiliser_ia: bool = False) -> list[Fiche]:
    """Point d'entrée appelé par le pipeline."""
    fiches = []
    for pub in publications:
        # Sans IA (mode exemple) : on garde les règles
        if not utiliser_ia or collecte.article_demo(pub.url):
            if est_pertinent(pub):
                fiches.append(extraire_fiche(pub))
            continue

        # On n'envoie à l'IA que les articles qui parlent d'agents (économise le quota)
        texte = f"{pub.titre} {pub.texte}"
        if not re.search(r"\bagent(s|ic)?\b|\bagenti(que|c)\b", texte, re.IGNORECASE):
            continue

        from veille import ia
        resultat = ia.analyser_avec_ia(pub)
        if resultat is None:          # IA indisponible : on réessaiera au prochain lancement
            continue
        if resultat[0]:               # l'IA juge l'article pertinent
            fiches.append(resultat[1])
    return fiches