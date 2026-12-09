"""Reticula page module: Workbench (v2.27.3): work projects with samples, their attached files and results, one item opened on its own,
one figure from the raw data of several samples (also from other work projects), and a side-by-side comparison of stored results.

Data: Documents/Reticula/workbench.db (mfs.workproject, mfs.wbfigure). The sample IDs are copied from the sample database
(reticula.db next to the sample store) first, because a work project only takes samples that are in its own database."""
# ruff: noqa: F821
from __future__ import annotations
import os
import sqlite3
import pandas as pd
import streamlit as st
from mfs import workproject as WP
from mfs import readers as R

INJECTED = ("STORE_PATH",)


def workbench_db_path() -> str:
    return os.path.join(os.path.expanduser("~"), "Documents", "Reticula", "workbench.db")


def sample_db_path() -> str:
    return os.environ.get("MFS_DB") or os.path.join(os.path.dirname(STORE_PATH), "reticula.db")


def copy_sample_ids(con, src: str) -> int:
    """Copies the sample IDs and names of the sample database into the workbench. Returns how many are new.
    The source is only read; a missing source copies nothing."""
    if not os.path.exists(src):
        return 0
    s = sqlite3.connect(src)
    try:
        rows = s.execute("SELECT id, name FROM samples WHERE id IS NOT NULL AND id <> ''").fetchall()
    except sqlite3.Error:
        rows = []
    finally:
        s.close()
    n = 0
    for sid, name in rows:
        cur = con.execute("INSERT OR IGNORE INTO samples (id, name) VALUES (?, ?)", (str(sid), str(name or sid)))
        n += cur.rowcount if cur.rowcount and cur.rowcount > 0 else 0
    con.commit()
    return n


def _members(con, pid):
    return [r[0] for r in con.execute("SELECT sample_id FROM project_samples WHERE project_id=? ORDER BY sample_id", (pid,))]


def _samples_block(con):
    with st.expander("1 · Samples", expanded=True):
        src = sample_db_path()
        st.caption(f"Sample IDs come from the sample database: {src}")
        if st.button("Copy the sample IDs from the sample database", key="wb_sync"):
            n = copy_sample_ids(con, src)
            st.success(f"{n} new sample(s) copied.") if n else st.info("No new samples to copy (or no sample database yet: use Sample database first).")
        total = con.execute("SELECT COUNT(*) FROM samples").fetchone()[0]
        st.caption(f"{total} sample(s) in the workbench.")


def _projects_block(con):
    with st.expander("2 · Work project", expanded=True):
        new = st.text_input("New work project (id, e.g. ZrO2-series-A)", key="wb_new_id")
        if st.button("Create work project", key="wb_create") and new.strip():
            try:
                WP.create(con, new.strip())
                st.rerun()
            except ValueError as e:
                st.error(str(e))
        projects = [r[0] for r in con.execute("SELECT id FROM projects ORDER BY id")]
        if not projects:
            st.info("No work project yet. Create one above, then add samples to it.")
            return None
        pid = st.selectbox("Work project", projects, key="wb_proj")
        return pid


def _project_block(con, pid):
    members = _members(con, pid)
    st.markdown(f"**Samples in {pid}:** " + (", ".join(members) if members else "none yet"))
    pool = [r[0] for r in con.execute(
        "SELECT id FROM samples WHERE id NOT IN (SELECT sample_id FROM project_samples WHERE project_id=?) ORDER BY id", (pid,))]
    add = st.multiselect("Add samples to this project", pool, key=f"wb_add_{pid}")
    if st.button("Add to project", key=f"wb_addgo_{pid}") and add:
        try:
            n = WP.add_samples(con, pid, add)
            st.success(f"{n} sample(s) added.")
            st.rerun()
        except ValueError as e:
            st.error(str(e))

    st.markdown("**Files and results**")
    rows = WP.items(con, pid)
    if rows:
        st.dataframe(pd.DataFrame(rows)[["sample", "technique", "kind", "path"]], hide_index=True, width="stretch")
    else:
        st.caption("Nothing attached yet. Attach a file below, or use 📌 Assign to workproject on a chart.")
    if members:
        with st.expander("Attach a file to a sample"):
            sid = st.selectbox("Sample", members, key=f"wb_att_s_{pid}")
            path = st.text_input("File path", key=f"wb_att_p_{pid}")
            tech = st.text_input("Technique (empty = from the file name)", key=f"wb_att_t_{pid}")
            if st.button("Attach file", key=f"wb_att_go_{pid}") and path.strip():
                try:
                    WP.attach_files(con, pid, [sid], [path.strip()], tech.strip())   # also keeps a copy of the raw data
                    st.rerun()
                except (ValueError, OSError) as e:
                    st.error(str(e))

    if rows:
        _open_item(con, pid, rows)


