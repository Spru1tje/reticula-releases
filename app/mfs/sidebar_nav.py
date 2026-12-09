"""v2.18.8: the technique navigation as collapsible categories (replaces the one long radio list).

- Each category is an expander; the category that holds the current page opens by itself.
- Every page is a button with a monochrome, scientific icon (assets/nav_icons/<name>.svg). The current page is highlighted.
- Navigation goes through pagestate.request(), so the unsaved-work guard and the 'nav' session key work as before.
- Single source of truth: st.session_state['nav']. The old radio widget with key 'nav' is gone; nothing else writes a widget under that key.
"""
from __future__ import annotations

import base64
import functools
import logging
import os

import streamlit as st

from mfs import pagestate as PS
from mfs import ui as UI

_LOG = logging.getLogger(__name__)

ICON_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "nav_icons")

# category label -> pages (every page of ui.NAV must appear exactly once; a test checks this)
CATEGORIES = [
    ("Start", ["Home"]),
    ("Workbench", ["Workbench"]),                       # v2.27.3: own category, the hub for work projects of every module
    ("Structure and diffraction", ["PXRD", "Structure (CIF)"]),
    ("Porosity and sorption", ["N2 sorption (BET/PSD)"]),
    ("Spectroscopy and elements", ["FTIR / Raman", "UV/Vis", "Photoluminescence", "1H NMR (digest)", "XPS", "ICP-OES / XRF"]),
    ("Thermal", ["TGA", "DSC"]),
    ("Microscopy and particles", ["SEM / TEM / EDX", "Zeta / DLS"]),
    ("Kinetics and bio", ["Kinetics & adsorption", "SDS-PAGE (Image Lab)"]),
    ("Figures, data and tools", ["Defect calculator", "Figure composer", "Reticon", "Batch processing", "SI export bundle",
                                 "Sample database", "Export guide", "Help and info"]),
]

# page -> icon file (without .svg)
ICON_FILE = {"Home": "home", "PXRD": "pxrd", "Structure (CIF)": "structure_cif", "N2 sorption (BET/PSD)": "sorption",
             "FTIR / Raman": "ftir", "UV/Vis": "uvvis", "Photoluminescence": "photolum", "1H NMR (digest)": "nmr", "XPS": "xps",
             "ICP-OES / XRF": "icp", "TGA": "tga", "DSC": "dsc", "SEM / TEM / EDX": "sem", "Kinetics & adsorption": "kinetics",
             "SDS-PAGE (Image Lab)": "sds", "Zeta / DLS": "zeta", "Defect calculator": "defect", "Figure composer": "composer",
             "Reticon": "reticon", "Batch processing": "batch", "SI export bundle": "si_export", "Sample database": "sample_db", "Workbench": "sample_db",
             "Export guide": "export_guide", "Help and info": "help"}


def icon_path(page: str) -> str:
    """The dark-ink base icon; the stroke is recoloured per row (light on the dark sidebar, navy on the selected row)."""
    name = ICON_FILE.get(page)
    return os.path.join(ICON_DIR, f"{name}.svg") if name else ""


ICON_ON_DARK = "#C9DCEB"     # icon stroke on the dark sidebar (light steel)
ICON_ON_ACCENT = "#0B1F3A"   # icon stroke on the selected row (light fill)


@functools.lru_cache(None)
def icon_uri(path: str, colour: str) -> str:
    """The SVG icon as a data URI with its stroke recoloured (the base files are drawn in #1F2D3D)."""
    with open(path, encoding="utf-8") as fh:
        svg = fh.read().replace("#1F2D3D", colour)
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def row_css(idx: int, page: str, selected: bool) -> str:
    """CSS for one row: the icon at the left edge, the label left-aligned after it."""
    path = icon_path(page)
    if not (path and os.path.isfile(path)):
        return ""
    uri = icon_uri(path, ICON_ON_ACCENT if selected else ICON_ON_DARK)
    sel = f'section[data-testid="stSidebar"] .st-key-nvw{idx}'
    return (f'{sel} button {{ justify-content:flex-start !important; text-align:left; padding-left:40px !important; '
            f'background-image:url("{uri}"); background-repeat:no-repeat; background-position:12px center; background-size:18px 18px; }}'
            f'{sel} button > div, {sel} button p {{ text-align:left !important; justify-content:flex-start !important; width:100%; }}')


def _label(page: str) -> str:
    return UI.DISPLAY.get(page, page)


def _pick(page: str):
    """on_click: go through the page-state guard (unsaved work asks first)."""
    PS.request(page)


def _streamlit_theme_is_dark() -> bool:
    """The dark palette (light text) is only applied on a dark or unknown Streamlit theme. On a light theme
    the light text is unreadable (v2.24.3); the sidebar switch stays, but then has no visible effect."""
    try:
        theme_type = st.context.theme.type
    except Exception as exc:
        _LOG.debug("Streamlit theme not available (%s); the dark palette is kept", exc)
        return True
    return theme_type != "light"


