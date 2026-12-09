"""Work projects (v2.27.0, step 1): one work project holds one or more samples, and files and results from any module can be
attached to it. Built on the sample database (sampledb.py); it adds tables and never changes the existing ones, so a database
from an earlier version keeps working.

    projects      id, name, notes, created, updated
    project_samples  project_id, sample_id            (a sample can be in several projects)
    project_files    project_id, sample_id, path, technique, added   (a file belongs to one sample; one upload can cover several samples)

Results are not copied: the work project reads them from the sample database (results table), so each module's data appears once."""
from __future__ import annotations

import datetime
import os
import sqlite3

from . import sampledb as SDB

WP_SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (id TEXT PRIMARY KEY, name TEXT, notes TEXT, created TEXT, updated TEXT);
CREATE TABLE IF NOT EXISTS project_samples (project_id TEXT, sample_id TEXT, PRIMARY KEY (project_id, sample_id));
CREATE TABLE IF NOT EXISTS project_files (project_id TEXT, sample_id TEXT, path TEXT, technique TEXT, added TEXT,
    PRIMARY KEY (project_id, sample_id, path));
CREATE TABLE IF NOT EXISTS raw_data (sample_id TEXT, technique TEXT, name TEXT, sha256 TEXT, content BLOB, added TEXT,
    PRIMARY KEY (sample_id, technique, name));
"""


def connect(path: str):
    con = SDB.connect(path)
    con.executescript(WP_SCHEMA)
    return con


def _now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def create(con, project_id: str, name: str = "", notes: str = "") -> str:
    """Creates a work project. Returns its id; an existing id raises so a project is never overwritten by accident."""
    pid = str(project_id).strip()
    if not pid:
        raise ValueError("a work project needs an id")
    if con.execute("SELECT 1 FROM projects WHERE id=?", (pid,)).fetchone():
        raise ValueError(f"work project '{pid}' already exists")
    con.execute("INSERT INTO projects VALUES (?,?,?,?,?)", (pid, name or pid, notes, _now(), _now()))
    con.commit()
    return pid


def add_samples(con, project_id: str, sample_ids) -> int:
    """Adds samples to a work project. Every id is checked first; if one is unknown, nothing is written (not even the known ones).
    Returns the number of samples actually added (already-present ones count 0)."""
    _need_project(con, project_id)
    ids = list(dict.fromkeys(str(s).strip() for s in sample_ids if str(s).strip()))
    unknown = [s for s in ids if not con.execute("SELECT 1 FROM samples WHERE id=?", (s,)).fetchone()]
    if unknown:                                   # check every id first: a refused call writes nothing at all
        raise ValueError(f"unknown sample(s), nothing added: {', '.join(unknown)}; add them to the sample database first")
    n = 0
    for sid in ids:                               # all ids are known; only now do we write
        cur = con.execute("INSERT OR IGNORE INTO project_samples VALUES (?,?)", (project_id, sid))
        n += cur.rowcount if cur.rowcount and cur.rowcount > 0 else 0   # only rows actually added (already-present samples count 0)
    con.commit()
    return n


def attach_files(con, project_id: str, sample_ids, paths, technique: str = "") -> int:
    """Attaches one or more files to one or more samples of the project in one go (one upload, several samples).
    A sample that is not in the project is refused. A (sample, file) pair that is already attached is refused with a clear
    message and nothing is overwritten. Returns the number of (sample, file) pairs written.
    The rollback on error also rolls back an open transaction of the caller, not only this call's rows."""
    _need_project(con, project_id)
    sids = [str(s).strip() for s in sample_ids if str(s).strip()]
    members = {r[0] for r in con.execute("SELECT sample_id FROM project_samples WHERE project_id=?", (project_id,))}
    outside = [s for s in sids if s not in members]
    if outside:
        raise ValueError(f"not in this work project: {', '.join(outside)}")
    n = 0
    try:                                          # one transaction: all rows of this call, or none
        for sid in sids:
            for p in paths:
                tech = technique or SDB.technique(os.path.basename(str(p)))
                if os.path.exists(str(p)):          # v2.27.3: the raw data is kept in the workbench, per sample and technique
                    with open(str(p), "rb") as fh:  # (a path that does not exist is only linked, as before)
                        store_raw(con, sid, tech, os.path.basename(str(p)), fh.read())
                try:
                    con.execute("INSERT INTO project_files VALUES (?,?,?,?,?)",
                                (project_id, sid, str(p), tech, _now()))
                except sqlite3.IntegrityError:
                    raise ValueError(f"already attached: {os.path.basename(str(p))} to sample {sid}; nothing overwritten") from None
                n += 1
        con.commit()
    except Exception:
        con.rollback()
        raise
    return n


