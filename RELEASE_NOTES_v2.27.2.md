# Reticula 2.27.2

## Nieuw
- Workbench-pagina: werkproject aanmaken, samples toevoegen, bestanden koppelen en één item openen. Deze pagina zat niet in 2.27.0 en 2.27.1; die releases hadden alleen de knop "Assign to workproject" in de PXRD-pagina.

## Beperkingen
- Het Workbench-menu-item gebruikt het icoon van Sample database (bewust; eigen icoon volgt later).
- Basis is 2.27.1 (tag v2.27.1, commit 6b22ce9). De NMR-bewerkbare tabel is ongewijzigd ten opzichte van 2.27.1.
- Open punt uit 2.27.1 blijft: de KeyError `nmr1h_k` is niet gereproduceerd.
