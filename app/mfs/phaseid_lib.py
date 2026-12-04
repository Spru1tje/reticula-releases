"""Reference library for phase identification: the user's own CIF files (single CIF or a ZIP of CIFs).

Design:
  * every CIF is validated by parsing it with pymatgen; unreadable files are reported with the reason and not stored;
  * duplicates are detected by the SHA-256 of the file content and stored once;
  * ZIP members are read in memory, names are sanitised, and any path traversal ('..', absolute paths) is refused;
  * provenance (mineral name, database code, journal, source) is read from the CIF header and kept with every entry;
  * the user library lives next to the sample store (Documents/Reticula/cif_library) and is merged with the bundled library by
    mfs.phaseid.library(), so the matching uses both without any other change.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import tempfile
import warnings
import zipfile

LIB_ENV = "MFS_CIF_LIB"
MAX_MEMBER_BYTES = 20 * 1024 * 1024
_HDR_FIELDS = {
    "name": ("_chemical_name_mineral", "_chemical_name_systematic", "_chemical_name_common"),
    "journal": ("_journal_name_full", "_journal_name_full_"),
    "compound_source": ("_chemical_compound_source",),
}


def user_lib_dir() -> str:
    """Folder of the user's own CIF library (env override for tests)."""
    env = os.environ.get(LIB_ENV)
    if env:
        return env
    return os.path.join(os.path.expanduser("~"), "Documents", "Reticula", "cif_library")


def _index_path(lib_dir: str) -> str:
    return os.path.join(lib_dir, "index.json")


def user_entries(lib_dir: str | None = None) -> list[dict]:
    """The user's library entries (with absolute paths), empty when there is none."""
    lib_dir = lib_dir or user_lib_dir()
    try:
        with open(_index_path(lib_dir), encoding="utf-8") as fh:
            idx = json.load(fh)
    except (OSError, ValueError):
        return []
    out = []
    for e in idx:
        e = dict(e)
        e["path"] = os.path.normpath(os.path.join(lib_dir, e["file"]))
        if os.path.exists(e["path"]):
            out.append(e)
    return out


def _safe_stem(name: str) -> str:
    base = os.path.basename(name.replace("\\", "/"))
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", os.path.splitext(base)[0]).strip("._") or "entry"
    return stem[:80]


def _header(text: str) -> dict:
    """Provenance fields from the CIF header (first values of the known tags)."""
    out = {}
    for key, tags in _HDR_FIELDS.items():
        for tag in tags:
            m = re.search(rf"(?m)^\s*{re.escape(tag)}\s+(?:'([^']*)'|\"([^\"]*)\"|(\S.*?))\s*$", text)
            if m:
                out[key] = next(g for g in m.groups() if g is not None).strip()
                break
    codes = []
    for tag, label in (("_database_code_amcsd", "AMCSD"), ("_cod_database_code", "COD"), ("_database_code_depnum_ccdc_archive", "CCDC")):
        m = re.search(rf"(?m)^\s*{tag}\s+(\S+)", text)
        if m:
            codes.append(f"{label} {m.group(1)}")
    m = re.search(r"(?m)^#\$URL:.*?/(\d{7})\.cif", text)
    if m and not any(c.startswith("COD") for c in codes):
        codes.append(f"COD {m.group(1)}")
    out["codes"] = codes
    return out


def _validate(content: bytes):
    """Parse the CIF; returns (structure, header dict) or raises ValueError with the reason."""
    from pymatgen.core import Structure
    warnings.filterwarnings("ignore")
    text = content.decode("utf-8", errors="replace")
    if "_atom_site" not in text or "_cell_length_a" not in text:
        raise ValueError("no cell or atom-site data")
    with tempfile.NamedTemporaryFile("wb", suffix=".cif", delete=False) as fh:
        fh.write(content)
        tmp = fh.name
    try:
        s = Structure.from_file(tmp)
    except Exception as e:  # pymatgen raises several types for broken files
        raise ValueError(f"not readable as a crystal structure ({type(e).__name__})") from e
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass
    if len(s) == 0:
        raise ValueError("no atoms")
    return s, _header(text)


def _load_index(lib_dir: str) -> list[dict]:
    try:
        with open(_index_path(lib_dir), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return []


def import_cifs(items, lib_dir: str | None = None) -> dict:
    """Import CIF files into the user library.

    items: list of (file name, bytes). A .zip is unpacked in memory (every .cif inside it); a .cif is taken as is.
    Returns {"added": [entries], "duplicates": [names], "rejected": [(name, reason)]}."""
    lib_dir = lib_dir or user_lib_dir()
    os.makedirs(lib_dir, exist_ok=True)
    existing = _load_index(lib_dir)
    known = {e.get("sha256") for e in existing}
    report = {"added": [], "duplicates": [], "rejected": []}
    candidates = []
    for name, data in items:
        low = name.lower()
        if low.endswith(".zip"):
            try:
                zf = zipfile.ZipFile(io.BytesIO(data))
            except zipfile.BadZipFile:
                report["rejected"].append((name, "not a valid ZIP file"))
                continue
            for info in zf.infolist():
                member = info.filename
                if info.is_dir() or "__MACOSX" in member or not member.lower().endswith(".cif"):
                    continue
                if member.startswith(("/", "\\")) or ".." in member.replace("\\", "/").split("/") or re.match(r"^[A-Za-z]:", member):
                    report["rejected"].append((member, "unsafe path inside the ZIP (refused)"))
                    continue
                if info.file_size > MAX_MEMBER_BYTES:
                    report["rejected"].append((member, "file too large"))
                    continue
                candidates.append((member, zf.read(info)))
        elif low.endswith(".cif"):
            candidates.append((name, data))
        else:
            report["rejected"].append((name, "not a .cif or .zip file"))
    for name, content in candidates:
        sha = hashlib.sha256(content).hexdigest()
        if sha in known:
            report["duplicates"].append(name)
            continue
        try:
            s, hdr = _validate(content)
        except ValueError as e:
            report["rejected"].append((name, str(e)))
            continue
        stem = f"{_safe_stem(name)}_{sha[:8]}"
        fname = stem + ".cif"
        with open(os.path.join(lib_dir, fname), "wb") as fh:
            fh.write(content)
        lat = s.lattice
        entry = {
            "file": fname,
            "name": hdr.get("name") or s.composition.reduced_formula,
            "kind": "user CIF (own library)",
            "source": "; ".join(filter(None, [", ".join(hdr.get("codes", [])), hdr.get("journal", ""), hdr.get("compound_source", "")])) or "CIF supplied by the user",
            "formula": s.composition.reduced_formula,
            "cell": [round(float(v), 4) for v in lat.parameters],
            "sha256": sha,
            "imported_from": os.path.basename(name),
        }
        existing.append(entry)
        known.add(sha)
        report["added"].append(entry)
    with open(_index_path(lib_dir), "w", encoding="utf-8") as fh:
        json.dump(existing, fh, ensure_ascii=False, indent=1)
    return report


def remove_entry(file: str, lib_dir: str | None = None) -> None:
    """Remove one user entry (index and file)."""
    lib_dir = lib_dir or user_lib_dir()
    idx = [e for e in _load_index(lib_dir) if e.get("file") != file]
    with open(_index_path(lib_dir), "w", encoding="utf-8") as fh:
        json.dump(idx, fh, ensure_ascii=False, indent=1)
    try:
        os.remove(os.path.join(lib_dir, os.path.basename(file)))
    except OSError:
        pass
