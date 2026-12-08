"""v2.26.4: PXRD with Normalisation = none draws the counts as measured (no per-trace min-max scaling)."""
import sys, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mfs import plots as P


def _plotted(scale=None):
    x = np.linspace(5, 50, 500)
    y = 1000 + 5000 * np.exp(-0.5 * ((x - 20) / 0.3) ** 2)
    fig, ax = plt.subplots()
    kw = {} if scale is None else {"scale": scale}
    P.draw_stacked(ax, [("A", x, y)], "pxrd", offset=1.05, **kw)
    plt.close(fig)
    ln = [l for l in ax.lines if len(l.get_ydata()) > 100][0]
    return np.asarray(ln.get_ydata(), float)


def test_none_keeps_counts():
    yd = _plotted("none")
    assert np.nanmax(yd) > 5000 and np.nanmin(yd) > 500


def test_default_still_scales_each_trace_to_one():
    yd = _plotted()
    assert abs(np.nanmax(yd) - 1.0) < 1e-6 and abs(np.nanmin(yd)) < 1e-6
