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

## Journal de test dans GitHub Codespaces

Dans le terminal du Codespace, après installation des dépendances, lancez les deux sites ensemble avec la commande suivante.

```bash
python demonstration.py
```

Ouvrez **Ports** et gardez les deux ports privés. Cliquez sur le globe du port **8765** pour ouvrir le journal. Le lien **VeilleIA Manager** en haut du journal ouvre le tableau de bord de démonstration sur **8517**. Gardez le terminal ouvert.

1. Sur le tableau de bord, cherchez un nom inédit, par exemple `AtlasStock`.
2. Dans le journal, saisissez le titre, l’entreprise, le nom de l’agent, le domaine et la description. Cliquez sur **Publier l’article**.
3. Dans VeilleIA Manager, cliquez sur **Lancer l’analyse**. Recherchez le nom saisi. Ouvrez le lien de la fiche pour lire l’article.
4. Relancez l’analyse pour vérifier que la même URL ne produit qu’une fiche.

Le formulaire génère le flux RSS à chaque publication. Le domaine est fourni par l’auteur et les règles locales traitent le journal sans Gemini. La collecte lit les 30 articles les plus récents du flux. Les autres sources restent configurées.

### Partage entre coéquipiers

Dans Codespaces, chaque publication est enregistrée dans [publications.json sur la branche journal-partage](https://github.com/bangaeric26/VeilleIA-Manager/blob/journal-partage/publications.json) du dépôt d’origine. Les membres de l’équipe doivent avoir accès au même dépôt et disposer du droit d’écriture pour publier. Utilisez uniquement des données fictives. Les versions précédentes restent dans l’historique Git.

Actualisez le journal ou lancez l’analyse pour récupérer les publications de l’équipe. Chaque Codespace reconstruit son fichier `journal/flux.xml` et ses liens locaux. Si deux publications arrivent simultanément et que Git refuse la seconde, actualisez le journal avant de réessayer. Les anciens articles locaux sont sauvegardés dans `.journal-test/avant-partage/` lors du premier démarrage et restent privés. Hors Codespaces, le journal fonctionne localement.

Après un redémarrage, relancez l’analyse sur le port 8517 pour retrouver les articles dans la copie temporaire des archives. **Réinitialiser le journal** vide le journal pour toute l’équipe en mode partagé. Les coéquipiers voient ce changement à la prochaine actualisation de leur journal. La base originale et le site public restent inchangés.
