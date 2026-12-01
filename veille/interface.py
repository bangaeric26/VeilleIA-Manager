"""Tableau de bord Streamlit de VeilleIA Manager."""
import sys
from html import escape
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent.parent))

from veille.collecte import SOURCES_RSS
from veille.models import DOMAINES, NON_RENSEIGNE
from veille.pipeline import executer
from veille.stockage import lire_fiches

ICONES_DOMAINES = {
    "Marketing": "📣",
    "RH": "👥",
    "Finance et comptabilité": "📊",
    "Stratégie": "🧭",
    "Opérations": "⚙️",
}

st.set_page_config(page_title="VeilleIA Manager", page_icon="📡", layout="wide")


TRADUCTIONS_ARABES = {
    "Marketing": "التسويق",
    "HR": "الموارد البشرية",
    "Finance and accounting": "المالية والمحاسبة",
    "Strategy": "الاستراتيجية",
    "Operations": "العمليات",
    "Not provided": "غير متوفر",
    "Sample publication": "منشور تجريبي",
    "Publication details": "تفاصيل المنشور",
    "Company": "الشركة",
    "Technology": "التقنية",
    "Autonomy": "الاستقلالية",
    "Application": "التطبيق",
    "Potential impact": "الأثر المحتمل",
    "Observatory for AI agents in management.": "مرصد وكلاء الذكاء الاصطناعي في الإدارة.",
    "Run analysis": "تشغيل التحليل",
    "Collecting and analysing publications…": "جارٍ جمع المنشورات وتحليلها…",
    "Demo mode · Analysis of the local sample dataset": "الوضع التجريبي · تحليل عينة البيانات المحلية",
    "Analysis complete": "اكتمل التحليل",
    "Archived records": "البطاقات المؤرشفة",
    "Domains covered": "المجالات المشمولة",
    "Latest publication": "أحدث منشور",
    "Domain overview": "نظرة عامة على المجالات",
    "Analysed records by domain.": "توزيع البطاقات المحللة حسب المجال.",
    "No records analysed.": "لا توجد بطاقات محللة.",
    "About the project": "حول المشروع",
    "Publications": "المنشورات",
    "Keyword search": "البحث بكلمة مفتاحية",
    "Agent, company, technology…": "الوكيل، الشركة، التقنية…",
    "Domain": "المجال",
    "All domains": "جميع المجالات",
    "Filter by site": "التصفية حسب الموقع",
    "All sources": "جميع المصادر",
    "Active filters": "عوامل التصفية النشطة",
    "records shown": "بطاقة معروضة",
    "No records match your search.": "لا توجد بطاقات تطابق بحثك.",
    "Export results": "تصدير النتائج",
}


def traduire(francais, anglais, arabe=None):
    langue = st.session_state.get("langue_interface", "Français")
    if langue == "العربية":
        return arabe if arabe is not None else TRADUCTIONS_ARABES.get(anglais, anglais)
    return anglais if langue == "English" else francais


def nom_domaine(domaine):
    return traduire(domaine, {
        "RH": "HR", "Finance et comptabilité": "Finance and accounting",
        "Stratégie": "Strategy", "Opérations": "Operations", NON_RENSEIGNE: "Not provided",
    }.get(domaine, domaine))


def champ_texte(texte):
    return traduire(NON_RENSEIGNE, "Not provided") if texte == NON_RENSEIGNE else texte


