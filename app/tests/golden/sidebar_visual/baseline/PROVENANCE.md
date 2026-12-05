# Sidebar visual baseline: provenance

This folder holds the baseline for tests/test_reticon_sidebar_visual.py.
The baseline file itself lives one level up: app/tests/golden/sidebar_visual/sidebar_standard.png (read by the test and the checker). This folder only holds this note.

Each baseline must record:
- the CI run id that made it (workflow sidebar-visual, update_baseline=true)
- the runner (OS image) and the Microsoft Edge version recorded by that run
- the sha256 of the PNG
- the metric and the difference against the previous baseline (test metric: max over RGB, tolerance 8)
- whether it is provisional (until two update-free runs on the runner are green with the 0.50% threshold)

Current status: no baseline on main (removed in b6032dd at the user's request).
Previous provisional baseline: run 46088333433, sha256 162acbbd91981bf2168b8119aeb65b4113a7ba3d6969573aa6cdf7c2c797e19b (see git history, commit d1568f2).
