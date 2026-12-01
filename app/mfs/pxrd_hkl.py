"""hkl indexing on a PXRD pattern: dotted lines at the 2θ of the reflections the user picks, with the hkl label under the axis.

Only the cell from the file is used: d = 1/|G·hkl| with G = inv(M).T (M = the Cartesian cell matrix, columns a, b, c in Å) and
2θ = 2·asin(λ/2d). No intensities, no peaks are invented. A reflection that the wavelength cannot reach (λ/2d > 1) is reported, not drawn."""
from __future__ import annotations

import math
import re

import numpy as np

from .cifpxrd import hkl_tex

CU_KA1 = 1.5406  # Å: Cu Kα1 rounded to four decimals (literature value 1.540593 Å); the same value the app uses in scherrer and simulate_pxrd


def parse_hkl(text: str):
    """'002, 110 020' or '1-10 2 0 0' -> ([(h, k, l), ...], [unreadable tokens]).
    Three-digit tokens are one reflection (002, 1-10); three single integers separated by spaces are one reflection too."""
    raw = [t for t in re.split(r"[,;\s]+", str(text).strip()) if t]
    out, bad, buf = [], [], []
    for tok in raw:
        if re.fullmatch(r"-?\d", tok):
            buf.append(int(tok))
            if len(buf) == 3:
                out.append(tuple(buf)); buf = []
            continue
        m = re.fullmatch(r"(-?\d)(-?\d)(-?\d)", tok)
        if m:
            out.append(tuple(int(x) for x in m.groups()))
        else:
            bad.append(tok)
    if buf:
        bad.extend(str(x) for x in buf)
    seen, uniq = set(), []
    for h in out:                                   # keep the order the user typed, drop repeats
        if h not in seen and h != (0, 0, 0):
            seen.add(h); uniq.append(h)
    return uniq, bad


def label(h) -> str:
    """(0, 0, 2) -> '002', (1, -1, 0) -> '1-10' (the same text as typed); used for the mathtext label."""
    return "".join(str(int(x)) for x in h)


def positions(M, hkls, wavelength: float = CU_KA1):
    """For each hkl: dict with hkl, d (Å), two_theta (°, None when unreachable at this wavelength)."""
    G = np.linalg.inv(np.asarray(M, float)).T
    rows = []
    for h in hkls:
        g = float(np.linalg.norm(G @ np.asarray(h, float)))
        if g <= 0:
            rows.append({"hkl": tuple(h), "d": None, "two_theta": None}); continue
        d = 1.0 / g
        s = wavelength / (2.0 * d)
        rows.append({"hkl": tuple(h), "d": d, "two_theta": (2.0 * math.degrees(math.asin(s))) if s <= 1.0 else None})
    return rows


def draw(ax, rows, colour: str = "#D62728"):
    """Dotted vertical line at each reachable 2θ, hkl under the x-axis. Returns (drawn, skipped) as lists of hkl tuples."""
    x0, x1 = ax.get_xlim()
    drawn, skipped = [], []
    for r in rows:
        tt = r["two_theta"]
        if tt is None or not (min(x0, x1) <= tt <= max(x0, x1)):
            skipped.append(r["hkl"]); continue
        ax.axvline(tt, color=colour, ls=(0, (1, 2)), lw=0.8, zorder=1)
        ax.annotate(hkl_tex(label(r["hkl"])), (tt, 0), xycoords=("data", "axes fraction"), xytext=(0, -3), textcoords="offset points",
                    ha="center", va="top", fontsize=6, color=colour, annotation_clip=False)
        drawn.append(r["hkl"])
    return drawn, skipped
