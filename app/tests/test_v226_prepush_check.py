"""Pre-push check: line-ending flips are found per commit range, and blocked names are refused. Runs on a throwaway git repository."""
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "tools"))
import prepush_check as P  # noqa: E402


def _git(repo, *args):
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "t@example.invalid")
    _git(tmp_path, "config", "user.name", "t")
    _git(tmp_path, "config", "core.autocrlf", "false")
    monkeypatch.setattr(P, "REPO", str(tmp_path))
    return tmp_path


def _commit(repo, name, data: bytes, msg):
    (repo / name).write_bytes(data)
    _git(repo, "add", name)
    _git(repo, "commit", "-q", "-m", msg)


def test_line_ending_flip_in_one_commit_is_found(repo):
    _commit(repo, "a.py", b"x = 1\r\ny = 2\r\n", "crlf")
    base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()
    _commit(repo, "a.py", b"x = 1\ny = 2\n", "flip to lf")
    problems = P.check([f"{base}..HEAD"])
    assert any("line-ending change" in p and "a.py" in p and "crlf -> lf" in p for p in problems), problems


def test_unchanged_endings_pass(repo):
    _commit(repo, "a.py", b"x = 1\r\n", "crlf")
    base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()
    _commit(repo, "a.py", b"x = 2\r\n", "edit, same endings")
    assert P.check([f"{base}..HEAD"]) == []


def test_blocked_file_name_is_refused(repo):
    _commit(repo, "seed.txt", b"seed\n", "seed")
    base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()
    _commit(repo, "sample_store.json", b"{}\n", "private store")
    assert any("blocked file" in p and "sample_store.json" in p for p in P.check([f"{base}..HEAD"]))


def test_eol_kind():
    assert P._eol_kind("a\r\nb\r\n") == "crlf"
    assert P._eol_kind("a\nb\n") == "lf"
    assert P._eol_kind("a\r\nb\n") == "mixed"
    assert P._eol_kind("") == "lf"
