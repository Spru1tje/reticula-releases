"""The data guard flags sample_store.json and tests/data/ changes and passes ordinary code changes."""
import importlib.util
import os

_SPEC = importlib.util.spec_from_file_location("data_guard", os.path.join(os.path.dirname(__file__), "data_guard.py"))
DG = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(DG)


def test_store_and_test_data_are_protected():
    assert DG.protected("app/sample_store.json")
    assert DG.protected("app/tests/data/x.csv")
    assert DG.protected("tests/data/x.csv")


def test_ordinary_code_is_not_protected():
    assert not DG.protected("app/mfs/semcal.py")
    assert not DG.protected("app/tests/test_v2262_tem_scale_point.py")
    assert not DG.protected("app/tests/data_guard.py")


def test_windows_separators_are_handled():
    assert DG.protected(r"app\sample_store.json")
