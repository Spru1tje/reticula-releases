"""Pore volume from a pore-size distribution (N2 page): the total, micro- and mesopore volume as numbers, and the PSD with its
cumulative pore volume side by side.

Built only from the arrays the page already computes (w in nm, dV/dw in cm³ g⁻¹ nm⁻¹, V_cum in cm³ g⁻¹). Nothing is extrapolated: the
volumes are the cumulative sums over the PSD grid, so the total is the volume up to the largest width of that grid (reported as
w_max). IUPAC limits: micropores < 2 nm, mesopores 2–50 nm."""
from __future__ import annotations

import numpy as np

MICRO_MAX_NM = 2.0
MESO_MAX_NM = 50.0


def volumes(r, micro_max: float = MICRO_MAX_NM, meso_max: float = MESO_MAX_NM):
    """{'V_total', 'V_micro', 'V_meso', 'w_max'} from one PSD result (dict with 'w' and 'V_cum'); None when there is no data."""
    w = np.asarray(r.get("w"), float)
    v = np.asarray(r.get("V_cum"), float)
    ok = np.isfinite(w) & np.isfinite(v)
    w, v = w[ok], v[ok]
    if w.size == 0:
        return None
    order = np.argsort(w)
    w, v = w[order], v[order]
    total = float(v[-1])
    micro = float(np.interp(micro_max, w, v, left=0.0, right=total))
    upto_meso = float(np.interp(meso_max, w, v, left=0.0, right=total))
    return {"V_total": total, "V_micro": micro, "V_meso": max(upto_meso - micro, 0.0), "w_max": float(w[-1])}


def table(comp, max_width=None):
    """Rows for the page table: one per (sample, method) in `comp` = [(name, psd result), ...].
    max_width: the maximum PSD width the user set on the page (nm); shown so the chosen range is visible next to the volumes."""
    rows = []
    for name, r in comp:
        v = volumes(r)
        if v is None:
            continue
        rows.append({"sample": name, "method": r.get("method", ""), "V_total (cm³ g⁻¹)": round(v["V_total"], 3),
                     "V_micro < 2 nm (cm³ g⁻¹)": round(v["V_micro"], 3), "V_meso 2–50 nm (cm³ g⁻¹)": round(v["V_meso"], 3),
                     "PSD up to (nm)": round(v["w_max"], 2),
                     "PSD max width set (nm)": None if max_width is None else round(float(max_width), 2)})
    return rows


def draw_panels(ax_psd, ax_cum, comp, wmax: float, colours=None, pkind_label=None):
    """Left: dV/dw per sample. Right: cumulative pore volume per sample, with the total and the micropore volume marked."""
    colours = colours or [None] * len(comp)
    for i, ((name, r), col) in enumerate(zip(comp, colours)):
        w = np.asarray(r["w"], float)
        ax_psd.plot(w, r["dVdw"], "-", color=col, lw=1.0, label=name)
        ax_cum.plot(w, r["V_cum"], "-", color=col, lw=1.0, label=name)
        v = volumes(r)
        if v is not None:
            ax_cum.axhline(v["V_total"], color=col, lw=0.6, ls=":")
            ax_cum.annotate(f"V$_{{total}}$ = {v['V_total']:.3f}", (w[-1], v["V_total"]), xytext=(-4, 4 + 9 * i),
                            textcoords="offset points", ha="right", va="bottom", fontsize=6, color=col or "k")
    ax_cum.axvline(MICRO_MAX_NM, color="0.5", lw=0.6, ls="--")
    ax_psd.set_xlim(0, wmax); ax_cum.set_xlim(0, wmax)
    ax_psd.set_ylim(0, None); ax_cum.set_ylim(0, None)
    ax_psd.set_xlabel("Pore width (nm)"); ax_cum.set_xlabel("Pore width (nm)")
    ax_psd.set_ylabel("d$V$/d$w$ (cm$^3$ g$^{-1}$ nm$^{-1}$)")
    ax_cum.set_ylabel("Cumulative pore volume (cm$^3$ g$^{-1}$)")
    ax_cum.set_title("cumulative: dashed line = 2 nm (micro / meso)", fontsize=7)
    if len(comp) > 1:
        ax_cum.legend(frameon=False, fontsize=6)
    if pkind_label:
        ax_psd.set_title(pkind_label, fontsize=7)
