# Reticula 2.27.3

## Nieuw
- **Workbench op alle modules**: 📌 Assign to workproject staat nu onder elke grafiek van elke module, niet alleen bij PXRD. De code staat in `mfs/wbassign.py`.
- **Eigen zijbalk-categorie** voor de Workbench, direct onder Start.
- **Ruwe data per sample en techniek**: bij het koppelen van een bestand wordt een kopie in de workbench bewaard. Die kopie hangt niet af van de plek van het origineel en is beschikbaar in elk werkproject. "Copy the linked data files" neemt ook de bestanden over die de sample-database aan een sample koppelt.
- **Figuur uit de ruwe data** (sectie 3): samples uit verschillende werkprojecten in één figuur, één paneel per techniek, één lijn per sample. Met normaliseren vergelijk je de vorm. Download als PNG, of opslaan bij een sample van een project.
- **Samples vergelijken** (sectie 4): de opgeslagen resultaten van samples naast elkaar.

## Beperkingen
- Het opslaan van een figuur bij een sample is alleen als functie getest, niet via de knop in de app.
- Grafieken van TGA, DSC, UV/Vis en andere technieken gaan via een algemene lezer voor twee kolommen; die zijn niet op echte bestanden van die technieken getest.
- Bestanden die vóór deze versie gekoppeld waren, krijgen pas een kopie bij opnieuw koppelen of via "Copy the linked data files". Tot die tijd worden ze van hun pad gelezen, als dat nog bestaat.
- Een ander bestand onder dezelfde naam voor dezelfde sample wordt geweigerd, niet overschreven.
- De gerichte workbench-tests slagen (55); de volledige testsuite draait in de release-CI.
