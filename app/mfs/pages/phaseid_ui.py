"""PXRD tab: phase identification submodule (v2.26).

Three parts, all in one expander of the PXRD tab:
  1. Library: add CIF files (single or as a ZIP) to the user library; the report lists every file as added, duplicate or
     rejected with the reason. The bundled library is always used too.
  2. Identify: search-match of the peaks of the selected pattern (or of another pattern file you upload) against both libraries.
     Results are ranked with the recall, precision and cell change of every phase, and the confidence (very likely / likely / possible).
  3. Figure: the measured pattern with the stick pattern of every phase you tick. Tick a phase to show it; the option
     "only reflections that are observed" draws only the reflections that have a matching peak in the data.
The matching only proposes phases. Confirmation is yours, and the Rietveld refinement below it decides the rest."""
from __future__ import annotations

import numpy as np
import streamlit as st

WAVELENGTHS = {"Cu Kα1 (1.540593 Å)": 1.540593, "Cu Kα (1.5418 Å)": 1.5418, "Co Kα1 (1.788965 Å)": 1.788965,
               "Mo Kα1 (0.709319 Å)": 0.709319}


def _library_block(lib_dir_hint: str) -> None:
    from mfs import phaseid_lib as UL
    st.markdown("**Your CIF library**")
    st.caption(f"Stored in `{lib_dir_hint}`. Single CIF files or a ZIP of CIF files. Every file is validated; duplicates are "
               "stored once; unreadable files are listed with the reason.")
    up = st.file_uploader("CIF or ZIP of CIFs", type=["cif", "zip"], accept_multiple_files=True, key="pid_lib_upload")
    if up and st.button("Add to my library", key="pid_lib_add"):
        rep = UL.import_cifs([(f.name, f.getvalue()) for f in up])
        st.session_state["pid_lib_report"] = rep
        st.cache_data.clear()
    rep = st.session_state.get("pid_lib_report")
    if rep:
        st.write(f"Added: **{len(rep['added'])}**, duplicates: {len(rep['duplicates'])}, rejected: {len(rep['rejected'])}")
        for e in rep["added"]:
            st.write(f"✔ {e['name']} · {e['formula']} · {e['source']}")
        for name, why in rep["rejected"]:
            st.write(f"✖ {name}: {why}")
    own = UL.user_entries()
    if own:
        with st.expander(f"Your library ({len(own)} entries)", expanded=False):
            for e in own:
                c1, c2 = st.columns([5, 1])
                c1.write(f"{e['name']} · {e['formula']} · {e['source']}")
                if c2.button("remove", key="pid_rm_" + e["file"]):
                    UL.remove_entry(e["file"])
                    st.rerun()


def _identify_block(raws: dict, nm: str) -> None:
    from mfs import phaseid as PI
    st.markdown("**Identify the phases**")
    c1, c2, c3 = st.columns([3, 2, 2])
    source = c1.radio("Pattern", ["the selected pattern", "another pattern file"], horizontal=True, key="pid_src")
    wl_name = c2.selectbox("Radiation", list(WAVELENGTHS), key="pid_wl",
                           help="The wavelength of the measurement. A wrong wavelength shifts every peak and gives no match.")
    tol = c3.slider("Peak tolerance (°2θ)", 0.05, 0.30, 0.12, 0.01, key="pid_tol")
    x, y = None, None
    if source == "another pattern file":
        f = st.file_uploader("Pattern (xy, dat, txt, csv, rasx)", type=["xy", "xye", "dat", "txt", "csv", "rasx", "ras", "asc"], key="pid_other")
        if f is not None:
            from mfs import readers as RD
            df = RD.read_pxrd(f, f.name)
            x, y = df["x"].to_numpy(float), df["y"].to_numpy(float)
    else:
        if nm in raws:
            x, y = raws[nm]
            x, y = np.asarray(x, float), np.asarray(y, float)
    if x is None:
        st.info("Select a pattern (or upload one) first.")
        return
    if st.button("Identify", key="pid_run", type="primary"):
        with st.spinner("Searching the libraries …"):
            res = PI.match(x, y, wavelength=WAVELENGTHS[wl_name], tol=tol, n_phases=4)
        st.session_state["pid_res"] = res
        st.session_state["pid_xy"] = (x, y, WAVELENGTHS[wl_name], tol)
    res = st.session_state.get("pid_res")
    if res is None:
        return
    if not res:
        st.warning("No phase matches this pattern at the confidence threshold. Check the radiation and the tolerance, or add the reference CIF to your library.")
        return
    import pandas as pd
    tab = pd.DataFrame([{"use": True, "phase": r["name"], "formula": r["formula"], "confidence": r.get("confidence", ""),
                         "score": round(r["score"], 2), "recall": round(r["recall"], 2), "precision": round(r["precision"], 2),
                         "matched / expected": f"{r['n_matched']} / {r['n_expected']}", "cell change %": round(r["cell_change_pct"], 2),
                         "source": r.get("source", "")} for r in res])
    st.caption("Ranked best first. Untick a phase to remove it from the figure. The cell change shows the lattice scale that fits best; "
               "a large change suggests a different composition or a solid solution.")
    ed = st.data_editor(tab, hide_index=True, width="stretch", disabled=[c for c in tab.columns if c != "use"], key="pid_table")
    use = [r["name"] for _, r in ed.iterrows() if r["use"]]
    only_obs = st.checkbox("Show only the reflections that are observed in the pattern", value=False, key="pid_only_obs")
    _figure(res, use, only_obs)


def _figure(res: list[dict], use: list[str], only_obs: bool) -> None:
    import matplotlib.pyplot as plt
    from mfs import phaseid as PI
    x, y, wl, tol = st.session_state["pid_xy"]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    yn = np.asarray(y, float) / max(float(np.max(y)), 1e-9)
    ax.plot(x, yn, color="#0F172A", lw=0.9, label="measured")
    colours = ["#C0392B", "#2471A3", "#1E8449", "#AF601A", "#7D3C98", "#117A65"]
    pk, _, _ = PI.exp_peaks(x, y) if len(x) else (np.array([]), None, None)
    lo, hi = float(np.min(x)), float(np.max(x))
    k = 0
    for r in res:
        if r["name"] not in use:
            continue
        tt, I = PI.sticks(r["file"], wl, (max(lo - 3, 1.0), min(hi + 3, 150.0)))
        keep = (tt >= lo) & (tt <= hi) & (I > 0.02)
        tt, I = tt[keep], I[keep]
        if only_obs and len(pk):
            seen = np.array([np.min(np.abs(pk - t)) <= tol for t in tt]) if len(tt) else np.array([], bool)
            tt, I = tt[seen], I[seen]
        col = colours[k % len(colours)]
        k += 1
        ax.vlines(tt, -0.02 - 0.05 * k, -0.02 - 0.05 * k + 0.04 * I, color=col, lw=1.2, label=f"{r['name']} ({r['formula']})")
    ax.set_xlabel("2θ (°)"); ax.set_ylabel("intensity (norm.)"); ax.set_ylim(-0.05 - 0.05 * max(k, 1), 1.08)
    ax.legend(fontsize=7, frameon=False, loc="upper right")
    ax.set_title("Measured pattern and the reflections of the chosen phases", fontsize=9)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)


def render(raws: dict, nm: str, lib_dir_hint: str) -> None:
    """Entry point from the PXRD tab (inside its own expander)."""
    with st.expander("🔎 Phase identification (library: bundled + your CIFs)", expanded=False):
        _library_block(lib_dir_hint)
        st.divider()
        _identify_block(raws, nm)
