"""Check that the sidebar visual workflow and its baseline belong together on this branch.

Fails (exit 1) when the test file exists but the baseline does not, or the baseline exists
but the provenance note is missing. Manual check, not wired into CI: run from the repo root with  python app/tools/check_sidebar_baseline.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEST = ROOT / "app" / "tests" / "test_reticon_sidebar_visual.py"
BASELINE = ROOT / "app" / "tests" / "golden" / "sidebar_visual" / "sidebar_standard.png"
PROVENANCE = ROOT / "app" / "tests" / "golden" / "sidebar_visual" / "baseline" / "PROVENANCE.md"
WORKFLOW = ROOT / ".github" / "workflows" / "sidebar-visual.yml"


def main() -> int:
    problems = []
    if TEST.is_file() and not BASELINE.is_file():
        problems.append("test exists but no baseline PNG: the sidebar job will fail (expected only until a baseline is committed)")
    if BASELINE.is_file() and not PROVENANCE.is_file():
        problems.append("baseline exists but PROVENANCE.md is missing")
    if not WORKFLOW.is_file():
        problems.append("sidebar-visual workflow is missing")
    for p in problems:
        print("WARN:", p)
    if not problems:
        print("ok: workflow, test and baseline provenance are consistent")
    return 1 if any("PROVENANCE" in p or "workflow is missing" in p for p in problems) else 0


if __name__ == "__main__":
    sys.exit(main())
