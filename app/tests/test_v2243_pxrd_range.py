"""v2.24.3: the PXRD 2θ slider runs 0–120 °2θ, and a range beyond the measured data is flagged, not filled in. Source-level check (no browser)."""
import re
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "mfs" / "pages" / "spectra.py"


def test_pxrd_two_theta_slider_is_0_to_120():
    s = SRC.read_text(encoding="utf-8")
    assert re.search(r'slider_in\(c1, "2θ range \(°\)", 0\.0, 120\.0,', s)


def test_pxrd_warns_when_range_exceeds_data():
    s = SRC.read_text(encoding="utf-8")
    assert "measured data end at" in s and "nothing is extrapolated" in s
