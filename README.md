# VeilleIA Manager

Projet PRJINFO-01 – EMINES UM6P – Agent IA de veille automatisée sur les agents IA appliqués au management.

## Installation (une fois)

```
pip install -r requirements.txt
```

## Lancer

| Commande | Effet |
|---|---|
| `python main.py` | Pipeline complet avec le jeu d'essai local |
| `python main.py --en-ligne` | Pipeline avec les vraies sources RSS |
| `streamlit run veille/interface.py` | Interface de consultation |
| `python -m pytest` | Tests |

## Qui fait quoi

| Fichier | Responsable |
|---|---|
| `veille/collecte.py` | Étudiant 1 – sources et collecte |
| `veille/analyse.py` | Étudiant 2 – filtrage, classification, fiches |
| `veille/stockage.py`, `veille/interface.py` | Étudiant 3 – base et interface |
| `veille/pipeline.py`, `main.py`, `tests/` | Étudiant 4 – intégration et tests |
| `veille/models.py` | **Commun** – à modifier seulement après accord de l'équipe |

## Règles de travail

1. **En arrivant** : `git pull`
2. Chacun travaille sur **sa branche** (ex. `collecte`), jamais directement sur `main`.
3. Commits petits et fréquents, avec un message clair.
4. Pour intégrer : **Pull Request** sur GitHub, relue par un autre membre.
5. Avant une Pull Request : `python main.py` et `python -m pytest` doivent marcher.
6. Ne jamais inventer une information : utiliser « Non renseigné ».
