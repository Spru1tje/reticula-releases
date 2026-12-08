## 2.26.4

### Fix: PXRD Normalisation = none
- With Normalisation set to none, the PXRD figure still scaled every pattern to a maximum of 1. Now the counts are drawn as measured; max, min-max and area still scale each trace (tests/test_v2264_pxrd_none.py).

### CI
- pytest-xdist added: CI tests run in parallel (-n auto), about 3x faster per job.
- Changed-tests workflow (ci-changed.yml) with tools/select_tests.py: only the tests a change can affect run on push; core files and page modules run everything; nightly full run (nightly.yml).
