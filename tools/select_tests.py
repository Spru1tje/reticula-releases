"""Pick the tests that a change can affect (used by the CI; the nightly run always runs everything).

Usage:  python tools/select_tests.py <changed-file> [<changed-file> ...]
Prints one pytest node/file per line, or the word ALL when the whole suite must run.

Rules:
  * a change to a core file (app.py, the launcher, style, readers, numentry, levels, pagestate, ...) -> ALL;
  * a change to a module mfs/<x>.py -> every test file that imports mfs.<x> (directly or through another mfs module, transitively);
  * a change to a test file -> that test file;
  * a change to anything else (docs, example data, workflows) -> no tests needed unless it is listed in CORE.
Dynamic imports that cannot be read statically are a known gap; that is what the nightly full run is for.
"""
from __future__ import annotations

import ast
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(os.path.dirname(HERE), "app")
TESTS = os.path.join(APP, "tests")

# changes to these run the whole suite: the app and the shared plumbing every page depends on
CORE = {
    "app.py", "mfs_launcher.py", "mfs/__init__.py", "mfs/style.py", "mfs/readers.py", "mfs/numentry.py", "mfs/levels.py",
    "mfs/pagestate.py", "mfs/analysis.py", "mfs/plots.py", "mfs/figctl.py", "mfs/figctl_ui.py", "mfs/ui.py", "mfs/samplestore.py",
    "mfs/samplelist.py", "mfs/labelmove.py", "mfs/helpdocs.py", "mfs/helppdf.py", "mfs/pages/__init__.py", "mfs/pages/help.py",
    "mfs/pages/common.py",
}


def _imports(path: str) -> set[str]:
    """Every module name a file imports from the mfs package (absolute and 'from mfs import x' forms)."""
    try:
        tree = ast.parse(open(path, encoding="utf-8", errors="replace").read())
    except SyntaxError:
        return set()
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name == "mfs" or a.name.startswith("mfs."):
                    found.add(a.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            if node.module == "mfs" or node.module.startswith("mfs."):
                found.add(node.module)
                if node.module == "mfs":
                    for a in node.names:
                        found.add(f"mfs.{a.name}")
    return found


def _module_of(rel: str) -> str | None:
    """'mfs/pages/x.py' -> 'mfs.pages.x'; None for files that are not python modules of the package."""
    if not rel.endswith(".py"):
        return None
    return rel[:-3].replace("/", ".")


def _graph() -> dict[str, set[str]]:
    """module -> the mfs modules it imports (only the mfs package is followed)."""
    g: dict[str, set[str]] = {}
    root = os.path.join(APP, "mfs")
    for dp, _dn, fn in os.walk(root):
        for f in fn:
            if not f.endswith(".py"):
                continue
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, APP).replace(os.sep, "/")
            mod = _module_of(rel)
            if mod is None:
                continue
            if mod.endswith(".__init__"):
                mod = mod[: -len(".__init__")]
            g[mod] = _imports(p)
    return g


def _test_deps(graph: dict[str, set[str]]) -> dict[str, set[str]]:
    """test file -> the mfs modules it reaches, directly or through other mfs modules."""
    out: dict[str, set[str]] = {}
    for dp, _dn, fn in os.walk(TESTS):
        for f in fn:
            if not (f.startswith("test_") and f.endswith(".py")):
                continue
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, APP).replace(os.sep, "/")
            direct = _imports(p)
            reach: set[str] = set()
            todo = list(direct)
            while todo:
                m = todo.pop()
                if m in reach:
                    continue
                reach.add(m)
                todo.extend(graph.get(m, set()) - reach)
            out[rel] = reach
    return out


def select(changed: list[str]) -> list[str] | str:
    graph = _graph()
    deps = _test_deps(graph)
    picked: set[str] = set()
    for raw in changed:
        rel = raw.replace("\\", "/")
        if rel.startswith("app/"):
            rel = rel[len("app/"):]
        if rel in CORE:
            return "ALL"
        if rel.startswith("tests/") and os.path.basename(rel).startswith("test_"):
            picked.add(rel)
            continue
        mod = _module_of(rel)
        if mod is None or not rel.startswith("mfs/"):
            continue
        if mod.endswith(".__init__"):
            mod = mod[: -len(".__init__")]
        # a page submodule is reached through the page that imports it (spectra, bioassays, ...) and then through app.py: the app tests cover it
        if mod.startswith("mfs.pages."):
            return "ALL"
        for test, reach in deps.items():
            if mod in reach:
                picked.add(test)
    return sorted(picked)


if __name__ == "__main__":
    files = sys.argv[1:]
    res = select(files)
    if res == "ALL":
        print("ALL")
    else:
        for t in res:
            print(t)
