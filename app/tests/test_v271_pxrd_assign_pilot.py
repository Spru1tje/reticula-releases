"""v2.27 pilot: the 'Assign to workproject' button on the PXRD page. The page must run without an exception, and the helper
must write nothing unless the button is pressed. Real app, bundled synthetic example data, AppTest."""
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_pxrd_page_runs_with_the_assign_block(tmp_path, monkeypatch):
    monkeypatch.setenv("MFS_STORE", str(tmp_path / "store.json"))
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    from streamlit.testing.v1 import AppTest
    a = AppTest.from_file(os.path.join(HERE, "app.py"), default_timeout=600)
    a.run()
    a.button(key="nv_PXRD").click().run()
    assert not a.exception, [str(e.value)[:200] for e in a.exception][:2]


def test_no_workbench_file_means_nothing_is_written(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import streamlit as st
    from mfs.pages import spectra as SP
    fig, ax = plt.subplots(); ax.plot([1, 2], [3, 4])
    SP._assign_to_workproject_button(fig, "pxrd", "PXRD", ["S1"])      # no workbench.db: returns early, writes nothing
    assert not os.path.exists(os.path.join(str(tmp_path), "Documents", "Reticula", "workbench.db"))
    plt.close(fig)


def _db_with_sample(tmp_path):
    from mfs import workproject as WP
    con = WP.connect(os.path.join(str(tmp_path), "wb.db"))
    con.execute("INSERT INTO samples (id, name) VALUES ('Z801-F25', 'Z801 F25')")
    con.commit()
    WP.create(con, "P1")
    WP.add_samples(con, "P1", ["Z801-F25"])
    return con


def test_link_is_by_sample_id_not_by_display_name(tmp_path):
    from mfs.pages import spectra as SP
    con = _db_with_sample(tmp_path)
    assert SP.linked_sample_ids(con, ["Z801-F25-B1_PXRD.xy"]) == ["Z801-F25"]   # the ID in the file name links
    assert SP.linked_sample_ids(con, ["Z801 F25 PXRD.xy"]) == []                # the same name, not the ID: links nothing
    assert SP.linked_sample_ids(con, ["Other_PXRD.xy"]) == []                   # a name without an ID links nothing
    con.close()


def test_name_that_is_not_the_id_writes_nothing(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mfs.pages import spectra as SP
    con = _db_with_sample(tmp_path)
    con.close()
    os.makedirs(os.path.join(str(tmp_path), "Documents", "Reticula"), exist_ok=True)
    os.replace(os.path.join(str(tmp_path), "wb.db"), os.path.join(str(tmp_path), "Documents", "Reticula", "workbench.db"))
    fig, ax = plt.subplots(); ax.plot([1, 2], [3, 4])
    SP._assign_to_workproject_button(fig, "pxrd", "PXRD", ["Other_PXRD.xy"])   # no ID in the file name: no sample to offer
    plt.close(fig)
    assert not os.path.exists(os.path.join(str(tmp_path), "Documents", "Reticula", "workbench")), "nothing may be written"


def test_id_must_match_as_a_whole_token(tmp_path):
    from mfs import workproject as WP
    from mfs.pages import spectra as SP
    con = WP.connect(os.path.join(str(tmp_path), "tok.db"))
    con.execute("INSERT INTO samples (id, name) VALUES ('abc', 'abc')")
    con.commit()
    assert SP.linked_sample_ids(con, ["xabcy.xy"]) == []            # inside another token: no link
    assert SP.linked_sample_ids(con, ["abc.xy"]) == ["abc"]          # whole token at the start, end of name before the dot
    assert SP.linked_sample_ids(con, ["run_abc_PXRD.xy"]) == ["abc"]  # separated by underscores
    con.close()


def test_two_ids_in_one_file_are_reported_not_dropped(tmp_path):
    from mfs import workproject as WP
    from mfs.pages import spectra as SP
    con = WP.connect(os.path.join(str(tmp_path), "two.db"))
    con.execute("INSERT INTO samples (id, name) VALUES ('Z801-F25', 'a')")
    con.execute("INSERT INTO samples (id, name) VALUES ('Z801-F26', 'b')")
    con.commit()
    both = SP.sample_matches(con, ["Z801-F25_Z801-F26_PXRD.xy"])
    assert both == [("Z801-F25_Z801-F26_PXRD.xy", ["Z801-F25", "Z801-F26"])]   # both candidates are reported
    assert SP.linked_sample_ids(con, ["Z801-F25_Z801-F26_PXRD.xy"]) == []      # and neither is attached silently
    con.close()


def test_longer_id_wins_over_its_prefix_id(tmp_path):
    from mfs import workproject as WP
    from mfs.pages import spectra as SP
    con = WP.connect(os.path.join(str(tmp_path), "pref.db"))
    con.execute("INSERT INTO samples (id, name) VALUES ('ZrO2', 'a')")
    con.execute("INSERT INTO samples (id, name) VALUES ('ZrO2-2', 'b')")
    con.commit()
    assert SP.linked_sample_ids(con, ["ZrO2-2-Aliquot1.dts"]) == ["ZrO2-2"]     # ZrO2 is inside ZrO2-2: the longer id links
    assert SP.sample_matches(con, ["ZrO2-2-Aliquot1.dts"]) == [("ZrO2-2-Aliquot1.dts", ["ZrO2-2"])]
    assert SP.linked_sample_ids(con, ["ZrO2-Aliquot1.dts"]) == ["ZrO2"]        # no longer id there: ZrO2 alone
    con.close()


def test_two_real_samples_in_one_name_are_ambiguous(tmp_path):
    from mfs import workproject as WP
    from mfs.pages import spectra as SP
    con = WP.connect(os.path.join(str(tmp_path), "pair.db"))
    con.execute("INSERT INTO samples (id, name) VALUES ('ZrO2', 'a')")
    con.execute("INSERT INTO samples (id, name) VALUES ('ZrO2-2', 'b')")
    con.commit()
    assert SP.sample_matches(con, ["ZrO2_and_ZrO2-2_compare.xy"]) == [("ZrO2_and_ZrO2-2_compare.xy", ["ZrO2", "ZrO2-2"])]
    assert SP.linked_sample_ids(con, ["ZrO2_and_ZrO2-2_compare.xy"]) == []      # no silent link: the helper warns
    assert SP.sample_matches(con, ["ZrO2-2_vs_ZrO2.xy"]) == [("ZrO2-2_vs_ZrO2.xy", ["ZrO2-2", "ZrO2"])]
    assert SP.linked_sample_ids(con, ["ZrO2-2_vs_ZrO2.xy"]) == []
    con.close()


def test_token_that_starts_with_an_id_but_is_not_one_is_unknown(tmp_path):
    from mfs import workproject as WP
    from mfs.pages import spectra as SP
    con = WP.connect(os.path.join(str(tmp_path), "unk.db"))
    con.execute("INSERT INTO samples (id, name) VALUES ('ZrO2', 'a')")
    con.execute("INSERT INTO samples (id, name) VALUES ('ZrO2-2', 'b')")
    con.commit()
    assert SP.partial_ids(con, ["ZrO2-2x.xy"]) == [("ZrO2-2x.xy", ["ZrO2-2x"])]     # warned: not a known sample
    assert SP.linked_sample_ids(con, ["ZrO2-2x.xy"]) == []                         # and nothing is linked, not even ZrO2
    assert SP.partial_ids(con, ["ZrO2-2-Aliquot1.dts"]) == []                      # a separator after the ID is fine
    con.close()


def test_exact_longer_id_wins_over_a_shorter_id_it_extends(tmp_path):
    from mfs import workproject as WP
    from mfs.pages import spectra as SP
    con = WP.connect(os.path.join(str(tmp_path), "ext.db"))
    con.execute("INSERT INTO samples (id, name) VALUES ('ZrO2-2', 'a')")
    con.execute("INSERT INTO samples (id, name) VALUES ('ZrO2-20', 'b')")
    con.commit()
    assert SP.linked_sample_ids(con, ["ZrO2-20.xy"]) == ["ZrO2-20"]     # exact token wins; ZrO2-2 is not unknown here
    assert SP.partial_ids(con, ["ZrO2-20.xy"]) == []
    assert SP.linked_sample_ids(con, ["ZrO2-2.xy"]) == ["ZrO2-2"]
    assert SP.partial_ids(con, ["ZrO2-20x.xy"]) == [("ZrO2-20x.xy", ["ZrO2-20x"])]   # still unknown when not exact
    con.close()


def test_longer_id_followed_by_separator_is_known_and_no_suffix_is_unknown(tmp_path):
    from mfs import workproject as WP
    from mfs.pages import spectra as SP
    con = WP.connect(os.path.join(str(tmp_path), "sep.db"))
    con.execute("INSERT INTO samples (id, name) VALUES ('ZrO2-2', 'a')")
    con.execute("INSERT INTO samples (id, name) VALUES ('ZrO2-20', 'b')")
    con.commit()
    assert SP.linked_sample_ids(con, ["ZrO2-20-run2.xy"]) == ["ZrO2-20"]   # exact ID followed by a separator: known
    assert SP.partial_ids(con, ["ZrO2-20-run2.xy"]) == []
    assert SP.linked_sample_ids(con, ["ZrO2-20x.xy"]) == []                # no separator after ZrO2-20: unknown token
    assert SP.partial_ids(con, ["ZrO2-20x.xy"]) == [("ZrO2-20x.xy", ["ZrO2-20x"])]
    con.close()


def test_suffix_that_looks_like_a_number_makes_the_name_unknown(tmp_path):
    from mfs import workproject as WP
    from mfs.pages import spectra as SP
    con = WP.connect(os.path.join(str(tmp_path), "num.db"))
    con.execute("INSERT INTO samples (id, name) VALUES ('ZrO2-2', 'a')")
    con.execute("INSERT INTO samples (id, name) VALUES ('ZrO2-20', 'b')")
    con.commit()
    assert SP.linked_sample_ids(con, ["ZrO2-2-20.xy"]) == []                       # a number after the ID: unknown, nothing linked
    assert SP.partial_ids(con, ["ZrO2-2-20.xy"]) == [("ZrO2-2-20.xy", ["ZrO2-2-20"])]
    assert SP.linked_sample_ids(con, ["ZrO2-20-run2.xy"]) == ["ZrO2-20"]           # a word after the ID: still known
    assert SP.partial_ids(con, ["ZrO2-20-run2.xy"]) == []
    con.close()


def test_real_lab_file_names(tmp_path):
    """Real lab file names (ZrO2 series): each name gives the link or the warning that the rules say it must."""
    from mfs import workproject as WP
    from mfs.pages import spectra as SP
    con = WP.connect(os.path.join(str(tmp_path), "lab.db"))
    for sid in ("ZrO2", "ZrO2-2", "ZrO2-20"):
        con.execute("INSERT INTO samples (id, name) VALUES (?, ?)", (sid, sid))
    con.commit()
    cases = {
        "ZrO2-2-Aliquot1.dts": ["ZrO2-2"],      # the suffix is a word, not a number: ZrO2-2
        "ZrO2-20.xy": ["ZrO2-20"],              # exact longer ID
        "ZrO2-20-run2.xy": ["ZrO2-20"],         # exact ID, separator, word
        "ZrO2-2-20.xy": [],                     # separator and number after an ID: unknown
        "ZrO2-20x.xy": [],                      # ID directly followed by a letter: unknown
        "ZrO2_and_ZrO2-2_compare.xy": [],       # two real samples in one name: ambiguous
        "ZrO2-2_vs_ZrO2.xy": [],                # two real samples in one name: ambiguous
    }
    for name, expected in cases.items():
        assert SP.linked_sample_ids(con, [name]) == expected, name
    assert SP.partial_ids(con, ["ZrO2-2-20.xy"]) == [("ZrO2-2-20.xy", ["ZrO2-2-20"])]
    assert SP.partial_ids(con, ["ZrO2-20-run2.xy"]) == []
    con.close()
