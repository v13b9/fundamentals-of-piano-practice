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
- **Outputs:** HTML (Read the Docs theme), ePub (cover, ISBN 9781523287222,
  toc depth 3), PDF via LaTeX on Read the Docs.
- **Fidelity check** (`tools/verify.py`): every word of 3+ letters in the PDF
  must appear in the ePub as often as in the PDF, with at most 10 misses.
  Known misses: two words split by bold inside the word ("Y**oungsters**",
  "CG**G**"), which render correctly.
