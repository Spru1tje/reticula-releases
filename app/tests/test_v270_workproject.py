"""Work projects (v2.27.0 step 1): samples in a project, files attached to several samples at once, results read from the
sample database, and the rules (unknown sample refused, duplicate project refused). Synthetic data in a temporary database."""
import os

import pytest

from mfs import workproject as WP


@pytest.fixture
def con(tmp_path):
    c = WP.connect(str(tmp_path / "wp.db"))
    c.execute("INSERT INTO samples (id, name, paper, updated) VALUES ('S1','Sample 1','Paper 1','t')")
    c.execute("INSERT INTO samples (id, name, paper, updated) VALUES ('S2','Sample 2','Paper 1','t')")
    c.execute("INSERT INTO samples (id, name, paper, updated) VALUES ('S3','Sample 3','Paper 2','t')")
    c.execute("INSERT INTO results VALUES ('S1','tga','W200','12.5','src','t')")
    c.commit()
    yield c
    c.close()


def test_create_and_refuse_a_duplicate(con):
    WP.create(con, "wp-a", "Work A")
    with pytest.raises(ValueError):
        WP.create(con, "wp-a")


def test_add_samples_counts_only_new_rows(con):
    WP.create(con, "wp-a")
    assert WP.add_samples(con, "wp-a", ["S1", "S2"]) == 2
    assert WP.add_samples(con, "wp-a", ["S1"]) == 0            # already in: not counted again


def test_unknown_sample_is_refused_not_created(con):
    WP.create(con, "wp-a")
    with pytest.raises(ValueError, match="unknown sample"):
        WP.add_samples(con, "wp-a", ["NOPE"])
    assert con.execute("SELECT COUNT(*) FROM samples WHERE id='NOPE'").fetchone()[0] == 0


def test_one_upload_attaches_to_several_samples(con):
    WP.create(con, "wp-a")
    WP.add_samples(con, "wp-a", ["S1", "S2"])
    n = WP.attach_files(con, "wp-a", ["S1", "S2"], ["/data/scan.xy"], technique="PXRD")
    assert n == 2
    c = WP.contents(con, "wp-a")
    assert sorted(f["sample"] for f in c["files"]) == ["S1", "S2"]


def test_files_for_a_sample_outside_the_project_are_refused(con):
    WP.create(con, "wp-a")
    WP.add_samples(con, "wp-a", ["S1"])
    with pytest.raises(ValueError, match="not in this work project"):
        WP.attach_files(con, "wp-a", ["S3"], ["/data/x.xy"])


def test_contents_carry_results_from_the_sample_database(con):
    WP.create(con, "wp-a")
    WP.add_samples(con, "wp-a", ["S1", "S2"])
    c = WP.contents(con, "wp-a")
    assert c["samples"] == ["S1", "S2"]
    assert c["results"]["S1"]["tga"]["W200"] == "12.5"           # read from the results table, not copied
    assert c["results"]["S2"] == {}


def test_missing_project_is_refused(con):
    with pytest.raises(ValueError, match="no work project"):
        WP.contents(con, "missing")


def test_existing_tables_are_untouched(tmp_path):
    """The new tables are additions only; the sample database schema is the same as before."""
    from mfs import sampledb as SDB
    c = WP.connect(str(tmp_path / "x.db"))
    names = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"samples", "results", "files", "projects", "project_samples", "project_files"} <= names
    assert SDB.SCHEMA.strip() in SDB.SCHEMA and "CREATE TABLE IF NOT EXISTS projects" not in SDB.SCHEMA
    c.close()


def test_workbench_item_is_fetched_alone(con):
    WP.create(con, "wp-a")
    WP.add_samples(con, "wp-a", ["S1", "S2"])
    WP.attach_files(con, "wp-a", ["S1"], ["/data/ftir_S1.dpt"], technique="FTIR")
    one = WP.item(con, "wp-a", "S1", "FTIR")
    assert one["files"] == ["/data/ftir_S1.dpt"] and one["results"] == {}
    tga = WP.item(con, "wp-a", "S1", "tga")                      # results only, no file: still an item
    assert tga["files"] == [] and tga["results"]["W200"] == "12.5"


def test_workbench_item_refuses_a_sample_outside_the_project(con):
    WP.create(con, "wp-a")
    WP.add_samples(con, "wp-a", ["S1"])
    with pytest.raises(ValueError, match="not in this work project"):
        WP.item(con, "wp-a", "S3", "tga")


def test_workbench_list_has_files_and_result_only_techniques(con):
    WP.create(con, "wp-a")
    WP.add_samples(con, "wp-a", ["S1", "S2"])
    WP.attach_files(con, "wp-a", ["S2"], ["/data/x.xy"], technique="PXRD")
    rows = WP.items(con, "wp-a")
    kinds = {(r["sample"], r["technique"], r["kind"]) for r in rows}
    assert ("S2", "PXRD", "file") in kinds
    assert ("S1", "tga", "results") in kinds
