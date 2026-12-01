"""Rod outlines on the page: overlay_array draws the contour of each rod (not a filled area or a circle), in the colour of
its status. Synthetic images only; no private data."""
import numpy as np

from mfs import rods as RO


def _rod_image(H=120, W=160):
    rng = np.random.default_rng(0)
    im = 200 + 2.0 * rng.standard_normal((H, W))
    im[60:64, 40:100] = 90                      # one straight dark rod: 4 px wide, 60 px long, horizontal
    return np.clip(im, 0, 255)


def test_rod_is_outlined_not_filled():
    im = _rod_image()
    lab, objs = RO.segment_rods(im, 1.0, min_area_px=12)
    pic = RO.overlay_array(im, lab, objs)
    red = (pic == [255, 0, 0]).all(-1)
    assert red.any(), "the rod must be outlined in red"
    assert red[60:64, 40:100].sum() < 0.5 * 4 * 60, "the inside of the rod must not be filled"
    assert red[58:66, 38:102].sum() >= 2 * 50, "both long edges of the rod must be drawn"
    assert not red[0:10, :].any(), "no outline far from the rod"


def test_excluded_rod_is_drawn_yellow_not_red():
    im = _rod_image()
    lab, objs = RO.segment_rods(im, 1.0, min_area_px=12)
    RO.in_circles(objs, [(70.0, 62.0, 30.0)])    # the rod's centre lies inside the circle
    pic = RO.overlay_array(im, lab, objs)
    yellow = (pic == [255, 200, 0]).all(-1)
    red = (pic == [255, 0, 0]).all(-1)
    assert yellow.any() and not red[58:66, 38:102].any()


def test_overlay_still_writes_the_same_picture(tmp_path):
    im = _rod_image()
    lab, objs = RO.segment_rods(im, 1.0, min_area_px=12)
    path = tmp_path / "rods.png"
    RO.overlay(im, lab, objs, str(path))
    from PIL import Image
    saved = np.asarray(Image.open(path).convert("RGB"))
    assert np.array_equal(saved, RO.overlay_array(im, lab, objs))
