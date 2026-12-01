"""Publication extras for the structure figures of the CIF tab: a 10 Å scale bar, a colour key, a zone-axis label and PNG/TIFF export.

The drawing itself stays in cifplot.draw (cell box, a/b/c arrows, atoms). Coordinates are Cartesian Å (cifplot projects S.cart), so a
bar of length 10 in data units is 10 Å on the page. Nothing is added that is not in the file: the key lists the elements that occur."""
from __future__ import annotations

import io

from matplotlib.lines import Line2D

from .cif import COLOR

ELEMENT_ORDER = ["C", "H", "N", "O", "F", "S", "P", "Cl", "Br", "K", "Na", "Mg", "Ca", "Zn", "Cu", "Co", "Ni", "Fe", "Zr", "Hf", "Ti"]


def zone_label(uvw) -> str:
    """(0, 0, 1) -> '[001]', (1, -1, 0) -> '[1 -1 0]' (spaces when a minus sign is present, so the reading is unambiguous)."""
    u = [int(x) for x in uvw]
    if any(x < 0 for x in u):
        return "[" + " ".join(str(x) for x in u) + "]"
    return "[" + "".join(str(x) for x in u) + "]"


def elements_present(sites) -> list:
    """Elements that occur in the sites, in a fixed chemical order (unknown ones last, alphabetically)."""
    present = {s["el"] for s in sites}
    known = [e for e in ELEMENT_ORDER if e in present]
    return known + sorted(e for e in present if e not in ELEMENT_ORDER)


def colour_key_entries(sites, extra=None):
    """[(label, colour), ...] for the elements present; `extra` adds e.g. ('non-CD O (water/OH⁻)', '#19BCD6') from the caller."""
    out = [(e, COLOR.get(e, "#FF66CC")) for e in elements_present(sites)]
    return out + list(extra or [])


def add_scale_bar(ax, length: float = 10.0, label: str = "10 Å", fontsize: float = 7):
    """Bar of `length` Å in the bottom-right corner of the axes (data units are Å)."""
    x0, x1 = sorted(ax.get_xlim()); y0, y1 = sorted(ax.get_ylim())
    w, h = x1 - x0, y1 - y0
    xr = x1 - 0.06 * w
    xl = xr - length
    yb = y0 + 0.06 * h
    ax.plot([xl, xr], [yb, yb], color="k", lw=2.0, solid_capstyle="butt", zorder=8)
    ax.text((xl + xr) / 2, yb + 0.025 * h, label, ha="center", va="bottom", fontsize=fontsize, zorder=8)


def add_colour_key(ax, entries, fontsize: float = 6, ncol: int | None = None):
    """Legend below the figure: one marker per (label, colour)."""
    handles = [Line2D([0], [0], marker="o", ls="", markersize=5, markerfacecolor=c, markeredgecolor="k", markeredgewidth=0.4, label=l)
               for l, c in entries]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=ncol or min(len(handles), 6), frameon=False,
              fontsize=fontsize, handletextpad=0.3, columnspacing=1.0)


def figure_title(base, zone):
    """One title for the figure. base = the 'Title on figure' text (None when that box is off); zone = (u, v, w) or None.
    Both on: 'base, [001]'. Zone only: '[001]'. Base only: base. Neither: None. Nothing overwrites the other."""
    z = zone_label(zone) if zone is not None else None
    if base and z:
        return f"{base}, {z}"
    return base or z


def add_title(ax, name: str, space_group: str | None, zone, fontsize: float = 8):
    """Title in the style of the reference figure: 'name (space group), [001]'."""
    parts = [name] + ([f"({space_group})"] if space_group else []) + ([zone_label(zone)] if zone is not None else [])
    ax.set_title(" ".join(parts), fontsize=fontsize, loc="left")


def export(fig, dpi: int = 300, formats=("png", "tif")) -> dict:
    """Bytes of the figure at `dpi`: {'png': ...} and/or {'tif': ...} (LZW-compressed TIFF). Only the formats asked for are rendered."""
    out = {}
    if "png" in formats:
        buf = io.BytesIO(); fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight", facecolor="white"); out["png"] = buf.getvalue()
    if "tif" in formats:
        buf = io.BytesIO(); fig.savefig(buf, format="tiff", dpi=dpi, bbox_inches="tight", facecolor="white",
                                        pil_kwargs={"compression": "tiff_lzw"}); out["tif"] = buf.getvalue()
    return out
