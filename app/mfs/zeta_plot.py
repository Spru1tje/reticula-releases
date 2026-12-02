"""The zeta-potential bar chart of the Zeta / DLS page, as a plain function (no Streamlit) so it can be tested.

One bar per sample (mean over its runs, error bar = spread of the runs). The single runs are drawn as dots on the bar and the value is
written above (or below) the bar. A single sample is drawn as a narrower column with room on both sides, not as one column across the
whole axis."""
from __future__ import annotations

import numpy as np

from mfs import style as S


def _runs_on(sample, show_runs, label=None) -> bool:
    """show_runs is True/False for every sample, or a collection of names whose runs are drawn. A name matches the sample's name
    (e.g. 'ZrO2') or its chart label (e.g. 'ZrO$_2$'), because the page offers the label."""
    if isinstance(show_runs, bool):
        return show_runs
    chosen = {str(x) for x in show_runs}
    return str(sample) in chosen or (label is not None and str(label) in chosen)


def draw_zeta_bars(ax, zs, runs, show_legend: bool = False, show_runs: bool = True, show_sd_text: bool = True,
                   show_values: bool = True, show_errorbars: bool = True, width=None):
    """zs: one row per sample with columns label, sample, zeta, zeta_sd (the page's summary). runs: the runs (column sample, zeta).
    show_runs: True / False for all samples, or a collection of sample names whose runs (white dots) are drawn; the bars stay.
    show_sd_text=False writes only the mean ('19.1 mV'); the value label sits above (below) the end of the error bar, not on it."""
    labels = list(zs["label"])
    n = len(labels)
    xs = np.arange(n)
    width = width if width is not None else (0.4 if n == 1 else 0.65)     # auto width unless the user sets one
    cols = S.colours_for(zs["label"])
    zeta = np.asarray(zs["zeta"], float)
    sd = np.asarray(zs["zeta_sd"], float)
    ax.bar(xs, zeta, width, color=cols, edgecolor="k", lw=0.6, yerr=sd if show_errorbars else None, error_kw=dict(lw=0.7, capsize=2.5))
    for x_, sample, lbl, c_ in zip(xs, zs["sample"], labels, cols):
        pts = runs.loc[runs["sample"].astype(str) == str(sample), "zeta"].astype(float).to_numpy()
        pts = pts[np.isfinite(pts)]
        if _runs_on(sample, show_runs, lbl) and len(pts) > 1:  # the single runs, spread evenly over the bar width
            offs = np.linspace(-width / 3, width / 3, len(pts))
            ax.scatter(x_ + offs, pts, s=12, color="white", edgecolor="k", lw=0.5, zorder=3)
    for x_, z_, s_ in zip(xs, zeta, sd):
        if not show_values or not np.isfinite(z_):
            continue
        txt = f"{z_:.1f}" + (f" ± {s_:.1f}" if show_sd_text and np.isfinite(s_) else "") + " mV"
        above = z_ >= 0
        tip = (z_ + (s_ if show_errorbars and np.isfinite(s_) else 0.0)) if above else (z_ - (s_ if show_errorbars and np.isfinite(s_) else 0.0))
        ax.annotate(txt, (x_, tip), xytext=(0, 3 if above else -3), textcoords="offset points",
                    ha="center", va="bottom" if above else "top", fontsize=plt_small_font(ax), color="k")
    ax.axhline(0, color="k", lw=0.6)
    ax.set_xlim(-0.6, n - 0.4)
    ax.set_xticks(xs, labels, rotation=30, ha="right")
    ax.tick_params(axis="x", which="minor", bottom=False, top=False)
    ax.set_ylabel(r"$\zeta$-potential (mV)")
    if show_legend:
        from matplotlib.patches import Patch
        ax.legend([Patch(facecolor=c, edgecolor="k", lw=0.6) for c in cols], labels, loc="best")


def plt_small_font(ax) -> float:
    import matplotlib as mpl
    return float(mpl.rcParams["font.size"]) - 1.5
