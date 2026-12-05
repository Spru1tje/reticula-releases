"""The figure panel is called 'Customise this figure' in the app; the user guide and the info documents must use the same name.

Checks: the label is in mfs/figctl_ui.py; the old name 'Figure controls' does not occur in app/README.md or mfs/helpdocs.py.
The CHANGELOG keeps the old name on purpose (history) and is not checked."""
import os

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(APP)
OLD = "Figure controls"
NEW = "Customise this figure"


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def test_panel_label_in_code_is_customise_this_figure():
    assert NEW in _read(os.path.join(APP, "mfs", "figctl_ui.py"))


def test_old_name_is_gone_from_user_guide_and_info_documents():
    assert OLD not in _read(os.path.join(ROOT, "app", "README.md")), "app/README.md still uses the old panel name"
    assert OLD not in _read(os.path.join(APP, "mfs", "helpdocs.py")), "mfs/helpdocs.py still uses the old panel name"
