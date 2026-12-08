"""v2.27.x: write a simulated powder pattern (x = 2θ in °, y = intensity) as a two-column .xy text file, read back by
readers.read_pxrd / readers.read_xy.

No .xye: its esd column (sqrt of the intensity) is a Poisson estimate that only holds for measured counts, not for a simulated
pattern with an arbitrary intensity scale. The writer needs a uniform 2θ step (the simulation grid is uniform); the step and the
number of points are kept exactly. Synthetic patterns only in tests."""
from __future__ import annotations
import numpy as np


def _check(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    if x.ndim != 1 or x.shape != y.shape or x.size < 2:
        raise ValueError("x and y must be 1-D arrays of equal length (>= 2 points)")
    d = np.diff(x)
    if not np.all(d > 0):
        raise ValueError("2θ must be strictly increasing")
    if not np.allclose(d, d[0], rtol=1e-6, atol=1e-9):
        raise ValueError("the 2θ grid must be uniform (WinXPOW .xy/.xye assume a constant step)")
    return x, y


def to_xy(x, y, decimals=4):
    """Two-column text: '2theta intensity' per line, LF line endings, trailing newline."""
    x, y = _check(x, y)
    lines = [f"{a:.{decimals}f} {b:.{decimals}f}" for a, b in zip(x, y)]
    return ("\n".join(lines) + "\n").encode("ascii")