st.markdown("""
<style>
[data-testid="stAppViewContainer"] {background:#0a1020;color:#eaf0fc}
[data-testid="stHeader"] {background:#0a1020}
.block-container {max-width:78rem;padding:3rem 2rem 4rem}
[data-testid="stAppViewContainer"] :is(h1,h2,h3, label, [data-testid="stCaptionContainer"] p) {color:#eaf0fc}
[data-testid="stMetric"] {border:1px solid #283651;border-radius:16px;background:#111a2e;padding:1rem 1.15rem;color:#eaf0fc}
[data-testid="stMetricValue"] {color:#dce8ff;font-weight:650}
[data-testid="stMetricLabel"] p {color:#c3cee4}
[data-testid="stVerticalBlockBorderWrapper"] {border-color:#283651}
[data-testid="stExpander"] details {background:#111a2e;border-color:#283651;color:#eaf0fc}
[data-testid="stExpander"] summary p {color:#eaf0fc}
[data-testid="stDownloadButton"] button {
    background:#192741;color:#f0f5ff;border:1px solid #3a5074;border-radius:10px
}
.st-key-lancer_analyse button {
    color:#ffe4d4;font-weight:750;font-size:1.35rem;min-height:3rem;padding:.5rem .25rem;
    border:0;border-radius:0;background:transparent;position:relative;
}
.st-key-lancer_analyse button p {font-size:inherit;font-weight:inherit}
.st-key-lancer_analyse button::after {
    content:"";position:absolute;bottom:.12rem;left:.15rem;right:.15rem;height:2px;
    background:linear-gradient(90deg,#efb08c,#b78bd0 65%,transparent);
    transform:scaleX(.65);transform-origin:left;transition:transform .2s ease;
}
.st-key-lancer_analyse button:is(:hover,:focus-visible) {color:#ffe4d4;background:transparent}
.st-key-lancer_analyse button:is(:hover,:focus-visible)::after {transform:scaleX(1)}
.st-key-lancer_analyse button [data-testid="stIconMaterial"] {color:#ddb2eb;font-size:1.55rem}
.filtre-actif {display:flex;align-items:center;gap:.5rem;margin:.05rem 0;color:#ead6ee;font-size:.9rem}
.filtre-actif::before {content:"";width:.42rem;height:.42rem;background:#ddb2eb;transform:rotate(45deg)}
.filtre-actif strong {color:#f0c3aa}
.bilan-veille {
    background:#2b2238;color:#eedbf1;border-left:3px solid #c89abb;
    border-radius:8px;padding:.8rem 1rem;margin:0
}
.bilan-veille strong {color:#f4c9b1}
@media(prefers-reduced-motion:reduce) {.st-key-lancer_analyse button::after {transition:none}}
[data-testid="stTextInput"] input {
    background:#111a2e;color:#eaf0fc;border-color:#344567
}
[data-testid="stTextInput"] input::placeholder {color:#a6b5d3}
.hero {
    position:relative;overflow:hidden;isolation:isolate;padding:clamp(1.5rem,5vw,3.5rem);
    background:linear-gradient(115deg,#17243a 22%,#292139 65%,#472e43);
    border:1px solid #384e67;border-radius:24px;margin-bottom:.5rem
}
.hero p,.hero h1 {position:relative;z-index:1}
.hero .eyebrow {font-size:.76rem;letter-spacing:.13em;font-weight:700;color:#e8bb9c;margin:0}
.hero h1 {font-size:clamp(2.4rem,6vw,4.8rem);letter-spacing:-.065em;line-height:1.05;padding:.65rem 0;margin:0}
.hero .intro {color:#cbd9ef;max-width:28rem;margin:.3rem 0 0;font-size:1.05rem}
.radar {
    position:absolute;right:4%;top:50%;transform:translateY(-50%);width:34%;
    aspect-ratio:1;border-radius:50%;pointer-events:none;
    background:
        radial-gradient(circle at 60% 35%,#efc3a4 0 3px,transparent 5px),
        radial-gradient(circle at 28% 64%,#dd9fbd 0 3px,transparent 5px),
        radial-gradient(circle at 71% 70%,#efc3a4 0 3px,transparent 5px),
        repeating-radial-gradient(circle,transparent 0 17px,#e4aa8a66 18px 19px),
        conic-gradient(from 280deg,transparent 0deg,#e4aa8a40 62deg,transparent 63deg);
    mask-image:radial-gradient(circle,#000 45%,transparent 72%)
}
.resultat {padding:.9rem 1.05rem;margin:.35rem 0 .1rem;border:1px solid #2a3955;border-radius:14px;background:#111a2e}
.resultat h3 {margin:0;padding:.4rem 0;font-size:1.25rem}
.resultat p {margin:.25rem 0;color:#c2cde3;overflow-wrap:anywhere}
.resultat .meta {color:#e8bb9c;font-size:.8rem;font-weight:650;letter-spacing:.04em}
.resultat a {color:#efc3a4}
.barre {margin:.75rem 0;color:#dce7fa;font-size:.87rem}
.barre p {display:flex;justify-content:space-between;gap:.75rem;margin:0 0 .25rem}
.barre progress {width:100%;height:.44rem;display:block;accent-color:#d4a18b}
.radar-panel {
    border:1px solid #344567;border-radius:20px;padding:1.05rem;margin-bottom:.65rem;
    background:radial-gradient(ellipse at top right,#392b42,#161b2c 75%);
}
.radar-panel h2 {font-size:1.35rem;letter-spacing:-.035em;margin:0;padding:0}
.radar-panel p {color:#c3cee4;font-size:.9rem;margin:.35rem 0 0}
.resultat .demo {color:#c3cee4;font-weight:400}
@media(max-width:640px) {.block-container{padding-inline:1rem}.radar{opacity:.35;width:58%;right:-15%}}
</style>
""", unsafe_allow_html=True)