def render(pages_in_nav: list[str]) -> str:
    """Draws the categories in the sidebar and returns the current page."""
    current = st.session_state.get("nav") or "Home"
    if current not in pages_in_nav:
        current = "Home"
    st.session_state["nav"] = current
    css: list[str] = []
    idx = 0
    for cat, pages in CATEGORIES:
        has_current = current in pages
        with st.sidebar.expander(cat, expanded=has_current):
            for p in pages:
                idx += 1
                css.append(row_css(idx, p, p == current))
                with st.container(key=f"nvw{idx}"):
                    st.button(_label(p), key=f"nv_{p}", type="primary" if p == current else "tertiary",
                              on_click=_pick, args=(p,), width="stretch")
    st.sidebar.markdown("<style>" + "".join(css) + "</style>", unsafe_allow_html=True)
    # dark theme switch at the bottom of the sidebar (session setting; the sidebar itself stays dark)
    st.sidebar.markdown("---")
    dark = st.sidebar.toggle("Dark theme", key="rt_dark", value=st.session_state.get("rt_dark", True))   # v2.20: dark by default
    if dark and _streamlit_theme_is_dark():
        st.markdown(DARK_CSS, unsafe_allow_html=True)
    elif not _streamlit_theme_is_dark():
        st.markdown(LIGHT_CSS, unsafe_allow_html=True)
    return current

LIGHT_CSS = """
<style>
/* light theme (Reticula 2.24.3): secondary buttons and labels get dark text (#1F2937, 14.68:1 on white, AA).
   The primary colour (#8FC5E3) stays as configured; the dark theme is not touched by this block. */
[data-testid="stMain"] [data-testid="stBaseButton-secondary"], [data-testid="stMain"] button[kind="secondary"] { color:#1F2937 !important; }
[data-testid="stMain"] [data-testid="stBaseButton-secondary"] p, [data-testid="stMain"] button[kind="secondary"] p { color:#1F2937 !important; }
[data-testid="stMain"] label, [data-testid="stMain"] [data-testid="stWidgetLabel"] p, [data-testid="stMain"] [data-testid="stCaptionContainer"] p { color:#1F2937 !important; }
</style>
"""

DARK_CSS = """
<style>
/* dark theme (Reticula 2.19.2): main area, cards, inputs and text in the calm dark palette */
[data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stHeader"] { background:#0F172A !important; }
[data-testid="stMain"] p, [data-testid="stMain"] label, [data-testid="stMain"] li, [data-testid="stMain"] span,
[data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3, [data-testid="stMain"] h4 { color:#E2E8F0 !important; }
[data-testid="stMain"] [data-testid="stCaptionContainer"] p { color:#94A3B8 !important; }
[data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"] > div > div { background:#1E293B; border-color:#334155 !important; }
[data-testid="stExpander"] details { background:#1E293B !important; border-color:#334155 !important; }
[data-testid="stExpander"] summary p { color:#E2E8F0 !important; }
div[class*="st-key-data_"], div[class*="st-key-gal_"], div[class*="st-key-exportbar_"], div[class*="st-key-hm_"] { background:#1E293B !important; border-color:#334155 !important; }
.rt-hero, .rt-tile, .hm-step { background:#1E293B !important; border-color:#334155 !important; }
.rt-tile .h, .hm-tt, .hm-step .t, .hm-h { color:#E2E8F0 !important; }
.rt-tile .b, .hm-tx, .hm-step .d { color:#94A3B8 !important; }
[data-testid="stMain"] input, [data-testid="stMain"] textarea, [data-testid="stMain"] [data-baseweb="select"] > div,
[data-testid="stMain"] [data-testid="stNumberInput"] input { background:#0F172A !important; color:#E2E8F0 !important; border-color:#334155 !important; }
[data-testid="stTabs"] [role="tablist"] { background:#1E293B !important; border-color:#334155 !important; }
[data-testid="stTabs"] [role="tab"] { background:#0F172A !important; color:#CBD5E1 !important; border-color:#334155 !important; }
[data-testid="stTabs"] [role="tab"][aria-selected="true"] { background:#2E6F95 !important; color:#FFFFFF !important; }
[data-testid="stMain"] table, [data-testid="stMain"] [data-testid="stDataFrame"] { color:#E2E8F0; }
[data-testid="stMain"] div[data-testid="stVerticalBlockBorderWrapper"] { background:#1E293B !important; border-color:#334155 !important; }
[data-testid="stMain"] button[kind="secondary"], [data-testid="stMain"] [data-testid="stBaseButton-secondary"] { background:#1E293B !important; color:#E2E8F0 !important; border-color:#334155 !important; }
[data-testid="stMain"] [data-testid="stBaseButton-secondary"] p, [data-testid="stMain"] button[kind="secondary"] p { color:#E2E8F0 !important; }
[data-testid="stMain"] [data-testid="stFileUploaderDropzone"] { background:#0F172A !important; border-color:#334155 !important; }
[data-testid="stMain"] [data-testid="stFileUploaderDropzone"] * { color:#CBD5E1 !important; }
html body [data-testid="stMain"] div[class*="st-key-hm_intent_"], html body [data-testid="stMain"] div[class*="st-key-hm_tile_"], html body [data-testid="stMain"] div[class*="st-key-hm_lvl_"] { background:#1E293B !important; border-color:#334155 !important; }
[data-testid="stMain"] [data-testid="stNumberInput"] button { background:#1E293B !important; color:#E2E8F0 !important; }
</style>
"""
