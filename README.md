# VeilleIA Manager

**Projet PRJINFO-01 – EMINES UM6P**

VeilleIA Manager est une application de veille automatisée qui collecte et analyse des publications sur les agents d'intelligence artificielle appliqués au management.

## 1. Objectifs du projet

- Automatiser la collecte d'informations sur les agents IA.
- Identifier leurs applications dans les entreprises.
- Analyser et classifier les publications.
- Créer des fiches structurées.
- Faciliter la consultation et l'exportation des résultats.

## 2. Technologies utilisées

| Technologie | Rôle |
|---|---|
| Python | Développement |
| Streamlit | Interface web |
| Google Gemini | Analyse par IA |
| SQLite | Stockage des données |
| Feedparser | Lecture des flux RSS |
| Pandas | Manipulation des données |
| Git et GitHub | Collaboration et gestion du code |
| Pytest | Tests automatisés |

## 3. Installation

**Prérequis :** Python, Git et une connexion Internet.

**Cloner le projet :**

```bash
git clone https://github.com/bangaeric26/VeilleIA-Manager.git
cd VeilleIA-Manager
```

**Installer les dépendances :**

```bash
pip install -r requirements.txt
```

Configurer la clé API Google Gemini dans le fichier `.env`. Ne jamais la publier sur GitHub.

## 4. Lancement

| Commande | Fonction |
|---|---|
| `python main.py` | Collecte, analyse et stockage |
| `python main.py --hors-ligne` | Exécution hors ligne |
| `streamlit run veille/interface.py` | Lancement du tableau de bord |
| `python -m pytest` | Exécution des tests |

## 5. Collecte et analyse

Le fichier `veille/collecte.py` configure **20 flux RSS** provenant de sources spécialisées dans l'IA, le management, les RH, la finance, le marketing et les opérations.

Le collecteur récupère les publications récentes et tente d'extraire le contenu complet des articles.

Les publications sont ensuite analysées à l'aide de règles textuelles et de Google Gemini afin d'identifier les agents IA pertinents.

**Chaque fiche contient dix informations :**

1. Agent
2. Entreprise
3. Technologie
4. Application
5. Fonction
6. Autonomie
7. Date
8. Source
9. Résumé
10. Impact potentiel

Les informations indisponibles sont indiquées par **« Non renseigné »**.

## 6. Stockage et interface

Les fiches sont enregistrées dans une base de données SQLite.

Le tableau de bord Streamlit permet de :

- Consulter et rechercher les fiches.
- Filtrer les publications.
- Visualiser des indicateurs.
- Exporter les résultats en CSV.
- Lancer une nouvelle analyse.

## 7. Architecture du projet

| Fichier | Rôle |
|---|---|
| `main.py` | Point d'entrée |
| `veille/collecte.py` | Collecte RSS |
| `veille/analyse.py` | Filtrage et classification |
| `veille/ia.py` | Intégration de Gemini |
| `veille/models.py` | Structures de données |
| `veille/stockage.py` | Base SQLite |
| `veille/pipeline.py` | Coordination des étapes |
| `veille/interface.py` | Tableau de bord |
| `tests/` | Tests automatisés |

## 8. Répartition du travail

| Étudiant | Responsabilités |
|---|---|
| Étudiant 1 | Sources et collecte RSS |
| Étudiant 2 | Analyse et intégration IA |
| Étudiant 3 | Stockage et interface |
| Étudiant 4 | Intégration et tests |
| **Travail commun** | Modèles de données (`models.py`) |

## 9. Collaboration avec Git et GitHub

- Récupérer les modifications avec `git pull`.
- Travailler chacun sur sa propre branche.
- Effectuer des commits réguliers.
- Utiliser des Pull Requests pour intégrer le code.
- Tester le programme avant chaque intégration.
- Ne jamais publier de clés API sur GitHub.
## Démonstration RSS devant le jury

Le tableau de bord conserve son interface habituelle. En ligne, la collecte lit la copie de [journal/flux.xml](journal/flux.xml) du dernier déploiement. Le journal contient un article fictif désactivé. Seuls les articles du journal de démonstration passent par les règles locales au lieu de Gemini.

1. Lancez l’analyse puis cherchez `AtlasFacture`. Au premier essai, la recherche doit rester vide.
2. [Modifiez le flux sur GitHub](https://github.com/bangaeric26/VeilleIA-Manager/edit/main/journal/flux.xml). Supprimez uniquement les lignes contenant `<!--` et `-->` seules autour de l’élément `<item>`. Validez sur `main`.
3. Attendez que Streamlit charge la nouvelle version. Cliquez sur **Lancer l’analyse** puis cherchez `AtlasFacture`. Le total général peut aussi varier avec les autres sources.
4. Relancez la collecte. Une même URL ne produit qu’une fiche. Remettre l’article en commentaire ne supprime pas une fiche déjà archivée. Pour une nouvelle répétition, utilisez un nom et un lien inédits.

Si le site affiche seulement **Actualiser**, le mode partage est actif. La collecte doit être lancée depuis une instance sans `VEILLE_CODE`.

Pour une répétition locale indépendante, lancez `python demonstration.py` à la racine. Ouvrez [le journal local](http://127.0.0.1:8765/) et [le tableau de bord](http://127.0.0.1:8517/). Les publications locales restent sur cet ordinateur.
