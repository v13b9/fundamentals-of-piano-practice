# Book build

- **Source:** `pdf/FOPP3_2Single.pdf`, the 3rd edition (July 28, 2016) from
  pianopractice.org, single-page layout, 266 pages. SHA-256
  `f6ff10851972266d44cc48f21e231b6d322c881df893855aa2b58e1adb42e59a`.
- **Conversion** (`tools/convert.py`): Times-Bold 18 lines are chapter titles;
  `(n)` followed by Times-Bold 13 is numbered section n (1-86); a whole line
  of bold capitals or "Tables ..." is a rubric. An indented first line, a
  gap, or a short previous line starts a paragraph; a paragraph carries over
  a page break unless the next page starts indented. Bold and italic spans
  keep their emphasis. The cover and the printed contents pages (PDF pages
  0, 3-5) are skipped; the cover is rendered as the ePub cover image.
- **Links:** each internal PDF link becomes a `:ref:`. Its target is the
  section whose number is in the link text, else a section or chapter whose
  title matches, else a reference/book-review entry on the target page whose
  bold lead matches, else the only section starting on that page, else the
  first paragraph of that page. Web links stay links.
- **Layout:** one file per section, `chapterN/NN-slug.rst`; sections 51-58
  sit under `chapter1/examples/`; sections 82-86 (References, Book Reviews,
  Beyer, About the Author, Back Cover) are top-level files.
- **Outputs:** HTML (Read the Docs theme), ePub (cover, identifier `fundamentals-of-piano-practice-3e`,
  toc depth 3), PDF via LaTeX on Read the Docs.
- **Abbreviations** become a Sphinx glossary, one entry per "XX = ..." item.
- **Images** keep their width relative to the PDF's text width.
- **Fidelity check** (`tools/verify.py`, run by `scripts/check`): no PDF
  word of 3+ letters missing from the ePub; per-section word order matches
  (at most 10 tokens differ, the added "Title Page and Dedication" heading);
  bold and italic word counts within 5% (italic titles that are also web
  links render as plain links); sections (1)-(86) in order; all 12 images.
  Inline tags join their neighbours, so a lost space after bold text fails.
- **CI** (`.github/workflows/`): `checks.yml` runs `scripts/check` and
  epubcheck 5.4.0 on every PR and push to main; `pages.yml` publishes the
  HTML to GitHub Pages from main; `release.yml` attaches the ePub and the
  XeLaTeX PDF to a GitHub release for each `v*` tag.
