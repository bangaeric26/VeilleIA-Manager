"""Contrat de données commun à toute l'équipe.

⚠️ Ne modifiez ce fichier qu'après en avoir discuté avec toute l'équipe :
tous les modules en dépendent.
"""
from dataclasses import dataclass, asdict

NON_RENSEIGNE = "Non renseigné"

DOMAINES = ["Marketing", "RH", "Finance et comptabilité", "Stratégie", "Opérations"]


@dataclass
class Publication:
    """Une publication collectée (sortie du module collecte, étudiant 1)."""
    id: str
    titre: str
    url: str
    source: str
    date: str | None
    texte: str


@dataclass
class Fiche:
    """Une fiche analysée : les 10 champs demandés par la cliente (étudiant 2)."""
    agent: str = NON_RENSEIGNE
    entreprise: str = NON_RENSEIGNE
    technologie: str = NON_RENSEIGNE
    application: str = NON_RENSEIGNE   # un des DOMAINES
    fonction: str = NON_RENSEIGNE      # tâche accomplie par l’agent
    autonomie: str = NON_RENSEIGNE
    date: str = NON_RENSEIGNE
    source: str = NON_RENSEIGNE        # URL de la publication d'origine
    resume: str = NON_RENSEIGNE
    impact_potentiel: str = NON_RENSEIGNE

    def en_dict(self) -> dict:
        return asdict(self)
