# VeilleIA Manager

Projet PRJINFO-01 – EMINES UM6P – Agent IA de veille automatisée sur les agents IA appliqués au management.

## Installation (une fois)

```
pip install -r requirements.txt
```

## Lancer

| Commande | Effet |
|---|---|
| `python main.py` | Collecte en ligne des sources configurées, analyse et stockage |
| `python main.py --hors-ligne` | Lance le pipeline sans collecte réseau |
| `streamlit run veille/interface.py` | Tableau de bord et bouton « Lancer l’analyse » |
| `python -m pytest` | Tests |

## Collecte et fiches

La liste `SOURCES_RSS` dans `veille/collecte.py` configure 25 flux RSS
sur l’IA, la recherche, le management et les usages en entreprise.
Le processus VeilleIA doit avoir accès à Internet pour lire ces flux.

Le collecteur lit le corps de l’article lorsqu’il est accessible, avec le contenu
du flux en secours. L’analyse utilise des règles textuelles en français et en
anglais pour repérer les annonces ou déploiements d’agents à usage managérial.
Chaque fiche distingue le domaine d’application (par exemple RH) de la fonction
(par exemple présélectionner les candidatures). Les informations que les règles
ne retrouvent pas sont affichées comme « Non renseigné ».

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
