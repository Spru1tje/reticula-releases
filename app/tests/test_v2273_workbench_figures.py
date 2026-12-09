"""v2.27.3: workbench figures and sample comparison (mfs/wbfigure.py).

  * a figure is built from the data files of two samples and two techniques: one panel per technique, one curve per sample
  * a broken file is reported, not fatal
  * the comparison table puts the stored results of samples side by side
  * the figure is saved to a sample of the project, and not overwritten"""
import os

import matplotlib

matplotlib.use("Agg")
import numpy as np  # noqa: E402
import pytest  # noqa: E402

from mfs import wbfigure as WF  # noqa: E402
from mfs import workproject as WP  # noqa: E402


def _xy(path, n=200):
    x = np.linspace(10, 60, n)
    y = 100 + 500 * np.exp(-((x - 30) / 0.4) ** 2)
    with open(path, "w", encoding="utf-8") as fh:
        for a, b in zip(x, y):
            fh.write(f"{a:.4f} {b:.3f}\n")
    return str(path)


@pytest.fixture()
def project(tmp_path, monkeypatch):
    # saved figures go to Documents/Reticula: point the home folder at the test's temp folder, never the real one
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    con = WP.connect(str(tmp_path / "wb.db"))
    for sid in ("S1", "S2"):
        con.execute("INSERT INTO samples (id, name) VALUES (?, ?)", (sid, sid))
    WP.create(con, "P1")
    WP.add_samples(con, "P1", ["S1", "S2"])
    p1 = _xy(tmp_path / "S1_PXRD.xy")
    p2 = _xy(tmp_path / "S2_PXRD.xy", n=150)
    WP.attach_files(con, "P1", ["S1"], [p1], "PXRD")
    WP.attach_files(con, "P1", ["S2"], [p2], "PXRD")
    bad = tmp_path / "S2_broken.xy"
    bad.write_text("not numbers at all", encoding="utf-8")
    WP.attach_files(con, "P1", ["S2"], [str(bad)], "PXRD")
    yield con, tmp_path
    con.close()


def test_figure_has_one_panel_per_technique_and_one_curve_per_sample(project):
    con, tmp = project
    techs = WF.techniques_of(con, ["S1", "S2"])
    assert techs == ["PXRD"]
    series, problems = WF.collect_series(con, ["S1", "S2"], techs)
    assert sorted({s["sample"] for s in series}) == ["S1", "S2"]
    assert len(series) == 2
    assert any("S2_broken" in p for p in problems)            # reported, not fatal
    fig = WF.build_figure(series, normalize=True, title="test")
    ax = fig.axes[0]
    assert len(ax.get_lines()) == 2
    assert max(float(np.max(l.get_ydata())) for l in ax.get_lines()) == pytest.approx(1.0)
    png = WF.figure_png(fig)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"


def test_two_techniques_give_two_panels(project):
    con, tmp = project
    series, _ = WF.collect_series(con, ["S1"], ["PXRD"])
    extra = dict(series[0], technique="FTIR")                  # the same data, a second technique panel
    fig = WF.build_figure(series + [extra], normalize=False)
    assert len(fig.axes) == 2
    assert [a.get_title(loc="left") for a in fig.axes] == ["PXRD", "FTIR"]


def test_no_series_gives_no_figure():
    assert WF.build_figure([]) is None


def test_compare_table_puts_samples_side_by_side():
    contents = {"results": {"S1": {"BET": {"surface_area": "520"}}, "S2": {"BET": {"surface_area": "410"},
                                                                          "PXRD": {"phase": "MOF-801"}}}}
    tab = WF.compare_table(contents, ["S1", "S2"])
    assert list(tab.columns) == ["technique", "result", "S1", "S2"]
    row = tab[(tab["technique"] == "BET") & (tab["result"] == "surface_area")].iloc[0]
    assert (row["S1"], row["S2"]) == ("520", "410")
    phase = tab[tab["technique"] == "PXRD"].iloc[0]
    assert phase["S1"] == "" and phase["S2"] == "MOF-801"       # a missing result is an empty cell


def test_raw_data_survives_deleting_the_source_file(project):
    con, tmp = project
    src = tmp / "S1_PXRD.xy"
    os.remove(src)                                                # the file is gone from disk ...
    series, problems = WF.collect_series(con, ["S1"], ["PXRD"])
    assert len(series) == 1 and not problems                      # ... but its raw copy is in the workbench


def test_samples_from_two_work_projects_share_one_figure(project):
    con, tmp = project
    con.execute("INSERT INTO samples (id, name) VALUES ('S3', 'S3')")
    WP.create(con, "P2")
    WP.add_samples(con, "P2", ["S3"])
    WP.attach_files(con, "P2", ["S3"], [_xy(tmp / "S3_PXRD.xy", n=120)], "PXRD")
    series, _ = WF.collect_series(con, ["S1", "S3"], ["PXRD"])    # S1 is in P1, S3 only in P2
    assert sorted({s["sample"] for s in series}) == ["S1", "S3"]
    assert WF.build_figure(series) is not None


def test_a_different_file_under_the_same_name_is_refused(project):
    con, tmp = project
    other = tmp / "other" / "S1_PXRD.xy"
    other.parent.mkdir()
    _xy(other, n=50)                                              # same name, different content
    with pytest.raises(ValueError, match="already has a different file"):
        WP.attach_files(con, "P1", ["S1"], [str(other)], "PXRD")


def test_figure_is_saved_to_one_sample_and_never_overwritten(project):
    con, tmp = project
    series, _ = WF.collect_series(con, ["S1", "S2"], ["PXRD"])
    fig = WF.build_figure(series)
    path = WF.save_figure(con, "P1", "S1", fig, label="compare")
    assert path.endswith(".png")
    path2 = WF.save_figure(con, "P1", "S1", fig, label="compare")
    assert path2 != path                                         # a new name, the first chart is kept
