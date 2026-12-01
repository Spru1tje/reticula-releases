"""CIF tab, figure extras and hkl indexing: pure functions, synthetic cells only (no measured data, no file from the repo)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pytest

from mfs import cif_figure as CF
from mfs import pxrd_hkl as HK


def test_parse_hkl_accepts_packed_and_spaced_forms():
    hk, bad = HK.parse_hkl("002, 110 020; 1-10 0 2 0")
    assert hk == [(0, 0, 2), (1, 1, 0), (0, 2, 0), (1, -1, 0)]
    assert bad == []


def test_parse_hkl_reports_unreadable_and_drops_repeats_and_000():
    hk, bad = HK.parse_hkl("002 002 000 xx")
    assert hk == [(0, 0, 2)]
    assert bad == ["xx"]


def test_cubic_002_position_is_textbook():
    M = np.eye(3) * 10.0                      # a = 10 Å cubic; d(002) = 5 Å
    r = HK.positions(M, [(0, 0, 2)], HK.CU_KA1)[0]
    assert r["d"] == pytest.approx(5.0)
    assert r["two_theta"] == pytest.approx(2 * np.degrees(np.arcsin(HK.CU_KA1 / 10.0)), rel=1e-9)   # ≈ 17.72°


def test_orthorhombic_uses_the_metric_not_just_the_index():
    M = np.diag([10.0, 20.0, 5.0])            # b is twice a: d(020) = 10 Å, d(110) = 1/sqrt(1/100 + 1/400)
    rows = {r["hkl"]: r for r in HK.positions(M, [(0, 2, 0), (1, 1, 0)], HK.CU_KA1)}
    assert rows[(0, 2, 0)]["d"] == pytest.approx(10.0)
    assert rows[(1, 1, 0)]["d"] == pytest.approx(1.0 / np.sqrt(1 / 100 + 1 / 400))


def test_unreachable_reflection_is_not_drawn():
    M = np.eye(3) * 0.5                       # d(001) = 0.5 Å < λ/2 (0.77 Å): no diffraction at Cu Kα
    r = HK.positions(M, [(0, 0, 1)], HK.CU_KA1)[0]
    assert r["two_theta"] is None
    fig, ax = plt.subplots(); ax.set_xlim(3, 50)
    drawn, skipped = HK.draw(ax, [r])
    assert drawn == [] and skipped == [(0, 0, 1)]
    plt.close(fig)


def test_draw_only_the_chosen_reflections_with_dotted_lines():
    M = np.eye(3) * 10.0
    rows = HK.positions(M, [(0, 0, 2), (1, 1, 0)], HK.CU_KA1)
    fig, ax = plt.subplots(); ax.set_xlim(3, 50)
    drawn, skipped = HK.draw(ax, rows)
    assert set(drawn) == {(0, 0, 2), (1, 1, 0)} and skipped == []
    dotted = [ln for ln in ax.get_lines() if ln.get_linestyle() not in ("-", "solid")]
    assert len(dotted) == 2
    labels = [t.get_text() for t in ax.texts]
    assert len(labels) == 2
    plt.close(fig)


def test_zone_label_and_elements_are_from_the_file():
    assert CF.zone_label((0, 0, 1)) == "[001]"
    assert CF.zone_label((1, -1, 0)) == "[1 -1 0]"
    sites = [{"el": "O"}, {"el": "K"}, {"el": "C"}, {"el": "C"}, {"el": "Xx"}]
    assert CF.elements_present(sites) == ["C", "O", "K", "Xx"]
    entries = CF.colour_key_entries(sites)
    assert [l for l, _ in entries] == ["C", "O", "K", "Xx"]       # only what occurs; no invented element


def test_scale_bar_is_ten_angstrom_in_data_units():
    fig, ax = plt.subplots(); ax.set_xlim(-20, 20); ax.set_ylim(-20, 20)
    CF.add_scale_bar(ax, 10.0, "10 Å")
    bar = [ln for ln in ax.get_lines() if ln.get_color() == "k"][-1]
    xs = bar.get_xdata()
    assert abs((xs[1] - xs[0]) - 10.0) < 1e-9
    assert any(t.get_text() == "10 Å" for t in ax.texts)
    plt.close(fig)


def test_export_writes_png_and_tiff_signatures():
    fig, ax = plt.subplots(); ax.plot([0, 1], [0, 1])
    out = CF.export(fig, dpi=60)
    assert out["png"][:8] == b"\x89PNG\r\n\x1a\n"
    assert out["tif"][:4] in (b"II*\x00", b"MM\x00*")
    plt.close(fig)


def test_real_bundled_cif_figure_and_hkl_indexing_run_end_to_end():
    """Integration on a bundled reference CIF (CeO2, cubic): the figure exports, and the hkl positions follow the file's cell."""
    from pathlib import Path
    from mfs import cif as CX, cifplot as CP
    path = Path(__file__).resolve().parents[1] / "references" / "library" / "CeO2.cif"
    S = CX.read(path.read_bytes(), path.name)
    S = S[0] if isinstance(S, list) else S
    a = float(S.M[0, 0])                       # cubic: the cell comes from the file, not from this test
    sites, bonds = S.grow("cell", part="all", supercell=(1, 1, 1), include_h=False)
    V = CP.view_matrix(S, "c")
    fig, ax = plt.subplots(figsize=(4, 4))
    CP.draw(ax, S, sites, bonds, style="ball", labels="none", show_cell=True, triad=True, view=V)
    CF.add_scale_bar(ax)
    CF.add_colour_key(ax, CF.colour_key_entries(sites))
    CF.add_title(ax, S.name if getattr(S, "name", None) else "CeO2", None, (0, 0, 1))
    out = CF.export(fig, dpi=72)
    assert out["png"][:8] == b"\x89PNG\r\n\x1a\n" and len(out["tif"]) > 100
    plt.close(fig)
    rows = HK.positions(S.M, [(2, 0, 0), (2, 2, 0)], HK.CU_KA1)
    d200 = a / 2
    assert rows[0]["d"] == pytest.approx(d200, rel=1e-9)
    assert rows[0]["two_theta"] == pytest.approx(2 * np.degrees(np.arcsin(HK.CU_KA1 / (2 * d200))), rel=1e-9)


def test_figure_title_combines_base_and_zone_and_never_overwrites():
    assert CF.figure_title("CeO2: packing, view c", (0, 0, 1)) == "CeO2: packing, view c, [001]"   # both on: combined
    assert CF.figure_title(None, (0, 0, 1)) == "[001]"                                              # title off: zone only
    assert CF.figure_title("CeO2: packing, view c", None) == "CeO2: packing, view c"                # zone off: base only
    assert CF.figure_title(None, None) is None                                                      # neither: no title


def test_export_renders_only_the_requested_format():
    fig, ax = plt.subplots(); ax.plot([0, 1], [0, 1])
    out = CF.export(fig, dpi=40, formats=("png",))
    assert set(out) == {"png"}
    plt.close(fig)
