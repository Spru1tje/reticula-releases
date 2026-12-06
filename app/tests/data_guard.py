"""Data guard for the CI: fails when a commit changes files that must never be committed by a test run.

Usage: python tests/data_guard.py <base-ref> [<head-ref>]
It lists the changed paths between base and head and exits 1 when one of them is sample_store.json or lies under
tests/data/. Exit 0 when clean, 2 when git cannot give the list. No test data is read."""
import subprocess
import sys

PROTECTED = ("app/sample_store.json", "sample_store.json")
PROTECTED_DIRS = ("app/tests/data/", "tests/data/")


def protected(path: str) -> bool:
    p = path.replace("\\", "/")
    return p in PROTECTED or any(p.startswith(d) for d in PROTECTED_DIRS)


def changed_paths(base: str, head: str):
    out = subprocess.run(["git", "diff", "--name-only", f"{base}...{head}"], capture_output=True, text=True)
    if out.returncode != 0:
        return None
    return [line for line in out.stdout.splitlines() if line.strip()]


def main(argv):
    if len(argv) not in (2, 3):
        print("usage: data_guard.py <base-ref> [<head-ref>]")
        return 2
    base = argv[1]
    head = argv[2] if len(argv) == 3 else "HEAD"
    paths = changed_paths(base, head)
    if paths is None:
        print("git could not list the changed paths")
        return 2
    bad = [p for p in paths if protected(p)]
    if bad:
        print("protected data changed: " + ", ".join(bad))
        return 1
    print(f"clean: {len(paths)} changed path(s), none protected")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
