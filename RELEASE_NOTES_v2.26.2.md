# Reticula 2.26.2

## Nieuw
- PXRD: anisotrope ADP en dispersie f′/f″ zijn aan te zetten (standaard uit).
- N2: PSD-keuze in de export; runs en toggles per project bewaard.
- Tooling: pre-push-controle en reviewhulp; versie- en Windows-controles.
- QA: contrastcontrole voor het lichte thema; TEM-helptekst bijgewerkt.

## Verwijderd
- test_zetasizer_dts_reads_names_and_intensity_distribution (privé meetbestand) uit test_v214.py.

## Beperkingen
- MOF-801 (4–50° 2θ): de B per element is onderbepaald; GSAS-II komt niet overeen; geen fysisch betrouwbare ADP-schatting.
- ADP en atoompositie zijn synthetisch gevalideerd (geen onafhankelijke validatie).
- Standaardmethode blijft "Rietveld (structure known)".
