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

from . import sampledb as SDB

WP_SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (id TEXT PRIMARY KEY, name TEXT, notes TEXT, created TEXT, updated TEXT);
CREATE TABLE IF NOT EXISTS project_samples (project_id TEXT, sample_id TEXT, PRIMARY KEY (project_id, sample_id));
CREATE TABLE IF NOT EXISTS project_files (project_id TEXT, sample_id TEXT, path TEXT, technique TEXT, added TEXT,
    PRIMARY KEY (project_id, sample_id, path));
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
    A sample that is not in the project is refused. Returns the number of (sample, file) pairs written."""
    _need_project(con, project_id)
    sids = [str(s).strip() for s in sample_ids if str(s).strip()]
    members = {r[0] for r in con.execute("SELECT sample_id FROM project_samples WHERE project_id=?", (project_id,))}
    outside = [s for s in sids if s not in members]
    if outside:
        raise ValueError(f"not in this work project: {', '.join(outside)}")
    n = 0
    for sid in sids:
        for p in paths:
            con.execute("INSERT OR REPLACE INTO project_files VALUES (?,?,?,?,?)",
                        (project_id, sid, str(p), technique or SDB.technique(os.path.basename(str(p))), _now()))
            n += 1
    con.commit()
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