def domaine_source(source: str) -> str:
    return urlparse(source).hostname or NON_RENSEIGNE


def afficher_fiche(fiche):
    titre = fiche.agent if fiche.agent != NON_RENSEIGNE else fiche.application
    if titre == NON_RENSEIGNE:
        titre = fiche.resume
    url = urlparse(fiche.source)
    origine = domaine_source(fiche.source)
    if url.scheme in {"http", "https"} and url.netloc:
        origine = f'<a href="{escape(fiche.source)}" target="_blank" rel="noopener noreferrer">{escape(origine)} ↗</a>'
    else:
        origine = escape(champ_texte(origine))

    st.markdown(f"""
<article class="resultat">
  <p class="meta">{escape(nom_domaine(fiche.application))} · {escape(champ_texte(fiche.date))}</p>
  <h3>{escape(champ_texte(titre))}</h3>
  {f'<p>{escape(champ_texte(fiche.resume))}</p>' if fiche.resume != titre else ''}
  <p class="demo">{origine}</p>
</article>
""", unsafe_allow_html=True)
    with st.expander(traduire("Détails de la fiche", "Publication details")):
        for libelle, valeur in (
            (traduire("Entreprise", "Company"), fiche.entreprise),
            (traduire("Technologie", "Technology"), fiche.technologie),
            (traduire("Niveau d’autonomie", "Autonomy level", "مستوى الاستقلالية"), fiche.autonomie),
            (traduire("Agent", "Agent", "الوكيل"), fiche.agent),
            (traduire("Application managériale", "Management application", "التطبيق الإداري"), nom_domaine(fiche.application)),
            (traduire("Fonction", "Function", "الوظيفة"), fiche.fonction),
            (traduire("Impact managérial potentiel", "Potential management impact", "الأثر الإداري المحتمل"), fiche.impact_potentiel),
        ):
            st.write(f"**{libelle}**")
            st.text(champ_texte(valeur))


fiches = lire_fiches()

_, langue = st.columns([5, 1])
with langue:
    langue_choisie = st.selectbox("Langue", ["Français", "English", "العربية"], key="langue_interface")

if langue_choisie == "العربية":
    st.markdown("""
<style>
.hero .intro, .bilan-veille, .radar-panel, .filtre-actif,
.resultat .meta, [data-testid="stMetricLabel"],
[data-testid="stWidgetLabel"], [data-testid="stHeading"] {direction:rtl;text-align:right}
</style>
""", unsafe_allow_html=True)

