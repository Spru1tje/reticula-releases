"""v2.27.x: editable assignment table – cell choices and manual corrections (synthetic data only)."""
import sys, pathlib
from types import SimpleNamespace as NS
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mfs import nmrui as UI, nmrassign as A


def _mults():
    return [NS(centre=7.26, mult="d", lo=7.2, hi=7.3, nH=2.0, note=False, J=[8.0], label=""),
            NS(centre=3.80, mult="s", lo=3.75, hi=3.85, nH=3.0, note=False, J=[], label=""),
            NS(centre=1.20, mult="t", lo=1.15, hi=1.25, nH=3.0, note=False, J=[7.0], label="")]


def _groups():
    return [{"gid": 0, "tag": "1", "shift": 7.25, "sigma": 0.2, "exch": False, "nH": 2.0, "atoms": [0], "conf": 1.0, "vicinal": 1},
            {"gid": 1, "tag": "2", "shift": 3.80, "sigma": 0.2, "exch": False, "nH": 3.0, "atoms": [1], "conf": 1.0, "vicinal": 0},
            {"gid": 2, "tag": "3", "shift": 1.22, "sigma": 0.2, "exch": False, "nH": 3.0, "atoms": [2], "conf": 1.0, "vicinal": 1}]


def test_choices_order_and_labels():
    ch = UI.multiplet_choices(_mults())
    assert ch[0] == UI.AUTO and ch[1] == UI.NOT_OBS
    assert ch[2] == "#0  7.26 ppm  d"
    assert len(ch) == 2 + 3


def test_cell_choice_auto_notobs_and_multiplet():
    m = _mults()
    assert UI.cell_choice(0, {}, m) == UI.AUTO
    assert UI.cell_choice(0, {0: None}, m) == UI.NOT_OBS
    assert UI.cell_choice(1, {"1": 2}, m) == "#2  1.20 ppm  t"  # string keys (as stored in session) also work
    assert UI.cell_choice(1, {1: 9}, m) == UI.AUTO                # out-of-range index is not shown as a choice


def test_apply_only_changed_rows_and_auto_pops():
    m = _mults()
    fixed = {1: 0}
    base = {0: UI.AUTO, 1: UI.cell_choice(1, fixed, m), 2: UI.AUTO}
    edited = dict(base)
    edited[0] = UI.NOT_OBS           # changed -> None
    edited[1] = UI.AUTO              # changed -> manual correction removed
    out = UI.apply_cell_edits(fixed, base, edited, m)
    assert out == {0: None}
    # an unchanged row is never touched, even if a stale correction exists for it
    out2 = UI.apply_cell_edits({2: 1}, {0: UI.AUTO, 2: UI.cell_choice(2, {2: 1}, m)}, {0: UI.AUTO, 2: UI.cell_choice(2, {2: 1}, m)}, m)
    assert out2 == {2: 1}


def test_apply_label_sets_index_and_unknown_is_ignored():
    m = _mults()
    base = {0: UI.AUTO, 2: UI.AUTO}
    out = UI.apply_cell_edits({}, base, {0: "#2  1.20 ppm  t", 2: "garbage"}, m)
    assert out == {0: 2}


def test_manual_correction_respected_and_others_stay_automatic():
    m, g = _mults(), _groups()
    base_auto = A.assign(g, m)
    # the user moves H1 (gid 0) to the t multiplet; the table edit goes through apply_cell_edits
    fixed = UI.apply_cell_edits({}, {0: UI.AUTO, 1: UI.AUTO, 2: UI.AUTO},
                                {0: "#2  1.20 ppm  t", 1: UI.AUTO, 2: UI.AUTO}, m)
    res = A.assign(g, m, fixed=fixed)
    assert res[0] == 2                                   # manual correction is respected
    for gid in (1, 2):                                   # rows without a correction keep the automatic result
        assert res[gid] == base_auto[gid]
