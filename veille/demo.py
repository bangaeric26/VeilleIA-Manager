"""Source RSS fictive, isolée des archives de production."""
from datetime import datetime, timezone
from email.utils import format_datetime
from html import escape
from pathlib import Path
from uuid import uuid4
import xml.etree.ElementTree as ET




def initialiser(dossier, url):
    racine = ET.Element("rss", version="2.0")
    canal = ET.SubElement(racine, "channel")
    ET.SubElement(canal, "title").text = "EMINES · Journal de démonstration"
    ET.SubElement(canal, "link").text = url + "/flux.xml"
    ET.SubElement(canal, "description").text = "Publications fictives"
    ET.ElementTree(racine).write(Path(dossier) / "flux.xml", encoding="utf-8")


def publier(dossier, url, nom, texte):
    fichier = Path(dossier) / "flux.xml"
    arbre = ET.parse(fichier)
    canal = arbre.find("channel")
    page = uuid4().hex + ".html"
    titre = f"Atlas Démo lance un agent IA nommé « {nom} » pour la finance"
    corps = "".join(f"<p>{escape(ligne)}</p>" for ligne in [
        texte, f"Agent : {nom}", "Entreprise : Atlas Démo", f"Résumé : {texte}",
    ])
    (Path(dossier) / page).write_text(
        '<!doctype html><meta charset="utf-8"><title>Journal EMINES</title>'
        '<style>body{max-width:720px;margin:10vh auto;font:20px/1.6 Arial;color:#17325f}</style>'
        f'Publication fictive · EMINES<h1>{escape(titre)}</h1><article>{corps}</article>',
        encoding="utf-8")
    item = ET.Element("item")
    for cle, valeur in dict(title=titre, link=url + "/" + page, description=corps,
                            pubDate=format_datetime(datetime.now(timezone.utc))).items():
        ET.SubElement(item, cle).text = valeur
    canal.insert(3, item)
    temporaire = fichier.with_suffix(".tmp")
    arbre.write(temporaire, encoding="utf-8")
    temporaire.replace(fichier)
    return page