def _open_item(con, pid, rows):
    st.markdown("**Open one item**")
    labels = [f"{r['sample']} · {r['technique'] or '?'} · {os.path.basename(r['path']) if r['path'] else 'results only'}" for r in rows]
    k = st.selectbox("Item", list(range(len(rows))), format_func=lambda i: labels[i], key=f"wb_item_{pid}")
    r = rows[k]
    it = WP.item(con, pid, r["sample"], r["technique"])
    st.markdown(f"**{it['sample']} · {it['technique']}**")
    if it["results"]:
        st.dataframe(pd.DataFrame([{"key": a, "value": b} for a, b in it["results"].items()]), hide_index=True, width="stretch")
    for p in it["files"]:
        if not os.path.exists(p):
            st.warning(f"File not found: {p}")
            continue
        if it["technique"] in ("FTIR", "Raman"):
            with open(p, "rb") as fh:
                d = R.read_ftir(fh, os.path.basename(p))
            if hasattr(d, "x") and hasattr(d, "y"):
                st.line_chart(pd.DataFrame({"intensity": d.y.values}, index=d.x.values), height=300)
        else:
            st.caption(f"{p} (no preview for {it['technique']} yet)")


def _figure_block(con, pid):
    """v2.27.3: one figure from the raw data of one or more samples, from any work project: one panel per technique, one curve per sample."""
    import matplotlib.pyplot as plt
    from mfs import wbfigure as WF
    everyone = WF.all_samples(con)
    members = _members(con, pid) if pid else []
    with st.expander("3 · Figure from the raw data", expanded=False):
        if not everyone:
            st.caption("No samples in the workbench yet (section 1).")
            return
        if pid and members:
            if st.button(f"Copy the linked data files of {pid}'s samples into the workbench", key=f"wbf_imp_{pid}",
                         help="Raw data is kept per sample and technique, so it can be used from any work project."):
                n = WP.import_linked(con, members, sample_db_path())
                st.success(f"{n} data file(s) copied." if n else "Nothing new to copy.")
        default = members[:2] if members else everyone[:2]
        sel_s = st.multiselect("Samples (any work project)", everyone, default=default, key=f"wbf_s_{pid}",
                               help="Pick samples from different work projects to compare them in one figure.")
        techs = WF.techniques_of(con, sel_s) if sel_s else []
        if not techs:
            st.caption("No raw data for these samples yet. Attach a file in a work project (section 2), or copy the linked "
                       "data files above.")
            return
        c1, c2 = st.columns([2, 1])
        sel_t = c1.multiselect("Techniques (one panel each)", techs, default=techs[:1], key=f"wbf_t_{pid}")
        norm = c2.checkbox("Normalise each curve", value=True, key=f"wbf_n_{pid}",
                           help="Scales every curve to its own maximum, so samples with different intensities can be compared by shape.")
        title = st.text_input("Figure title", value=(pid or "Figure"), key=f"wbf_title_{pid}")
        if not sel_t:
            st.info("Select at least one technique.")
            return
        series, problems = WF.collect_series(con, sel_s, sel_t)
        for p in problems:
            st.warning(f"Not plotted – {p}")
        fig = WF.build_figure(series, normalize=norm, title=title) if series else None
        if fig is None:
            st.info("No readable data for this selection.")
            return
        st.pyplot(fig)
        st.download_button("Download figure (PNG)", WF.figure_png(fig), file_name="workbench_figure.png", mime="image/png",
                           key=f"wbf_dl_{pid}")
        projects = [r[0] for r in con.execute("SELECT id FROM projects ORDER BY id")]
        if projects:
            with st.expander("Save this figure to a sample"):
                save_pid = st.selectbox("Work project", projects, key=f"wbf_save_p_{pid}")
                in_proj = set(_members(con, save_pid))
                candidates = [s for s in sel_s if s in in_proj]
                if not candidates:
                    st.caption("None of the selected samples is in that work project.")
                else:
                    save_to = st.selectbox("Sample", candidates, key=f"wbf_save_s_{pid}")
                    if st.button("Save figure", key=f"wbf_save_{pid}"):
                        try:
                            from mfs import wbfigure as WF2
                            path = WF2.save_figure(con, save_pid, save_to, fig, label=title or "figure")
                            st.success(f"Saved to {path}")
                        except ValueError as e:
                            st.warning(str(e))
        plt.close(fig)


def _compare_block(con, pid):
    """v2.27.3: the stored results of two or more samples side by side (samples from any work project)."""
    from mfs import wbfigure as WF
    everyone = WF.all_samples(con)
    members = _members(con, pid) if pid else []
    with st.expander("4 · Compare samples (stored results)", expanded=False):
        if len(everyone) < 2:
            st.caption("Add at least two samples to the workbench to compare them.")
            return
        sel = st.multiselect("Samples to compare (any work project)", everyone, default=(members[:2] or everyone[:2]),
                             key=f"wbc_s_{pid}")
        if len(sel) < 2:
            st.info("Select at least two samples.")
            return
        tab = WF.compare_table(WF.results_for(con, sel), sel)
        if tab.empty:
            st.caption("No stored results for these samples yet. Results appear here once a module has stored them for the sample.")
        else:
            st.dataframe(tab, hide_index=True, width="stretch")


def page_workbench():
    st.header("🧰 Workbench")
    st.caption("How to use it: 1) copy the sample IDs, 2) create a work project and add samples, 3) attach the data of a sample "
               "(or use 📌 Assign to workproject on a chart in any module). The raw data is kept per sample and technique, so a "
               "figure (section 3) or a comparison (section 4) can take samples from different work projects. "
               "Stored in Documents/Reticula/workbench.db.")
    con = WP.connect(workbench_db_path())
    try:
        _samples_block(con)
        pid = _projects_block(con)
        if pid:
            _project_block(con, pid)
        _figure_block(con, pid)
        _compare_block(con, pid)
    finally:
        con.close()
