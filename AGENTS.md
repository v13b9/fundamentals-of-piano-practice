# Fundamentals of Piano Practice, 3rd edition (Sphinx)

Sphinx adaptation of Chuan C. Chang's book, generated from the author's free
PDF (`pdf/FOPP3_2Single.pdf`). Modelled on gmoe/piano_fundamentals (2nd edition).

- `tools/convert.py` writes everything under `source/` except `index.rst`,
  `about.rst`, `conf.py` and `_static/*.css`, which are hand-written. Fix
  conversion problems in the script, not in the generated `.rst`, then rerun:
  `uv run python tools/convert.py pdf/FOPP3_2Single.pdf source`.
- `tools/verify.py` checks that the built ePub holds all of the PDF's words.
- Build: `uv run sphinx-build -W -b html source _build/html` (or `-b epub`).
- Keep the author's wording, numbering and emphasis. The copyright notice
  ("copy permitted if authorship, Chuan C. Chang, is included") must stay.
- What the project does now: `docs/specs/book.md`. Future work: `docs/plans/`.
