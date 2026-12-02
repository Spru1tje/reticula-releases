"""Zeta bar chart: the individual runs (white dots) can be switched off (default on), and the ± SD on the value labels follows the
'± SD' tick. Both states are tested: the function directly, and the real Zeta page with AppTest (synthetic example data)."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _dots(ax):
    from matplotlib.collections import PathCollection
    return [c for c in ax.collections if isinstance(c, PathCollection)]


def _zs_runs():
    zs = pd.DataFrame({"sample": ["A", "B"], "label": ["A", "B"], "zeta": [-20.0, 15.0], "zeta_sd": [1.0, 2.0]})
    runs = pd.DataFrame({"sample": ["A", "A", "A", "B", "B"], "zeta": [-19.0, -21.0, -20.0, 14.0, 16.0]})
    return zs, runs


def test_runs_drawn_by_default_and_removed_when_off():
    from mfs import zeta_plot as ZP
    zs, runs = _zs_runs()
    fig, ax = plt.subplots(); ZP.draw_zeta_bars(ax, zs, runs)                 # default
    assert len(_dots(ax)) == 2, "default must show the runs (one dot group per sample with >1 run)"
    plt.close(fig)
    fig, ax = plt.subplots(); ZP.draw_zeta_bars(ax, zs, runs, show_runs=False)
    assert _dots(ax) == [], "show_runs=False must leave out the white dots"
    assert len(ax.patches) == 2, "the bars themselves stay"
    plt.close(fig)


def test_sd_text_follows_its_tick_on_the_bar_chart():
    from mfs import zeta_plot as ZP
    zs, runs = _zs_runs()
    fig, ax = plt.subplots(); ZP.draw_zeta_bars(ax, zs, runs)
    assert any("±" in t.get_text() for t in ax.texts), "default: the ± SD is written"
    plt.close(fig)
    fig, ax = plt.subplots(); ZP.draw_zeta_bars(ax, zs, runs, show_sd_text=False)
    texts = [t.get_text() for t in ax.texts]
    assert not any("±" in t for t in texts), texts
    assert "-20.0 mV" in texts and "15.0 mV" in texts
    plt.close(fig)


@pytest.fixture
def zeta_app(tmp_path, monkeypatch):
    """The real app, Zeta page. Records, per figure drawn, its collection types and its texts (the zeta bar chart is the first)."""
    monkeypatch.setenv("MFS_STORE", str(tmp_path / "store.json"))
    import mfs.perf as PF
    figs = []
    _orig = PF.preview_png

    def record(fig, dpi=200, lock=None):
        ax = fig.axes[0]
        figs.append(([type(c).__name__ for c in ax.collections], [t.get_text() for t in ax.texts]))
        return _orig(fig, dpi, lock)
    monkeypatch.setattr(PF, "preview_png", record)
    from streamlit.testing.v1 import AppTest
    a = AppTest.from_file(os.path.join(HERE, "app.py"), default_timeout=300)
    a.run()
    a.button(key="nv_Zeta / DLS").click().run()
    assert not a.exception, [e.value for e in a.exception][:2]
    return a, figs


def test_page_runs_per_sample_default_all_and_empty_removes_dots(zeta_app):
    a, figs = zeta_app
    ms = a.multiselect(key="zeta_bar_runs_s")
    assert list(ms.value) == list(ms.options) and len(ms.options) >= 2, "all samples are shown by default"
    assert "PathCollection" in figs[0][0], f"runs should be drawn by default, got {figs[0][0]}"
    n = len(figs)
    ms.set_value([]).run()
    assert not a.exception, [e.value for e in a.exception][:2]
    assert len(figs) > n and "PathCollection" not in figs[n][0], f"no run dots when no sample is ticked, got {figs[n][0] if len(figs) > n else None}"
    n = len(figs)
    a.multiselect(key="zeta_bar_runs_s").set_value(list(ms.options)[:1]).run()
    assert not a.exception, [e.value for e in a.exception][:2]
    assert len(figs) > n and "PathCollection" in figs[n][0], "one sample ticked: its runs are drawn"


def test_page_sd_tick_controls_the_pm_on_the_zeta_chart(zeta_app):
    a, figs = zeta_app
    assert a.checkbox(key="zeta_show_sd").value is True
    assert any("±" in t for t in figs[0][1]), f"SD on: expected ± on the bar chart, got {figs[0][1]}"
    n = len(figs)
    a.checkbox(key="zeta_show_sd").uncheck().run()
    assert not a.exception, [e.value for e in a.exception][:2]
    assert len(figs) > n and not any("±" in t for t in figs[n][1]), f"SD off: no ± on the bar chart, got {figs[n][1] if len(figs) > n else None}"


def test_value_labels_and_error_bars_can_be_switched_off():
    from mfs import zeta_plot as ZP
    zs, runs = _zs_runs()
    fig, ax = plt.subplots(); ZP.draw_zeta_bars(ax, zs, runs, show_values=False)
    assert list(ax.texts) == [], "value labels off: no text on the bars"
    plt.close(fig)
    fig, ax = plt.subplots(); ZP.draw_zeta_bars(ax, zs, runs, show_errorbars=False)
    from matplotlib.collections import LineCollection
    assert not [c for c in ax.collections if isinstance(c, LineCollection)], "error bars off: no error-bar lines"
    plt.close(fig)


def test_bar_width_is_used_when_set():
    from mfs import zeta_plot as ZP
    zs, runs = _zs_runs()
    fig, ax = plt.subplots(); ZP.draw_zeta_bars(ax, zs, runs, width=0.3)
    assert all(abs(p.get_width() - 0.3) < 1e-9 for p in ax.patches)
    plt.close(fig)
    fig, ax = plt.subplots(); ZP.draw_zeta_bars(ax, zs, runs)
    assert all(abs(p.get_width() - 0.65) < 1e-9 for p in ax.patches), "auto width unchanged for two samples"
    plt.close(fig)


def test_runs_can_be_switched_per_sample():
    from mfs import zeta_plot as ZP
    zs, runs = _zs_runs()
    fig, ax = plt.subplots(); ZP.draw_zeta_bars(ax, zs, runs, show_runs=["B"])          # only sample B's runs
    assert len(_dots(ax)) == 1, "one sample ticked: one dot group"
    plt.close(fig)
    fig, ax = plt.subplots(); ZP.draw_zeta_bars(ax, zs, runs, show_runs=[])
    assert _dots(ax) == [], "no sample ticked: no dots"
    plt.close(fig)


def test_zro2_sample_gets_its_dots_when_selected_by_label():
    """The page offers the chart LABEL ('ZrO$_2$') in the runs selector; the sample name is 'ZrO2'. Both must match."""
    from mfs import zeta_plot as ZP
    zs = pd.DataFrame({"sample": ["ZrO2", "PM"], "label": ["ZrO$_2$", "PM"], "zeta": [30.0, -9.0], "zeta_sd": [1.0, 1.0]})
    runs = pd.DataFrame({"sample": ["ZrO2", "ZrO2", "PM", "PM"], "zeta": [31.0, 29.0, -9.5, -8.5]})
    fig, ax = plt.subplots(); ZP.draw_zeta_bars(ax, zs, runs, show_runs=["ZrO$_2$"])
    assert len(_dots(ax)) == 1, "ZrO2 selected by its label must get its dots"
    plt.close(fig)
    fig, ax = plt.subplots(); ZP.draw_zeta_bars(ax, zs, runs, show_runs=["ZrO$_2$", "PM"])
    assert len(_dots(ax)) == 2, "both selected by label: two dot groups"
    plt.close(fig)
