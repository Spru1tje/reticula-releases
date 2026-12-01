# Reticula 2.25.0

## Nieuw
- **Zetasizer (DLS/ZETA)**: runs uit een DTS-bestand kun je per sample toewijzen. Standaard blijven runs van één bestand bij elkaar; je kunt ze splitsen en aan één of meerdere samples koppelen.
- **Zetagrafiek**: nieuwe, mooiere grafiek. Meerdere zeta-DTS-bestanden kunnen in dezelfde grafiek. De foutbalk is de spreiding tussen runs.
- **PXRD**: het 2θ-bereik loopt nu van 0 tot 120 °2θ. Buiten de gemeten data krijg je een waarschuwing; er wordt niets geëxtrapoleerd.
- **Particle sizer (rods)**: de staafcontouren worden op de pagina getekend. De uitsluitingscirkels blijven apart beschikbaar.
- **CIF-tab, figuren**: optionele schaalbalk van 10 Å, kleurlegenda en zone-titel ([001], [100], [010]). Export als PNG en TIFF op 300 dpi, alleen bij download.
- **PXRD/CIF-tab, hkl-indexering**: kies reflecties (bijv. 002, 110, 020, 220, 040, 330); ze worden als gestippelde lijnen met label getekend, op de 2θ uit de celparameters (Cu Kα1, afgerond op 1,5406 Å).

## Correcties
- Zetasizer: bij het samenvoegen van meerdere bestanden kloppen de record-nummers nu (geen gaten).

## Bekende beperkingen
- Zetasizer: "aaneengesloten" geldt per bestand; uitgevinkte runs laten een gat in de nummering. De waarden blijven uniek en worden nergens als exacte nummers gebruikt.
- Rods: de overlay houdt de outline-beelden van een grote stapel tegelijk in het geheugen.
- PXRD-bereik: boven de laatst gemeten 2θ zijn er geen data; de grafiek toont dan alleen de waarschuwing.
- CIF-figuren: de 3D-perspectieven met per-atoom-labels (zoals in de voorbeeldfiguur) zijn nog niet gebouwd. Atoomlabels zijn alleen aan of uit te zetten via de bestaande labels-keuze.
- Test voor de PXRD-range is een tekstcontrole op de bron, geen gedragstest.
