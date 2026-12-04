# Reticula 2.26.1

## Nieuw
- **Zetasizer (DLS/ZETA)**: zetagrafiek met runs per monster; labels, foutbalken en staafbreedte instelbaar; runs-selectie werkt ook op de chart-label (ZrO$_2$).
- **DLS-figuur**: de toggles Z-average / PDI / ζ / SD zijn gecontroleerd; bij een bestand zonder grootteverdeling een melding.
- **N2-pagina (porositeit)**: porievolume als getal uit de porieverdeling (V_total, V_micro <2 nm, V_meso 2–50 nm) en de PSD naast het cumulatieve porievolume.
- **Rietveld (structuur)**: dispersiecorrectie f′/f″ (Chantler-waarden via xraydb; niet tegen de primaire NIST-tabel gecontroleerd); anisotrope ADP per equivalent atoom, beperkt tot de site-symmetrie; atoompositie in de verfijning.

## Beperkingen
- De Rietveld-validatie is synthetisch en uit hetzelfde forward model als de verfijning: geen onafhankelijke validatie.
- De volledige anisotrope U en de atoompositie zijn bij een slechte startschatting niet herstelbaar binnen tolerantie.
- De standaardmethode blijft "Rietveld (structure known)" zonder atoomverfijning.
- MOF-801 (4–50° 2θ): ADP-U's van alle 15 posities zijn niet bepaald; de UI toont een waarschuwing.

## Gecombineerd met 2.26.0 (remote)
- De PXRD-fasebepaling met eigen CIF-bibliotheek uit 2.26.0 is hierin opgenomen (zie RELEASE_NOTES_v2.26.0.md).
