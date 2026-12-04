"""v2.22.2 fix: with no background removal, a window whose straight-line baseline makes a band area non-positive must still give a
positive ratio (raw counts above zero), so the thermometry tab does not stop."""
import numpy as np
from mfs import plqa as QA


def _spec():
    x = np.arange(480.0, 640.0, 1.0)
    y = 300 + 0.5 * (x - 520) ** 2 + 2000 * np.exp(-0.5 * ((x - 600) / 6) ** 2)
    return [{"T": 300.0, "x": x, "y": y}]


def test_linear_window_baseline_can_give_negative_area():
    I1, I2, D, _ = QA.window_ratio(_spec(), (505, 535), (590, 610), "linear")
    assert np.any(I1 <= 0)            # the case that used to stop the thermometry tab


def test_none_baseline_gives_positive_areas_and_ratio():
    I1, I2, D, _ = QA.window_ratio(_spec(), (505, 535), (590, 610), "none")
    assert np.all(I1 > 0) and np.all(I2 > 0) and np.all(D > 0)
