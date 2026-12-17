"""Analyse des articles par un modèle d'IA (Google Gemini).

La clé est lue dans le fichier .env (jamais dans le code) :
    GEMINI_API_KEY=votre_cle
    GEMINI_MODELE=gemini-3.5-flash-lite    (facultatif)

Si la clé manque ou si l'IA répond mal, la fonction renvoie None
et le programme utilise les règles de analyse.py (rien ne plante).
"""
import json
import os
import time
from pathlib import Path

from veille.models import DOMAINES, NON_RENSEIGNE, Fiche, Publication

CACHE = Path(__file__).parent.parent / "data" / "cache_ia.json"
PAUSE = 5  # secondes entre deux appels : l'offre gratuite limite le nombre de requêtes par minute

# Si un modèle est saturé (erreur 503), on essaie le suivant
MODELES_SECOURS = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.1-flash-lite", "gemini-3.6-flash"]
CONSIGNE = """Tu es analyste en veille stratégique pour une école de management.
Ton lecteur est un manager pressé : chaque champ doit être clair, précis et compréhensible seul.
Lis l'article ci-dessous et réponds UNIQUEMENT avec un objet JSON contenant ces clés :

"pertinent": true UNIQUEMENT si l'article présente un agent IA précis (produit ou outil
    identifiable) OU un déploiement concret d'agent IA dans une entreprise nommée.
    false pour les tendances générales, études, sondages ou opinions sans agent précis.

"agent": le nom exact de l'agent ou du produit, suivi entre parenthèses de ce qu'il est.
    Exemple : "Agentforce (agent de service client de Salesforce)"

"entreprise": chaque entreprise citée avec son RÔLE entre parenthèses.
    Exemple : "Amazon (éditeur de l'agent) ; JPMorgan Chase (entreprise utilisatrice)"

"technologie": la technologie utilisée, puis une explication simple en une phrase.
    Exemple : "Modèle de langage (LLM) : l'agent comprend les demandes écrites en langage
    courant et rédige les réponses lui-même."

"application": ce que fait l'agent concrètement, en 1 à 2 phrases, avec un exemple d'usage.

"fonction": le service de l'entreprise qui UTILISE l'agent, un seul choix parmi : {domaines}
    (RH = recrutement, talents, salariés ; Marketing = clients, ventes, campagnes ;
     Finance et comptabilité = comptabilité, contrôle, trésorerie, audit ;
     Stratégie = direction, décisions, gouvernance ;
     Opérations = supply chain, production, logistique, service IT.
     Ne choisis pas "Opérations" par défaut.)

"autonomie": "Autonome", "Supervisée (humain dans la boucle)" ou "Assistant (agit sur demande)",
    suivi d'une courte justification. Exemple : "Supervisée (humain dans la boucle) : un
    recruteur valide chaque présélection."

"resume": l'essentiel de l'article en 3 phrases : qui, quoi, pourquoi c'est important.

"impact_potentiel": exactement trois parties, sur trois lignes séparées :
    "Points positifs : ...
    Points de vigilance : ...
    Conséquences pour le management : ..."
    (bénéfices attendus ; risques ou limites ; effets sur les métiers, les compétences
     et l'organisation)

Règles :
- Écris toutes les valeurs EN FRANÇAIS, dans un style simple et professionnel.
- Si une information n'est pas dans l'article, écris exactement "Non renseigné". N'invente rien.
- Pour l'impact, tu peux raisonner à partir des faits de l'article, sans inventer de chiffres.

Titre : {titre}
Source : {source}
Texte : {texte}
"""


_client = None


def _obtenir_client():
    """Crée le client Gemini une seule fois. None s'il n'y a pas de clé."""
    global _client
    if _client is None:
        try:
            from dotenv import load_dotenv
            load_dotenv()
        except ImportError:
            pass
        cle = os.getenv("GEMINI_API_KEY")
        if not cle:
            return None
        from google import genai
        _client = genai.Client(api_key=cle, http_options={"timeout": 60_000})
    return _client


def _lire_cache() -> dict:
    try:
        return json.loads(CACHE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _ecrire_cache(cache: dict) -> None:
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")


def _demander_a_l_ia(pub: Publication) -> dict:
    client = _obtenir_client()
    if client is None:
        raise RuntimeError("Pas de clé GEMINI_API_KEY dans le fichier .env")
    consigne = CONSIGNE.format(domaines=", ".join(DOMAINES), titre=pub.titre,
                               source=pub.source, texte=pub.texte[:4000])
    prefere = (os.getenv("GEMINI_MODELE") or "").strip().strip("'\"").removeprefix("models/") or MODELES_SECOURS[0]
    modeles = [prefere] + [m for m in MODELES_SECOURS if m != prefere]
    derniere_erreur = None
    for modele in modeles:
        try:
            reponse = client.models.generate_content(
                model=modele,
                contents=consigne,
                config={"response_mime_type": "application/json"},
            )
            time.sleep(PAUSE)
            return json.loads(reponse.text)
        except Exception as erreur:
            if not any(code in str(erreur) for code in ("503", "UNAVAILABLE", "404", "model")):
                raise                    # autre problème (clé, quota…) : inutile d'essayer les autres
            derniere_erreur = erreur     # modèle saturé : on passe au suivant
    raise derniere_erreur


def analyser_avec_ia(pub: Publication) -> tuple[bool, Fiche | None] | None:
    """Renvoie (pertinent, fiche), ou None si l'IA n'est pas disponible."""
    cache = _lire_cache()
    if pub.url in cache:                     # déjà analysé : on ne repaie pas l'appel
        donnees = cache[pub.url]
    else:
        try:
            donnees = _demander_a_l_ia(pub)
        except Exception as erreur:
            print(f"[ia] Indisponible pour « {pub.titre[:50]} » : {erreur.__class__.__name__}: {erreur}")
            return None
        cache[pub.url] = donnees
        _ecrire_cache(cache)

    if not donnees.get("pertinent"):
        return False, None

    def champ(nom: str) -> str:
        valeur = str(donnees.get(nom) or "").strip()
        return valeur or NON_RENSEIGNE

    domaine = champ("fonction")
    # ⚠️ Même convention que analyse.py de l'équipe (et l'interface) :
    #    application = DOMAINE managérial ; fonction = ce que fait l'agent.
    domaine = next((d for d in DOMAINES if d.split()[0].lower() in domaine.lower()), None)
    if domaine is None:                      # aucun domaine du management : hors périmètre
        return False, None
    return True, Fiche(
        agent=champ("agent"),
        entreprise=champ("entreprise"),
        technologie=champ("technologie"),
        application=domaine,
        fonction=champ("application"),
        autonomie=champ("autonomie"),
        date=pub.date or NON_RENSEIGNE,      # la date et la source viennent de l'article, pas de l'IA
        source=pub.url,
        resume=champ("resume"),
        impact_potentiel=champ("impact_potentiel"),
    )