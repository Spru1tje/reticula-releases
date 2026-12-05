"""Developer tool: build a review package for a branch (diff against its base, the new and changed files, the commit list, and the
short hashes), so the reviewer sees one patch and one place for the test output. Read-only: it writes only the output folder you
name; it never commits, pushes or changes the repository.

Usage:  python tools/review_helper.py --base release/2.26.0 [--out review_pkg] [--test]
  --base  the branch or commit the change is measured against (default: origin/HEAD, then release/2.26.0)
  --out   folder for the package (default: review_pkg next to the repo); it must not already exist
  --test  also run the CI test command in app/ and record its summary line"""
import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # app/
REPO = os.path.dirname(HERE)
CI_TESTS = ["-m", "pytest", "-q", "-p", "no:cacheprovider", "--ignore-glob=tests/*_e2e_browser.py", "--ignore=tests/test_downloads_browser.py"]


def _git(args, cwd=REPO):
    r = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "").strip(), (r.stderr or "").strip()


def _head(branch):
    rc, out, _ = _git(["rev-parse", "--short", "HEAD"])
    return out if rc == 0 else "unknown"


def build(base, out_dir, run_tests=False):
    rc, _, err = _git(["rev-parse", "--verify", base])
    if rc != 0:
        raise SystemExit(f"base not found: {base} ({err})")
    if os.path.exists(out_dir):
        raise SystemExit(f"output folder exists, choose another: {out_dir}")
    os.makedirs(out_dir)
    _, branch, _ = _git(["rev-parse", "--abbrev-ref", "HEAD"])
    _, log, _ = _git(["log", "--oneline", f"{base}..HEAD"])
    _, stat, _ = _git(["diff", "--stat", base])
    _, diff, _ = _git(["diff", base])
    _, untracked, _ = _git(["ls-files", "--others", "--exclude-standard"])
    new_files = []
    for rel in filter(None, untracked.splitlines()):            # new files as added-file diffs; the index is not touched
        r = subprocess.run(["git", "diff", "--no-index", "--", os.devnull, rel], cwd=REPO, capture_output=True,
                           encoding="utf-8", errors="replace")
        if r.stdout:
            new_files.append(r.stdout)
    with open(os.path.join(out_dir, "review.patch"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(diff + "\n" + "".join(new_files))
    lines = [f"branch: {branch}", f"base: {base}", f"HEAD: {_head(branch)}", "", "commits on top of base:", log or "(none)", "",
             "diff stat:", stat or "(no tracked changes)", "", "new (untracked) files, not in the patch:", untracked or "(none)"]
    if run_tests:
        import subprocess as sp
        env = dict(os.environ, MFS_NO_UPDATE_CHECK="1", PYTHONUTF8="0")
        r = sp.run([sys.executable] + CI_TESTS, cwd=HERE, capture_output=True, encoding="utf-8", errors="replace", env=env)
        summary = next((l for l in reversed(r.stdout.splitlines()) if " passed" in l or " failed" in l or " error" in l), "(no summary)")
        lines += ["", f"tests (exit {r.returncode}): {summary}"]
    with open(os.path.join(out_dir, "review.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    return out_dir


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--base", default=None)
    ap.add_argument("--out", default=os.path.join(REPO, "review_pkg"))
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args(argv)
    base = a.base
    if base is None:
        rc, _, _ = _git(["rev-parse", "--verify", "origin/HEAD"])
        base = "origin/HEAD" if rc == 0 else "release/2.26.0"
    out = build(base, a.out, a.test)
    print(f"review package: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
