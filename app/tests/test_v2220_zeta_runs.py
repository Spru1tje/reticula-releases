"""v2.22.x zeta page: run-to-sample assignment, several files in one graph, and the zeta bar chart. Synthetic data only."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from mfs import readers as R
from mfs import zeta_plot as ZP


def _zeta(samples, recs, zetas):
    summ = pd.DataFrame({"sample": samples, "rec": recs, "run": [r + 1 for r in recs], "z_avg": [100.0] * len(recs),
                         "pdi": [0.1] * len(recs), "zeta": zetas})
    dist = pd.DataFrame({"sample": samples, "rec": recs, "size_nm": [10.0] * len(recs), "intensity": [1.0] * len(recs)})
    return {"summary": summ, "dist": dist, "zdist": None, "note": ""}


def test_assign_samples_moves_one_run_and_keeps_default():
    z = _zeta(["A", "A", "A"], [0, 1, 2], [-20.0, -21.0, -22.0])
    same = R.assign_samples(z, {})
    assert list(same["summary"]["sample"]) == ["A", "A", "A"]
    moved = R.assign_samples(z, {1: "B"})
    assert list(moved["summary"]["sample"]) == ["A", "B", "A"]
    assert list(moved["dist"]["sample"]) == ["A", "B", "A"]


def test_select_records_drops_unticked_runs():
    z = _zeta(["A", "A", "B"], [0, 1, 2], [-20.0, -21.0, -30.0])
    kept = R.select_records(z, [0, 2])
    assert list(kept["summary"]["rec"]) == [0, 2]
    assert list(kept["dist"]["rec"]) == [0, 2]


def test_merge_three_files_rec_is_exact_and_contiguous_per_file():
    a = _zeta(["A", "A", "A"], [0, 1, 2], [-20.0, -21.0, -22.0])
    b = _zeta(["B", "B"], [0, 1], [-25.0, -26.0])
    c = _zeta(["C", "C"], [0, 1], [-30.0, -31.0])
    m = R.merge_zetasizer([("f1.dts", a), ("f2.dts", b), ("f3.dts", c)])
    assert list(m["summary"]["rec"]) == [0, 1, 2, 3, 4, 5, 6]          # 3 + 2 + 2 records: each file contiguous, files do not overlap
    assert list(m["summary"]["file"]) == ["f1.dts"] * 3 + ["f2.dts"] * 2 + ["f3.dts"] * 2
    assert list(m["dist"]["rec"]) == [0, 1, 2, 3, 4, 5, 6]


def test_merge_with_unticked_run_keeps_rec_unique():
    a = _zeta(["A", "A", "A"], [0, 1, 2], [-20.0, -21.0, -22.0])
    a = R.select_records(a, [0, 2])                                   # run 1 unticked: its record number is missing from file a
    b = _zeta(["B", "B"], [0, 1], [-25.0, -26.0])
    m = R.merge_zetasizer([("f1.dts", a), ("f2.dts", b)])
    recs = list(m["summary"]["rec"])
    assert len(recs) == len(set(recs)) == 4                           # unique record numbers across both files
    assert recs == [0, 2, 3, 4]                                       # the gap inside file a stays; no run of file b overlaps it


def test_merge_two_files_keeps_both_and_adds_file_column():
    a = _zeta(["A"], [0], [-20.0])
    b = _zeta(["A"], [0], [-25.0])
    m = R.merge_zetasizer([("f1.dts", a), ("f2.dts", b)])
    assert len(m["summary"]) == 2
    assert set(m["summary"]["file"]) == {"f1.dts", "f2.dts"}
    assert m["summary"]["rec"].is_unique                      # records shifted per file, no clash


def test_bar_chart_single_sample_draws_one_bar_and_runs():
    zs = pd.DataFrame({"sample": ["ZrO2"], "label": ["ZrO$_2$"], "zeta": [-25.0], "zeta_sd": [1.5]})
    runs = pd.DataFrame({"sample": ["ZrO2"] * 3, "zeta": [-24.0, -25.0, -26.0]})
    fig, ax = plt.subplots()
    ZP.draw_zeta_bars(ax, zs, runs, show_legend=False)
    assert len(ax.patches) == 1
    assert ax.get_xlim()[1] - ax.get_xlim()[0] > 1.0            # one column, not stretched over the full axis
    plt.close(fig)


def test_bar_chart_two_samples_with_legend():
    zs = pd.DataFrame({"sample": ["A", "B"], "label": ["A", "B"], "zeta": [-20.0, 15.0], "zeta_sd": [1.0, float("nan")]})
    runs = pd.DataFrame({"sample": ["A", "A", "B"], "zeta": [-19.0, -21.0, 15.0]})
    fig, ax = plt.subplots()
    ZP.draw_zeta_bars(ax, zs, runs, show_legend=True)
    assert len(ax.patches) == 2
    assert ax.get_legend() is not None
    plt.close(fig)
