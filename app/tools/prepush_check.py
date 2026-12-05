"""Developer tool: pre-push check. Refuses a push that would send files the repo must not carry (line-ending flips in tracked files,
secrets, private data, sample_store.json, review packages). Install per machine as a git hook (this script does not change core.hooksPath):

    python tools/prepush_check.py --install            writes .git/hooks/pre-push (refuses to overwrite a hook that is not ours)
    python tools/prepush_check.py                      checks the upstream range of the current branch (never reads stdin)
    python tools/prepush_check.py --stdin              checks the refs git passes on stdin (what the hook uses)

The hook exits 0 when this checkout has no app/tools/prepush_check.py, so pushing works in every checkout.
Exit 0 = ok, 1 = blocked (the reason is printed). Only reads the repository; it never changes files or commits."""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # app/
REPO = os.path.dirname(HERE)
ZERO = "0" * 40
BLOCK_NAMES = (r"(^|/)sample_store\.json$", r"(^|/)review_pkg/", r"(^|/)\.env$", r"(^|/)credentials\.json$",
               r"(^|/)\.claude/settings\.local\.json$", r"\.reticula$")
SECRET_PAT = re.compile(r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)")
HOOK = (
    "#!/bin/sh\n"
    "# installed by tools/prepush_check.py. Runs the check of the checkout being pushed; if that checkout has no\n"
    "# app/tools/prepush_check.py, the push goes on silently (exit 0), so pushing works everywhere.\n"
    'ROOT="$(git rev-parse --show-toplevel)"\n'
    '[ -f "$ROOT/app/tools/prepush_check.py" ] || exit 0\n'
    'exec python "$ROOT/app/tools/prepush_check.py" --stdin\n'
)


def _git(args, text=True):
    r = subprocess.run(["git"] + args, cwd=REPO, capture_output=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout or ""


def _ranges_from_stdin():
    """Ranges from the pre-push input (lines: local ref, local sha, remote ref, remote sha). Empty when nothing is on stdin."""
    ranges = []
    for line in sys.stdin.read().splitlines():
        parts = line.split()
        if len(parts) != 4 or parts[1] == ZERO:
            continue                                   # deleting a branch sends no commits
        local, remote = parts[1], parts[3]
        if remote != ZERO:
            ranges.append(f"{remote}..{local}")
        else:                                          # a new branch: only the commits that no remote branch has yet
            rc, out = _git(["rev-list", "--reverse", local, "--not", "--remotes"])
            new = [c for c in out.split() if c]
            if rc == 0 and new:
                ranges.append(f"{new[0]}^..{local}")  # from the parent of the oldest new commit to the tip
    return ranges


def _upstream_range():
    rc, _ = _git(["rev-parse", "--verify", "@{u}"])
    return ["@{u}..HEAD"] if rc == 0 else []


def _blob(rev, path):
    """File content at a revision, as text with its CR characters kept (text mode would hide CRLF)."""
    r = subprocess.run(["git", "show", f"{rev}:{path}"], cwd=REPO, capture_output=True)
    return r.stdout.decode("utf-8", errors="replace") if r.returncode == 0 else ""


def _eol_kind(text):
    """'crlf' when every line ends CRLF, 'lf' when there is no CR, otherwise 'mixed'. Empty text counts as 'lf'."""
    lines = text.count("\n")
    crlf = text.count("\r\n")
    if lines == 0 or crlf == 0:
        return "lf"
    return "crlf" if crlf == lines else "mixed"


def check(ranges):
    """Problems in the commits of each range. Line endings are compared per range: the file at the base of the range against the file
    at its tip, so a flip made in one commit is found even when the working tree is clean."""
    problems = []
    for rng in ranges:
        base, _, tip = rng.partition("..")
        rc, names = _git(["diff", "--name-status", rng])
        if rc != 0:
            problems.append(f"cannot read range {rng}")
            continue
        for row in filter(None, names.splitlines()):
            status, _, path = row.partition("\t")
            if any(re.search(p, path) for p in BLOCK_NAMES):
                problems.append(f"blocked file in push ({rng}): {path}")
            if status.startswith("M"):
                old, new = _blob(base, path), _blob(tip, path)
                if _eol_kind(old) != _eol_kind(new):
                    problems.append(f"line-ending change in {rng}: {path} ({_eol_kind(old)} -> {_eol_kind(new)})")
        _, diff = _git(["diff", rng, "--unified=0"])
        for n, line in enumerate(diff.splitlines(), 1):
            if line.startswith("+") and not line.startswith("+++") and SECRET_PAT.search(line):
                problems.append(f"possible secret in added line ({rng}, diff line {n})")
    return problems


def install():
    rc, git_dir = _git(["rev-parse", "--git-path", "hooks"])
    git_dir = git_dir.strip()
    path = git_dir if os.path.isabs(git_dir) else os.path.join(REPO, git_dir)
    os.makedirs(path, exist_ok=True)
    target = os.path.join(path, "pre-push")
    if os.path.exists(target):
        with open(target, encoding="utf-8", errors="replace") as fh:
            if "installed by tools/prepush_check.py" not in fh.read():
                print(f"not installed: {target} is a hook that is not ours; remove it first")
                return 1
    with open(target, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(HOOK)
    print(f"installed: {target}")
    return 0


def main(argv):
    if "--install" in argv:
        return install()
    ranges = _ranges_from_stdin() if "--stdin" in argv else _upstream_range()
    problems = check(ranges)
    for p in problems:
        print("BLOCKED:", p)
    if not problems:
        print(f"pre-push check: ok ({len(ranges)} range(s))")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
