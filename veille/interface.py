"""Étudiant 3 – Interface de consultation (Streamlit).

Lancer avec :  streamlit run veille/interface.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))  # pour que "import veille" marche

import streamlit as st

from veille.models import DOMAINES
from veille.stockage import lire_fiches

st.set_page_config(page_title="VeilleIA Manager", layout="wide")
st.title("VeilleIA Manager")
st.caption("Veille automatisée sur les agents IA appliqués au management")

fiches = lire_fiches()
domaine = st.selectbox("Domaine", ["Tous"] + DOMAINES)
if domaine != "Tous":
    fiches = [f for f in fiches if f.fonction == domaine]

if not fiches:
    st.info("Aucune fiche. Lancez d'abord : python main.py")

for fiche in fiches:
    with st.expander(f"{fiche.fonction} – {fiche.resume[:80]}"):
        st.json(fiche.en_dict())
        st.markdown(f"[Voir la source]({fiche.source})")
