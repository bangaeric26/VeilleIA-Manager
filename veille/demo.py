"""Journal RSS de soutenance. Aucun accès en écriture au dépôt distant."""
from datetime import datetime, timezone
from email.utils import format_datetime
from html import escape
from pathlib import Path
from uuid import uuid4
import xml.etree.ElementTree as ET


def enregistrer(arbre, fichier):
    ET.indent(arbre, space="  ")
    temporaire = fichier.with_suffix(".tmp")
    arbre.write(temporaire, encoding="utf-8", xml_declaration=True)
    temporaire.replace(fichier)


def initialiser(dossier, url):
    racine = ET.Element("rss", version="2.0")
    canal = ET.SubElement(racine, "channel")
    ET.SubElement(canal, "title").text = "EMINES · Journal de démonstration"
    ET.SubElement(canal, "link").text = url + "/"
    ET.SubElement(canal, "description").text = "Publications fictives"
    enregistrer(ET.ElementTree(racine), Path(dossier) / "flux.xml")


def publier(dossier, url, nom, texte, *, titre, entreprise, domaine,
            identifiant=None, date_iso=None):
    fichier = Path(dossier) / "flux.xml"
    arbre = ET.parse(fichier)
    canal = arbre.find("channel")
    page = (identifiant or uuid4().hex) + ".html"
    date = datetime.fromisoformat(date_iso) if date_iso else datetime.now(timezone.utc)
    corps = "".join(f"<p>{escape(ligne)}</p>" for ligne in [
        f"Domaine : {domaine}", f"Agent : {nom}", f"Entreprise : {entreprise}",
        f"{entreprise} lance un agent IA pour le domaine {domaine}.",
        f"Résumé : {texte}",
    ])
    (Path(dossier) / page).write_text(
        '<!doctype html><html lang="fr"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>{escape(titre)}</title>'
        '<style>body{max-width:700px;margin:9vh auto;padding:20px;font:19px/1.6 system-ui;color:#122d40}'
        'a{color:#08695e}h1{font: bold 42px Georgia}p{overflow-wrap:anywhere}</style>'
        f'<a href="/">← Journal des agents IA</a><p>Publication fictive · {date:%d/%m/%Y}</p>'
        f'<h1>{escape(titre)}</h1><article>{corps}</article></html>', encoding="utf-8")
    item = ET.Element("item")
    for cle, valeur in dict(title=titre, link=url + "/" + page, description=corps,
                            category=domaine, pubDate=format_datetime(date)).items():
        ET.SubElement(item, cle).text = valeur
    canal.insert(3, item)
    enregistrer(arbre, fichier)
    return page
