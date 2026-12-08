# Reticula 2.27.1

## Nieuw
- NMR: toewijzingstabel bewerkbaar. De multiplet-cel van elke H-rij kan met de hand worden gezet: auto, not observed, of één multiplet. Alleen de gewijzigde rijen worden vastgelegd; de rest blijft automatisch. Knop "Reset manual corrections" wist ze. Slepen-en-neerzetten blijft werken.

## Bekend open punt
- Een KeyError `st.session_state has no key "nmr1h_k"` op de NMR-pagina (gemeld door een gebruiker) is nog niet gereproduceerd. In een AppTest blijven de slider en zijn state staan op Standard en Advanced. Deze release lost het niet op.

## Beperkingen
- Basis is 2.27.0 (commit 3904cb9). Die commit bevat een tijdelijke CI-markering: de magnificatie-OCR-check (test_calibrate_synthetic_magnification_ocr) wordt op GitHub Linux overgeslagen omdat die Tesseract-versie het label "x10.0k" niet leest. Lokaal (Tesseract 5.4.0) draait de check wel.
