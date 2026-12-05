"""Pre-tag check: generated text files must keep LF on every checkout, including Windows (where git may write CRLF).

Checks the pinned rule in .gitattributes and that the generated index on disk has no CR bytes. Byte-exact comparisons of
generated text depend on this (see test_reticon_index.py); this test makes the requirement explicit before a tag."""
import os

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(APP)
PINNED = "docs/icons/INDEX.md"


def test_gitattributes_pins_generated_index_to_lf():
    with open(os.path.join(ROOT, ".gitattributes"), encoding="utf-8") as fh:
        rules = [line.split() for line in fh.read().splitlines() if line.strip() and not line.startswith("#")]
    assert any(parts[0] == PINNED and "eol=lf" in parts for parts in rules), f"{PINNED} must be pinned with eol=lf"


def test_index_on_disk_has_no_carriage_return():
    raw = open(os.path.join(ROOT, *PINNED.split("/")), "rb").read()
    assert b"\r" not in raw, f"{PINNED} has CR bytes; it must be LF on every checkout"