st.markdown(f"""
<header class="hero">
  <div class="radar" aria-hidden="true"></div>
  <p class="eyebrow">EMINES · UNIVERSITÉ MOHAMMED VI POLYTECHNIQUE</p>
  <h1>VeilleIA Manager</h1>
  <p class="intro">{traduire("Observatoire des agents IA appliqués au management.", "Observatory for AI agents in management.")}</p>
</header>
""", unsafe_allow_html=True)

action, mode = st.columns([1, 2])
with action:
    if st.button(traduire("Lancer l’analyse", "Run analysis"), icon=":material/radar:",
                 type="tertiary", key="lancer_analyse"):
        with st.spinner(traduire("Collecte et analyse des publications…", "Collecting and analysing publications…")):
            bilan = executer()
            fiches = lire_fiches()
        st.session_state["bilan_veille"] = bilan

with mode:
    if SOURCES_RSS:
        nombre_flux = len(SOURCES_RSS)
        with st.expander(traduire(
            f"Sources configurées ({nombre_flux})",
            f"Configured feeds ({nombre_flux})",
            f"المصادر المهيأة ({nombre_flux})",
        )):
            for url_flux in SOURCES_RSS:
                adresse = urlparse(url_flux)
                st.link_button(f"{adresse.netloc}{adresse.path}", url_flux)
    else:
        st.caption(traduire("Aucun flux configuré", "No feeds configured"))
    if "bilan_veille" in st.session_state:
        bilan = st.session_state["bilan_veille"]
        traites = bilan["publications_collectees"]
        retenus = bilan["fiches_retenues"]
        titre_bilan = traduire("Analyse terminée", "Analysis complete")
        detail_bilan = traduire(
            f"Dernière collecte : {traites} publications traitées, {retenus} fiches retenues.",
            f"Latest run: {traites} publications processed, {retenus} records retained.",
            f"في آخر عملية جمع، تمت معالجة {traites} منشورات واختيار {retenus} بطاقات.",
        )
        st.markdown(
            f'<p class="bilan-veille" role="status"><strong>{titre_bilan}</strong> · {detail_bilan}</p>',
            unsafe_allow_html=True,
        )

compte = pd.Series([fiche.application for fiche in fiches], dtype=str).value_counts()
sites = sorted(
    {domaine_source(fiche.source) for fiche in fiches}
    | {domaine_source(url_flux) for url_flux in SOURCES_RSS}
)
derniere_date = max((fiche.date for fiche in fiches if fiche.date != NON_RENSEIGNE), default="—")
collecte_recente, total, domaines, recent = st.columns(4)
dernier_bilan = st.session_state.get("bilan_veille")
collecte_recente.metric(
    traduire("Fiches de la dernière collecte", "Records from latest run", "بطاقات آخر عملية جمع"),
    dernier_bilan["fiches_retenues"] if dernier_bilan is not None else "—",
)
total.metric(
    traduire("Fiches archivées", "Archived records"),
    len(fiches),
    help=traduire(
        "Total des fiches enregistrées au fil des collectes, y compris celles provenant de sources retirées.",
        "Total records saved across runs, including records from removed feeds.",
        "إجمالي البطاقات المحفوظة عبر عمليات الجمع، بما فيها البطاقات من المصادر المحذوفة.",
    ),
)
domaines.metric(traduire("Domaines représentés", "Domains covered"), len(set(compte.index) - {NON_RENSEIGNE}))
recent.metric(traduire("Dernière publication", "Latest publication"), derniere_date)

