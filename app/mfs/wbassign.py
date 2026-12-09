"""Workbench link for every module (v2.27.3): the 'Assign to workproject' button under each chart.

    sample_matches / partial_ids / linked_sample_ids decide which sample a file belongs to, from the sample ID in its file name.
    assign_button draws the button. app.py calls it from show(), so every figure of every module gets it; a page only has to
    pass its figure through show() and its files through SOURCES.

The button stays silent when there is no workbench database or no work project yet (see the Workbench page), so pages without
a workbench show nothing new. Nothing is written without a click."""
from __future__ import annotations

import io
import os
import re

import streamlit as st

# pages whose figures are not sample data: no button
NO_TECHNIQUE = {"Home", "Figure composer", "Workbench", "Help and info", "Export guide", "Sample database", "Reticon",
                "SI export bundle", "Batch processing"}


def workbench_db_path() -> str:
    return os.path.join(os.path.expanduser("~"), "Documents", "Reticula", "workbench.db")


def sample_matches(con, file_names):
    """[(file name, [sample IDs])]: an ID matches only as a whole token of the file name (its ends or a non-alphanumeric
    character next to it, so 'abc' does not match 'xabcy.xy'), case-insensitive.
    An occurrence that lies inside a longer ID's own occurrence is absorbed by it ('ZrO2' inside 'ZrO2-2-Aliquot1.dts' → ZrO2-2).
    Any other ID elsewhere in the name is a separate sample: 'ZrO2_and_ZrO2-2_compare.xy' returns both IDs, which is ambiguous."""
    ids = [str(r[0]) for r in con.execute("SELECT id FROM samples") if r[0]]
    out = []
    for fn in file_names:
        fn = str(fn)
        occ = []                                   # (start, end, id) of every whole-token occurrence
        for sid in ids:
            for m in re.finditer(r"(?<![A-Za-z0-9])" + re.escape(sid) + r"(?![A-Za-z0-9])", fn, re.IGNORECASE):
                occ.append((m.start(), m.end(), sid))
        def absorbed(o):
            return any(p[0] <= o[0] and o[1] <= p[1] and len(p[2]) > len(o[2]) for p in occ if p is not o)
        hits = []
        for o in sorted(occ):
            if not absorbed(o) and o[2] not in hits:
                hits.append(o[2])
        out.append((fn, hits))
    return out


def partial_ids(con, file_names):
    """[(file name, [token])]: a known ID that sits at the start of a token but is directly followed by a letter or digit
    (e.g. 'ZrO2-2x' starts with 'ZrO2-2'). That token is not a known sample, so the file must not be linked silently."""
    ids = [str(r[0]) for r in con.execute("SELECT id FROM samples") if r[0]]
    known = {sid.lower() for sid in ids}
    out = []
    for fn in file_names:
        fn = str(fn); bad = []
        for sid in ids:
            for m in re.finditer(r"(?<![A-Za-z0-9])" + re.escape(sid) + r"(?=[A-Za-z0-9])", fn, re.IGNORECASE):
                tok = re.match(r"[A-Za-z0-9\-]+", fn[m.start():]).group(0)   # the whole token, for the warning
                if tok.lower() in known:                 # the token is itself a known ID ('ZrO2-20' next to 'ZrO2-2'): not unknown
                    continue
                # a longer known ID that starts here and is followed by a separator ('ZrO2-20-run2' → ZrO2-20) is the real sample:
                # the shorter prefix is not unknown. 'ZrO2-20x' has no such separator, so it stays unknown.
                if any(len(k) > len(sid) and k.lower() == fn[m.start():m.start() + len(k)].lower()
                       and re.match(r"(?![A-Za-z0-9])", fn[m.start() + len(k):]) for k in ids):
                    continue
                if tok not in bad:
                    bad.append(tok)
        # an exact ID followed by a separator and a number ('ZrO2-2-20', 'ZrO2-2_2') could be an ID of its own: unknown, not linked
        for sid in ids:
            for m in re.finditer(r"(?<![A-Za-z0-9])" + re.escape(sid) + r"(?![A-Za-z0-9])", fn, re.IGNORECASE):
                longer = any(len(k) > len(sid) and fn[m.start():m.start() + len(k)].lower() == k.lower()
                             and re.match(r"(?![A-Za-z0-9])", fn[m.start() + len(k):]) for k in ids)
                if re.match(r"[-_ ]\d", fn[m.end():]) and not longer:   # 'ZrO2' inside 'ZrO2-2-Aliquot1' is absorbed by ZrO2-2
                    tok = re.match(r"[A-Za-z0-9\-_]+", fn[m.start():]).group(0)
                    if tok not in bad:
                        bad.append(tok)
        out.append((fn, bad))
    return [(fn, bad) for fn, bad in out if bad]


