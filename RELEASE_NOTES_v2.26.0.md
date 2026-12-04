## 2.26.0

### PXRD: phase identification with your own CIF library (new)
- Expander "Phase identification" in the PXRD tab, in three parts:
  - **Library:** add a single CIF or a ZIP of CIF files. Every file is validated by parsing it; duplicates (same content) are stored once; a ZIP may not contain paths that leave the folder; unreadable files are listed with the reason. Provenance (mineral name, AMCSD/COD code, journal) is read from the CIF header and shown with each phase.
  - **Identify:** the peaks of the selected pattern, or of another pattern file (xy, dat, txt, csv, rasx), are matched against the bundled library and the user library. Results are ranked with recall, precision, the best lattice scale and a confidence level. Phases can be ticked on or off.
  - **Figure:** the measured pattern with the reflections of the ticked phases; "only observed reflections" draws only the reflections with a matching peak.
- Validation: a pattern simulated from an imported CIF is identified as that phase first (tests/test_v2260_phaseid.py).

### Fix: Background = None (thermometry)
- With Background = None the thermometry tab stopped when the straight-line window baseline gave a zero or negative band area, and the options below disappeared. The raw counts above zero are now integrated in that case and the page says so (tests/test_v2222_bg_none.py).

### Notes
- The bundled reference library is unchanged. Own CIF files are stored in Documents/Reticula/cif_library and are not part of the release.
- Asbestos minerals are not in the bundled library; they can be added as your own CIFs from a database you trust.