flux, apercu = st.columns([2.25, 1], gap="large")
with apercu:
    st.markdown(f"""
<section class="radar-panel">
  <h2>{traduire("Panorama des domaines", "Domain overview")}</h2>
  <p>{traduire("Répartition des fiches analysées par domaine.", "Analysed records by domain.")}</p>
</section>
""", unsafe_allow_html=True)
    for domaine, quantite in compte.items():
        nom = escape(nom_domaine(domaine))
        st.markdown(f"""
<div class="barre">
  <p><span>{nom}</span><strong>{quantite}</strong></p>
  <progress value="{quantite}" max="{len(fiches)}" aria-label="{nom}"></progress>
</div>
""", unsafe_allow_html=True)
    if compte.empty:
        st.caption(traduire("Aucune fiche analysée.", "No records analysed."))
    st.divider()
    with st.expander(traduire("À propos du projet", "About the project")):
        st.caption("PRJINFO-01 · EMINES, Université Mohammed VI Polytechnique")
        st.write(traduire(
            "L’agent collecte des publications, les analyse et les classe par domaine. "
            "Les champs absents des sources sont indiqués comme « Non renseigné ».",
            "The agent collects and analyses publications and classifies them by domain. "
            "Missing fields are marked as “Not provided”.",
            "يجمع الوكيل المنشورات ويحللها ويصنفها حسب المجال. وتظهر الحقول الناقصة بعبارة «غير متوفر».",
        ))

with flux:
    st.header(traduire("Publications", "Publications"))
    recherche = st.text_input(traduire("Recherche par mot-clé", "Keyword search"),
                              placeholder=traduire("Agent, entreprise, technologie…", "Agent, company, technology…"),
                              key="recherche").strip().casefold()
    filtre_domaines, filtre_sources = st.columns([2, 1])
    libelles_domaines = {
        domaine: f"{ICONES_DOMAINES.get(domaine, '◇')}  {nom_domaine(domaine)}"
        for domaine in dict.fromkeys([*DOMAINES, *compte.index])
    }
    libelles_sites = {site: f"🌐  {champ_texte(site)}" for site in sites}
    with filtre_domaines:
        domaine_choisi = st.selectbox(
            traduire("Domaine", "Domain"), list(libelles_domaines),
            index=None, placeholder=traduire("Tous les domaines", "All domains"), key="domaine_actif",
            format_func=libelles_domaines.__getitem__,
        )
    with filtre_sources:
        site_choisi = st.selectbox(traduire("Filtrer par site", "Filter by site"), sites, index=None,
                                  placeholder=traduire("Toutes les sources", "All sources"), key="site_actif",
                                  format_func=libelles_sites.__getitem__)

    filtres_actifs = [escape(nom_domaine(domaine_choisi))] if domaine_choisi is not None else []
    if site_choisi is not None:
        filtres_actifs.append(escape(champ_texte(site_choisi)))
    if filtres_actifs:
        st.markdown(
            f'<p class="filtre-actif">{traduire("Veille ciblée", "Active filters")} '
            f'<strong>{" · ".join(filtres_actifs)}</strong></p>',
            unsafe_allow_html=True,
        )

    selection = [
        fiche for fiche in fiches
        if (domaine_choisi is None or fiche.application == domaine_choisi)
        and (site_choisi is None or domaine_source(fiche.source) == site_choisi)
        and recherche in " ".join(fiche.en_dict().values()).casefold()
    ]
    selection.sort(key=lambda fiche: (fiche.date != NON_RENSEIGNE, fiche.date), reverse=True)
    st.caption(f"{len(selection)} / {len(fiches)} {traduire('fiches affichées', 'records shown')}")
    if not selection:
        st.info(traduire("Aucune fiche ne correspond à ta recherche.", "No records match your search."))
    for fiche in selection:
        afficher_fiche(fiche)
    if selection:
        csv = pd.DataFrame([fiche.en_dict() for fiche in selection]).to_csv(index=False)
        st.download_button(traduire("Exporter les résultats", "Export results"), csv.encode("utf-8-sig"),
                           "fiches_veille_ia.csv", "text/csv")