def contents(con, project_id: str) -> dict:
    """The work project: its samples, their attached files, and their results from every module (from the sample database)."""
    _need_project(con, project_id)
    samples = [r[0] for r in con.execute(
        "SELECT ps.sample_id FROM project_samples ps JOIN samples s ON s.id=ps.sample_id WHERE ps.project_id=? ORDER BY s.paper IS NULL, s.paper, s.id",
        (project_id,))]
    out = {"id": project_id, "samples": [], "files": [], "results": {}}
    for sid in samples:
        out["samples"].append(sid)
        out["files"] += [dict(sample=sid, path=p, technique=t) for p, t in con.execute(
            "SELECT path, technique FROM project_files WHERE project_id=? AND sample_id=? ORDER BY technique, path", (project_id, sid))]
        out["results"][sid] = {sec: {} for (sec,) in con.execute(
            "SELECT DISTINCT section FROM results WHERE sample_id=? ORDER BY section", (sid,))}
        for sec, k, v in con.execute("SELECT section, key, value FROM results WHERE sample_id=? ORDER BY section, key", (sid,)):
            out["results"][sid][sec][k] = v
    return out


def _need_project(con, project_id: str):
    if not con.execute("SELECT 1 FROM projects WHERE id=?", (project_id,)).fetchone():
        raise ValueError(f"no work project '{project_id}'")


def items(con, project_id: str) -> list:
    """The quick-pick list of the Workbench: one row per (sample, file) of the project, with the technique, so one item can be
    opened without loading the whole project. Also one row per (sample, technique) that has results but no file."""
    _need_project(con, project_id)
    rows = [dict(sample=s, technique=t, path=p, kind="file") for s, p, t in con.execute(
        "SELECT sample_id, path, technique FROM project_files WHERE project_id=? ORDER BY sample_id, technique, path", (project_id,))]
    have = {(r["sample"], r["technique"]) for r in rows}
    for s, sec in con.execute("SELECT DISTINCT r.sample_id, r.section FROM results r JOIN project_samples ps ON ps.sample_id=r.sample_id "
                              "WHERE ps.project_id=? ORDER BY r.sample_id, r.section", (project_id,)):
        if (s, sec) not in have:
            rows.append(dict(sample=s, technique=sec, path=None, kind="results"))
    return rows


def item(con, project_id: str, sample_id: str, technique: str) -> dict:
    """One item for the Workbench: its file (if any) and its results for that technique, without loading the project.
    The sample must be in the project; otherwise the item is refused."""
    _need_project(con, project_id)
    if not con.execute("SELECT 1 FROM project_samples WHERE project_id=? AND sample_id=?", (project_id, sample_id)).fetchone():
        raise ValueError(f"not in this work project: {sample_id}")
    files = [p for (p,) in con.execute("SELECT path FROM project_files WHERE project_id=? AND sample_id=? AND technique=? ORDER BY path",
                                       (project_id, sample_id, technique))]
    results = {k: v for k, v in con.execute("SELECT key, value FROM results WHERE sample_id=? AND section=? ORDER BY key",
                                            (sample_id, technique))}
    return {"sample": sample_id, "technique": technique, "files": files, "results": results}


