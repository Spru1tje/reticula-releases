"""Workbench figures and sample comparison (v2.27.3).

The raw data of a sample is kept in the workbench (table raw_data, one copy per sample and technique), so it does not depend on
the file's place on disk and any work project can use it. A figure can therefore take samples from different work projects:

  * build_figure: one figure from the raw data of one or more samples: one panel per technique, one curve per sample.
  * compare_table: the stored results of the samples side by side (one column per sample).

Only reads, except save_figure (attaches a PNG to a sample of a project, never overwrites)."""
from __future__ import annotations

import io
import os

import numpy as np
import pandas as pd

from mfs import sampledb as SDB
from mfs import workproject as WP

# axis labels for the techniques that have a conventional axis; anything else gets the generic labels
AXIS = {"PXRD": ("2θ (°)", "intensity (counts)"), "FTIR": ("wavenumber (cm⁻¹)", "intensity"),
        "Raman": ("Raman shift (cm⁻¹)", "intensity"), "TGA": ("temperature (°C)", "mass (%)"),
        "DSC": ("temperature (°C)", "heat flow"), "N2": ("relative pressure p/p₀", "uptake")}


def all_samples(con) -> list[str]:
    """Every sample of the workbench (from any work project), by ID."""
    return [r[0] for r in con.execute("SELECT id FROM samples ORDER BY id")]


def sources(con, sample_id: str) -> list[tuple[str, str, bytes]]:
    """(technique, name, content) of every raw file of a sample. Files attached before v2.27.3 (kept only as a path) are
    read from their path once, if they still exist and are not stored yet."""
    out = WP.raw_items(con, sample_id)
    names = {n for _, n, _ in out}
    for path, tech in con.execute("SELECT DISTINCT path, technique FROM project_files WHERE sample_id=?", (sample_id,)):
        name = os.path.basename(path or "")
        if not path or name in names or not os.path.exists(path):
            continue
        with open(path, "rb") as fh:
            out.append((tech or SDB.technique(path) or "other", name, fh.read()))
        names.add(name)
    return out


def techniques_of(con, samples) -> list[str]:
    """Every technique that the given samples have raw data for, alphabetical."""
    return sorted({t for s in samples for t, _, _ in sources(con, s)})


def load_curve(content: bytes, name: str, technique: str):
    """(curve, error): curve = {'x', 'y'} as float arrays, or None with the reason. Uses the module readers; a table with two
    or more numeric columns is taken as x and y (the first two)."""
    from mfs import readers as R
    buf = io.BytesIO(content)
    buf.name = name
    try:
        if technique == "PXRD":
            d = R.read_pxrd(buf, name)
        elif technique in ("FTIR", "Raman"):
            d = R.read_ftir(buf, name)
        else:
            d = R.read_generic(buf, name)
    except Exception as e:                       # a broken or unsupported file is reported, never fatal
        return None, f"{name}: {type(e).__name__}: {str(e)[:120]}"
    if hasattr(d, "x") and hasattr(d, "y"):
        x, y = np.asarray(d.x, float), np.asarray(d.y, float)
    else:
        num = d.select_dtypes("number") if isinstance(d, pd.DataFrame) else None
        if num is None or num.shape[1] < 2:
            return None, f"{name}: no two numeric columns to plot"
        x, y = num.iloc[:, 0].to_numpy(float), num.iloc[:, 1].to_numpy(float)
    ok = np.isfinite(x) & np.isfinite(y)
    if ok.sum() < 2:
        return None, f"{name}: fewer than two valid points"
    return {"x": x[ok], "y": y[ok]}, None


def collect_series(con, samples, techniques) -> tuple[list[dict], list[str]]:
    """Every curve of the chosen samples and techniques: (series, problems). One series per (sample, file)."""
    series, problems = [], []
    for s in samples:
        for tech, name, content in sources(con, s):
            if tech not in techniques:
                continue
            curve, err = load_curve(content, name, tech)
            if err:
                problems.append(f"{s}: {err}")
                continue
            xl, yl = AXIS.get(tech, ("x", "y"))
            series.append({"sample": s, "technique": tech, "name": name, "xlabel": xl, "ylabel": yl, **curve})
    return series, problems


def build_figure(series: list[dict], normalize: bool = True, title: str = ""):
    """One figure: a panel per technique (in the order of the series), one curve per sample. normalize=True scales every
    curve to its own maximum, so samples with different intensities can be compared by shape. Returns None without data."""
    import matplotlib.pyplot as plt
    techs = list(dict.fromkeys(s["technique"] for s in series))
    if not techs:
        return None
    fig, axes = plt.subplots(len(techs), 1, figsize=(8, 2.7 * len(techs)), squeeze=False)
    for ax, tech in zip(axes[:, 0], techs):
        group = [s for s in series if s["technique"] == tech]
        for s in group:
            y = s["y"] / max(float(np.max(np.abs(s["y"]))), 1e-12) if normalize else s["y"]
            ax.plot(s["x"], y, lw=0.9, label=f"{s['sample']}")
        ax.set_title(tech, fontsize=9, loc="left")
        ax.set_xlabel(group[0]["xlabel"], fontsize=8)
        ax.set_ylabel(("intensity (norm.)" if normalize else group[0]["ylabel"]), fontsize=8)
        ax.tick_params(labelsize=7)
        if len(group) > 1:
            ax.legend(fontsize=7, frameon=False, loc="best")
    if title:
        fig.suptitle(title, fontsize=10)
    fig.tight_layout()
    return fig


def figure_png(fig) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    return buf.getvalue()


def results_for(con, samples) -> dict:
    """The stored results of the samples, in the same shape as workproject.contents()['results']: {sample: {technique: {key: value}}}."""
    out = {}
    for s in samples:
        d = {}
        for sec, k, v in con.execute("SELECT section, key, value FROM results WHERE sample_id=? ORDER BY section, key", (s,)):
            d.setdefault(sec, {})[k] = v
        out[s] = d
    return {"results": out}


def compare_table(contents: dict, samples) -> pd.DataFrame:
    """Stored results of the given samples side by side: rows are (technique, result), columns are the samples.
    A sample without a result for a row shows an empty cell."""
    rows = {}
    for s in samples:
        for sec, kv in contents.get("results", {}).get(s, {}).items():
            for k, v in kv.items():
                rows.setdefault((sec, k), {})[s] = v
    if not rows:
        return pd.DataFrame(columns=["technique", "result", *samples])
    out = pd.DataFrame([{"technique": sec, "result": k, **{s: vals.get(s, "") for s in samples}} for (sec, k), vals in rows.items()])
    return out.sort_values(["technique", "result"]).reset_index(drop=True)


def save_figure(con, project_id: str, sample_id: str, fig, label: str) -> str:
    """Attaches the figure as a PNG to one sample of a project (no overwrite; see workproject.assign). Returns the path."""
    out = WP.assign(con, project_id, sample_id, "Figure", figure_png=figure_png(fig), label=label)
    return out["path"]
