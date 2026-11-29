"""Étudiant 3 – Interface de consultation (Streamlit).

Lancer avec :  python -m streamlit run veille/interface.py
"""
import sys
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).parent.parent))  # pour que "import veille" marche

import pandas as pd
import streamlit as st

from veille.models import DOMAINES, NON_RENSEIGNE
from veille.pipeline import executer
from veille.stockage import lire_fiches

# ---------- Réglages de la page ----------
st.set_page_config(page_title="VeilleIA Manager", page_icon="🤖", layout="wide")

COULEURS = {  # une couleur par domaine
    "Marketing": "#E4572E",
    "RH": "#17BEBB",
    "Finance et comptabilité": "#2E86AB",
    "Stratégie": "#7B2CBF",
    "Opérations": "#F3A712",
    NON_RENSEIGNE: "#8D99AE",
}

st.markdown("""
<style>
.bandeau {background: linear-gradient(90deg,#0B2545,#13315C); color:white;
          padding:1.4rem 1.8rem; border-radius:14px; margin-bottom:1.2rem;}
.bandeau h1 {color:white; margin:0; font-size:2rem;}
.bandeau p  {color:#C9D6EA; margin:.3rem 0 0 0;}
.carte {border:1px solid #E3E7ED; border-left:6px solid var(--c); border-radius:12px;
        padding:1rem 1.2rem; margin-bottom:.9rem; background:white;}
.badge {background:var(--c); color:white; padding:2px 10px; border-radius:20px;
        font-size:.8rem; font-weight:600;}
.champ {font-size:.9rem; margin:.15rem 0;}
.vide  {color:#9AA5B1; font-style:italic;}
</style>
""", unsafe_allow_html=True)


def site(url: str) -> str:
    """Nom du site à partir de l'URL (ex. https://www.lemonde.fr/... -> lemonde.fr)."""
    return urlparse(url).netloc.removeprefix("www.") or NON_RENSEIGNE


def valeur(texte: str) -> str:
    """Affiche 'Non renseigné' en gris clair pour le distinguer des vraies données."""
    return f'<span class="vide">{texte}</span>' if texte == NON_RENSEIGNE else texte


# ---------- Données ----------
fiches = lire_fiches()
if not fiches:  # base vide (première ouverture, ou version en ligne) : on lance la chaîne
    executer()
    fiches = lire_fiches()

# ---------- En-tête ----------
st.markdown("""
<div class="bandeau">
  <h1>🤖 VeilleIA Manager</h1>
  <p>Veille automatisée sur les agents IA appliqués au management · PRJINFO-01 · EMINES – UM6P</p>
</div>
""", unsafe_allow_html=True)

# ---------- Filtres (barre latérale) ----------
with st.sidebar:
    st.header("🔎 Filtres")
    choix_domaines = st.multiselect("Domaines", DOMAINES, placeholder="Tous les domaines")
    choix_sources = st.multiselect("Sites", sorted({site(f.source) for f in fiches}),
                                   placeholder="Tous les sites")
    recherche = st.text_input("Recherche par mot-clé")
    st.divider()
    if st.button("🔄 Relancer la veille", use_container_width=True):
        executer()
        st.rerun()
    if st.button("Messi"):
        st.success("Le bouton Messi fonctionne !")

selection = [
    f for f in fiches
    if (not choix_domaines or f.fonction in choix_domaines)  # rien de coché = tout afficher
    and (not choix_sources or site(f.source) in choix_sources)
    and recherche.lower() in " ".join(f.en_dict().values()).lower()
]

# ---------- Onglets ----------
onglet_bord, onglet_fiches, onglet_apropos = st.tabs(["📊 Tableau de bord", "🗂️ Fiches", "ℹ️ À propos"])

with onglet_bord:
    c1, c2, c3 = st.columns(3)
    c1.metric("Fiches affichées", len(selection))
    c2.metric("Domaines couverts", len({f.fonction for f in selection} - {NON_RENSEIGNE}))
    dates = [f.date for f in selection if f.date != NON_RENSEIGNE]
    c3.metric("Publication la plus récente", max(dates) if dates else "—")

    st.subheader("Répartition par domaine")
    compte = pd.Series([f.fonction for f in selection]).value_counts()
    if compte.empty:
        st.info("Aucune fiche ne correspond aux filtres.")
    else:
        st.bar_chart(compte, color="#13315C")

with onglet_fiches:
    if not selection:
        st.info("Aucune fiche ne correspond aux filtres.")
    for f in selection:
        couleur = COULEURS.get(f.fonction, COULEURS[NON_RENSEIGNE])
        titre = f.agent if f.agent != NON_RENSEIGNE else f.resume[:90] + "…"
        st.markdown(f"""
<div class="carte" style="--c:{couleur}">
  <span class="badge">{f.fonction}</span>
  <h4 style="margin:.6rem 0 .4rem 0">{titre}</h4>
  <p class="champ">🏢 <b>Entreprise :</b> {valeur(f.entreprise)} &nbsp;·&nbsp;
     ⚙️ <b>Technologie :</b> {valeur(f.technologie)} &nbsp;·&nbsp;
     🎚️ <b>Autonomie :</b> {valeur(f.autonomie)}</p>
  <p class="champ">🎯 <b>Application :</b> {valeur(f.application)}</p>
  <p class="champ">📝 <b>Résumé :</b> {valeur(f.resume)}</p>
  <p class="champ">💡 <b>Impact potentiel :</b> {valeur(f.impact_potentiel)}</p>
  <p class="champ">📅 {valeur(f.date)} &nbsp;·&nbsp; <a href="{f.source}" target="_blank">🔗 Voir la source</a></p>
</div>
""", unsafe_allow_html=True)

    if selection:
        tableau = pd.DataFrame([f.en_dict() for f in selection])
        st.download_button("⬇️ Exporter en CSV", tableau.to_csv(index=False).encode("utf-8-sig"),
                           "fiches_veille_ia.csv", "text/csv")

with onglet_apropos:
    st.markdown("""
**Objectif** : collecter, analyser et classer les publications sur les agents IA
et leurs applications en management.

**Chaîne de traitement** : sources → collecte → analyse et classification → stockage → affichage.

**Domaines suivis** : Marketing · RH · Finance et comptabilité · Stratégie · Opérations.

Les informations absentes des sources sont indiquées *Non renseigné* : rien n'est inventé.

*Projet PRJINFO-01 – EMINES, Université Mohammed VI Polytechnique – livraison le 14 décembre 2026.*
""")