def assign(con, project_id: str, sample_id: str, technique: str, *, figure_png: bytes | None = None,
           values: dict | None = None, label: str = "", out_dir: str | None = None) -> dict:
    """Shared helper of the 'Assign to workproject' button (one for every module).

    Assigns one chart and/or one set of values to a sample of a work project:
    - the sample must already be in the project; otherwise nothing is written;
    - no silent overwrite: a value that already exists with a different value raises (the caller decides), and a chart file
      never replaces an existing one: its name gets a number suffix when it already exists;
    - database rows are written first, then the chart file; if anything fails, the file written so far is removed and the
      database changes are rolled back;
    - the chart goes to out_dir, which defaults to Documents/Reticula/workbench/<project> (outside the repository).
    Returns {'path': ..., 'values': n}."""
    _need_project(con, project_id)
    if not con.execute("SELECT 1 FROM project_samples WHERE project_id=? AND sample_id=?", (project_id, sample_id)).fetchone():
        raise ValueError(f"not in this work project: {sample_id}")
    import json
    # 1. check the values before writing anything: an existing different value is refused, an identical one is a no-op
    to_write = []
    for k, v in (values or {}).items():
        new = json.dumps(v, ensure_ascii=False)
        row = con.execute("SELECT value FROM results WHERE sample_id=? AND section=? AND key=?", (sample_id, technique, k)).fetchone()
        if row is not None and row[0] != new:
            raise ValueError(f"{sample_id} {technique} {k} already has a different value ({row[0]}); nothing written")
        if row is None:
            to_write.append((k, new))
    path = None
    if figure_png is not None:
        folder = out_dir or os.path.join(os.path.expanduser("~"), "Documents", "Reticula", "workbench", project_id)
        os.makedirs(folder, exist_ok=True)
        stem = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in f"{sample_id}_{technique}_{label or 'figure'}")
        path, n = os.path.join(folder, stem + ".png"), 1
        while os.path.exists(path):                 # never replace an existing chart: take a new name
            path, n = os.path.join(folder, f"{stem}_{n}.png"), n + 1
    written_file = None
    try:
        # 2. database rows first (one transaction)
        if path is not None:
            con.execute("INSERT INTO project_files VALUES (?,?,?,?,?)", (project_id, sample_id, path, technique, _now()))
        for k, new in to_write:
            con.execute("INSERT INTO results VALUES (?,?,?,?,?,?)", (sample_id, technique, k, new, f"workbench:{project_id}", _now()))
        # 3. then the file; if writing it fails, the rows above are rolled back by the except below
        if path is not None:
            with open(path, "xb") as fh:            # 'x': fails if the file appeared meanwhile, never overwrites
                fh.write(figure_png)
            written_file = path
        con.commit()
    except Exception:
        con.rollback()
        if written_file and os.path.exists(written_file):
            os.remove(written_file)
        raise
    return {"path": path, "values": len(to_write)}


def store_raw(con, sample_id: str, technique: str, name: str, content: bytes) -> bool:
    """v2.27.3: keeps a copy of one raw data file for one sample and technique, inside the workbench, so any work project can
    use it (a comparison can take samples from several projects). Same name and same content: nothing written, returns False.
    Same name with other content: refused, nothing overwritten. Does not commit: the caller commits."""
    import hashlib
    if not con.execute("SELECT 1 FROM samples WHERE id=?", (sample_id,)).fetchone():
        raise ValueError(f"unknown sample: {sample_id}")
    sha = hashlib.sha256(content).hexdigest()
    row = con.execute("SELECT sha256 FROM raw_data WHERE sample_id=? AND technique=? AND name=?", (sample_id, technique, name)).fetchone()
    if row is not None:
        if row[0] == sha:
            return False
        raise ValueError(f"{sample_id} {technique} already has a different file named {name}; nothing overwritten")
    con.execute("INSERT INTO raw_data VALUES (?,?,?,?,?,?)", (sample_id, technique, name, sha, sqlite3.Binary(content), _now()))
    return True


def raw_items(con, sample_id: str) -> list:
    """(technique, name, content) of every stored raw file of one sample."""
    return [(t, n, bytes(c)) for t, n, c in con.execute(
        "SELECT technique, name, content FROM raw_data WHERE sample_id=? ORDER BY technique, name", (sample_id,))]


def import_linked(con, sample_ids, src_db: str) -> int:
    """Copies the files that the sample database links to these samples (its files table) into the workbench as raw data.
    Returns how many were stored new. Missing files and name conflicts are skipped (a conflict is never overwritten)."""
    if not os.path.exists(src_db):
        return 0
    s = sqlite3.connect(src_db)
    try:
        links = list(s.execute("SELECT sample_id, path, technique FROM files"))
    except sqlite3.Error:
        links = []
    finally:
        s.close()
    n = 0
    for sid, p, t in links:
        if sid not in set(sample_ids) or not p or not os.path.exists(p):
            continue
        with open(p, "rb") as fh:
            data = fh.read()
        try:
            n += store_raw(con, sid, t or SDB.technique(os.path.basename(p)) or "other", os.path.basename(p), data)
        except ValueError:
            continue
    con.commit()
    return n
