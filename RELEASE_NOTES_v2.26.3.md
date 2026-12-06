# Reticula 2.26.3

## Nieuw
- TEM: schaalcontrole op de TEM-pagina; bij afwijking >2 % zonder bevestiging worden de exportknoppen verborgen (alleen op die pagina).
- Rietveld: waarschuwing bij een B-parameter op zijn grens.
- N2: PSD-breedte in de tabel.
- QA: gebruikersgids-naam gecorrigeerd; controles op het lichte thema en op Windows-regeleinden.
- Tooling: data-guard voor sample_store.json en testdata (los controlescript).

## Beperkingen
- De TEM-schaalcontrole is gebouwd en getest met de volledige app; de andere modules zijn ongewijzigd.
- Figuren blijven zichtbaar bij een onbevestigde schaal, ook als ze niet exporteerbaar zijn; alleen de exportknoppen zijn dan verborgen.
- Zie RELEASE_NOTES_v2.26.2.md voor de Rietveld-beperkingen (ADP en atoompositie op MOF-801).
