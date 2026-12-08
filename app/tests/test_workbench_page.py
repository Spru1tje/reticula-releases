"""v2.28: the Workbench page: create a work project, copy samples from the sample database, add samples, attach a file, open one
item. Real workproject module, temporary HOME (no user data), AppTest for the page itself."""
import os
import sqlite3
import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    return tmp_path


def _sample_db(path):
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE IF NOT EXISTS samples (id TEXT PRIMARY KEY, name TEXT)")
    con.execute("INSERT INTO samples VALUES ('ZrO2-2', 'ZrO2 batch 2')")
    con.execute("INSERT INTO samples VALUES ('ZrO2-20', 'ZrO2 batch 20')")
    con.commit()
    con.close()


def test_copy_sample_ids_and_create_project_and_add_samples(home, tmp_path):
    from mfs import workproject as WP
    from mfs.pages import workbench as WB
    src = str(tmp_path / "reticula.db")
    _sample_db(src)
    con = WP.connect(WB.workbench_db_path())
    assert WB.copy_sample_ids(con, src) == 2
    assert WB.copy_sample_ids(con, src) == 0                      # idempotent: nothing new the second time
    WP.create(con, "P1")
    assert WP.add_samples(con, "P1", ["ZrO2-2", "ZrO2-20"]) == 2
    with pytest.raises(ValueError):                              # unknown sample: refused, nothing written
        WP.add_samples(con, "P1", ["NOPE"])
    assert WB._members(con, "P1") == ["ZrO2-2", "ZrO2-20"]
    con.close()


def test_missing_sample_database_copies_nothing(home, tmp_path):
    from mfs import workproject as WP
    from mfs.pages import workbench as WB
    con = WP.connect(WB.workbench_db_path())
    assert WB.copy_sample_ids(con, str(tmp_path / "absent.db")) == 0
    con.close()


def test_attach_file_and_item_is_listed_with_its_sample(home, tmp_path):
    from mfs import workproject as WP
    from mfs.pages import workbench as WB
    src = str(tmp_path / "reticula.db")
    _sample_db(src)
    con = WP.connect(WB.workbench_db_path())
    WB.copy_sample_ids(con, src)
    WP.create(con, "P1")
    WP.add_samples(con, "P1", ["ZrO2-2"])
    f = tmp_path / "ZrO2-2_FTIR.dpt"
    f.write_text("1000 0.5\n1100 0.6\n")
    WP.attach_files(con, "P1", ["ZrO2-2"], [str(f)], "FTIR")
    rows = WP.items(con, "P1")
    assert rows and rows[0]["sample"] == "ZrO2-2" and rows[0]["technique"] == "FTIR"
    it = WP.item(con, "P1", "ZrO2-2", "FTIR")
    assert it["files"] == [str(f)]
    con.close()


def test_attach_to_a_sample_outside_the_project_is_refused(home, tmp_path):
    from mfs import workproject as WP
    from mfs.pages import workbench as WB
    con = WP.connect(WB.workbench_db_path())
    WP.create(con, "P1")
    with pytest.raises(ValueError):
        WP.attach_files(con, "P1", ["ZrO2-2"], ["x.dpt"], "FTIR")
    con.close()


def test_workbench_page_runs_with_empty_database(home):
    from streamlit.testing.v1 import AppTest
    a = AppTest.from_file(os.path.join(HERE, "app.py"), default_timeout=300)
    a.run()
    a.button(key="nv_Workbench").click().run()
    assert not a.exception, [str(e.value)[:200] for e in a.exception][:2]
    assert any("Workbench" in h.value for h in a.header)
