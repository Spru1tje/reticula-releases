"""WCAG AA contrast (4.5:1 for normal text) for the light-theme colours the app puts on a light background.

The pairs are the colours that actually appear in the app's own CSS (mfs/sidebar_nav.py DARK_CSS, the primary colour in
.streamlit/config.toml). A pair below 4.5:1 fails. Dark-palette text on a light background is not used in the light theme,
because the dark CSS is only applied on a dark or unknown theme (see _streamlit_theme_is_dark)."""
import os
import re

import pytest

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIN_RATIO = 4.5


def _lum(hex_colour):
    h = hex_colour.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))

    def f(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def ratio(a, b):
    la, lb = sorted([_lum(a), _lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _primary_colour():
    with open(os.path.join(APP, ".streamlit", "config.toml"), encoding="utf-8") as fh:
        m = re.search(r'primaryColor\s*=\s*"(#[0-9A-Fa-f]{6})"', fh.read())
    return m.group(1)


@pytest.mark.parametrize("text, background", [
    ("#31333F", "#FFFFFF"),   # Streamlit light text on white
    ("#31333F", "#F0F2F6"),   # Streamlit light text on the light grey background
])
def test_streamlit_light_text_meets_aa(text, background):
    assert ratio(text, background) >= MIN_RATIO


def _light_css_text_colour():
    """The dark text colour the light-theme CSS sets on secondary buttons and labels (sidebar_nav.LIGHT_CSS)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("sidebar_nav_probe", os.path.join(APP, "mfs", "sidebar_nav.py"))
    src = open(spec.origin, encoding="utf-8").read()
    m = re.search(r"LIGHT_CSS = \"\"\"(.*?)\"\"\"", src, re.S)
    assert m, "LIGHT_CSS block not found in sidebar_nav.py"
    colours = set(re.findall(r"color:\s*(#[0-9A-Fa-f]{6})", m.group(1)))
    assert colours, "no colour in LIGHT_CSS"
    return colours


def test_light_css_text_meets_aa_on_white_and_light_grey():
    for colour in _light_css_text_colour():
        assert ratio(colour, "#FFFFFF") >= MIN_RATIO, colour
        assert ratio(colour, "#F0F2F6") >= MIN_RATIO, colour


def test_primary_colour_is_unchanged_by_the_light_theme_decision():
    """Decision (a): the primary colour stays as configured; only secondary text on light is changed."""
    assert _primary_colour() == "#8FC5E3"
