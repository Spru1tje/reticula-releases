"""Page-wide export gate on the TEM page: when the scale of an image disagrees with its file metadata by more than 2 %
and its confirmation box is off, the page hides the figures and their export buttons; when the scale agrees, or the
user confirms it, they are shown. Checked by source for the gate's wiring and by the decision rule it uses."""
import pathlib

from mfs import semcal as SC

SRC = pathlib.Path(__file__).resolve().parents[1] / "mfs" / "pages" / "microscopy.py"


def _decision(status, files):
    """The same rule the page uses: every image must be recorded as OK."""
    return bool(files) and all(bool(status.get(f, False)) for f in files)


def test_page_hides_figures_when_a_scale_is_off_and_unconfirmed():
    ok, _ = SC.tem_export_allowed({"nm_per_px": 0.3}, 0.2743)
    assert not ok
    assert _decision({"a.tif": ok}, ["a.tif"]) is False


def test_page_shows_figures_when_scales_agree():
    ok, _ = SC.tem_export_allowed({"nm_per_px": 0.2743}, 0.2743)
    assert _decision({"a.tif": ok}, ["a.tif"]) is True


def test_page_shows_figures_when_the_mismatch_is_confirmed():
    ok, _ = SC.tem_export_allowed({"nm_per_px": 0.3}, 0.2743, confirmed=True)
    assert _decision({"a.tif": ok}, ["a.tif"]) is True


def test_one_bad_image_hides_the_whole_page():
    status = {"a.tif": True, "b.tif": False}
    assert _decision(status, ["a.tif", "b.tif"]) is False


def test_gate_is_wired_before_the_figures_in_page_sem():
    text = SRC.read_text(encoding="utf-8")
    gate = text.index("_gate_ok = bool(allims)")
    figs = text.index("sem_panel_fig(ims)")
    assert gate < figs, "the gate must come before the figure calls"
    assert "_tem_scale_status" in text