def linked_sample_ids(con, file_names):
    """Sample IDs that exactly one file name carries. A file with two or more IDs links nothing (see sample_matches)."""
    unknown = {fn for fn, _ in partial_ids(con, file_names)}
    out = []
    for fn, hits in sample_matches(con, file_names):
        if fn in unknown:                              # an unknown token in the name: nothing is linked (the helper warns)
            continue
        if len(hits) == 1 and hits[0] not in out:
            out.append(hits[0])
    return out


def assign_button(fig, technique, label, file_names, key=None):
    """'Assign to workproject' expander for one figure. Only on a click: pick a work project and a sample of it, then the chart
    is saved as a PNG and attached to that sample through workproject.assign (no overwrite, see that function).
    technique: the page name (stored with the chart); label: the figure name; file_names: the data files of the run."""
    if not file_names or fig is None:
        return
    from mfs import workproject as WP
    proj_path = workbench_db_path()
    if not os.path.exists(proj_path):
        return                                         # no workbench yet: nothing to offer, nothing shown
    con = WP.connect(proj_path)
    try:
        projects = [r[0] for r in con.execute("SELECT id FROM projects ORDER BY id")]
        if not projects:
            return
        kb = re.sub(r"[^A-Za-z0-9_]+", "_", f"{key or ''}{technique}_{label}")[:120]
        with st.expander("📌 Assign to workproject", expanded=False):
            pid = st.selectbox("Work project", projects, key=f"wbp_proj_{kb}")
            members = [r[0] for r in con.execute("SELECT sample_id FROM project_samples WHERE project_id=? ORDER BY sample_id", (pid,))]
            matches = sample_matches(con, file_names)
            for fn, hits in matches:                  # nothing is dropped silently: say what was not attached and why
                if len(hits) > 1:
                    st.warning(f"{fn}: contains more than one sample ID ({', '.join(hits)}). Nothing attached; rename the file to one ID.")
            for fn, bad in partial_ids(con, file_names):
                st.warning(f"{fn}: token(s) {', '.join(bad)} start with a known sample ID but are not one. Nothing attached; check the name.")
            unmatched = [fn for fn, hits in matches if not hits]
            if unmatched:
                st.caption("No sample ID in file name, not offered: " + ", ".join(unmatched))
            choices = [s for s in linked_sample_ids(con, file_names) if s in members]
            if not choices:
                st.caption("None of the samples of this figure is in that work project.")
                return
            sid = st.selectbox("Sample", choices, key=f"wbp_sample_{kb}")
            if st.button("Assign chart to this sample", key=f"wbp_go_{kb}"):
                buf = io.BytesIO(); fig.savefig(buf, format="png", dpi=150, bbox_inches="tight"); png = buf.getvalue()
                try:
                    out = WP.assign(con, pid, sid, technique, figure_png=png, label=label)
                    st.success(f"Saved to {out['path']}")
                except ValueError as e:
                    st.warning(str(e))
    finally:
        con.close()
