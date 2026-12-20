# Prior art: a deterministic, checked PDF → EPUB/HTML book converter

Checked 2026-12-20. Question: should `tools/convert.py` + `tools/verify.py` be generalized into a
tool that turns any text-based book PDF into EPUB/HTML/PDF, driven by a per-book config, and checks
the result against the PDF?

The idea, as features:
1. turn a born-digital book PDF into structured markup (chapters, sections, emphasis, images,
   internal links) using per-book rules about fonts and layout;
2. build EPUB, a website and a PDF from that markup, the same way every time;
3. check the output against the PDF (every word present, word order, bold/italic counts, headings,
   images, links) and fail the build when it falls short;
4. offer that check on its own, for any PDF→EPUB conversion made by any tool.

## Scope searched

| Channel | Phrasings | Result |
|---|---|---|
| Exa, `github` category | "PDF to EPUB converter that preserves book structure using font size rules"; "verify EPUB conversion against source PDF text fidelity check"; "pdf to markdown book conversion with heading detection by font size config"; "deterministic pdf to epub pipeline with quality check" | ~25 repos |
| Exa, general | "convert a PDF book to a well-structured EPUB and check nothing was lost"; "comparing PDF text extraction accuracy against ground truth"; "PDF to EPUB conversion quality evaluation"; "Calibre PDF to EPUB heading detection alternative" | ~25 pages |
| GitHub (`gh search repos`) | "pdf to epub" (by stars and by updated); "pdf epub verify"; "pdf book structure extraction font" | 24 repos; the last two phrasings found nothing |
| Hacker News | "pdf to epub", "pdf epub conversion", "convert pdf ebook reflow", since 2022 | 2 relevant threads (37468080, 50966730) |
| Reddit | r/ebooks, r/Calibre, r/kindle, r/datahoarder, r/LocalLLaMA; "pdf to epub", "convert pdf epub", "pdf epub conversion" | Finished late, after the archive timed out repeatedly. Three of the 15 searches got no data: r/ebooks and r/Calibre "pdf to epub", r/datahoarder "convert pdf epub". Two maker threads are relevant (below). |
| PyPI | `pdf2epub3` | 1.1.0, 2026-12-17 |

## Found

Figures are from the GitHub API on 2026-12-20. "Read" means I read the README or code; "seen" means
a search snippet only.

### Closest matches

- **dashersw/pagefree**: https://github.com/dashersw/pagefree. MIT, **2 stars**, 3 commits, created
  2026-12-01, last commit 2026-12-04 (`b8c5482`), no releases, one author. **Read** (README,
  `references/config.md`, `examples/sample/sample.yaml`, verify code in `scripts/pagefree.py`).
  Almost exactly our design: a per-book YAML config with style rules by font regex and size range
  mapped to roles, margins, skipped pages, figure bands, columns and fixed metadata for reproducible
  output. A `survey` command drafts the config; `verify` diffs every word in reading order and runs
  epubcheck; `diff old.epub new.epub` groups regressions (text, block kinds, split/merged
  paragraphs, emphasis changes); `render` makes contact sheets of e-reader pages. It is a Claude Code
  skill that writes and tunes the config, but the engine runs on its own.
  Lacks: website and PDF outputs, Sphinx/rST source, internal-link resolution, per-section order
  checks. Its `verify` reads only its own EPUB layout (`OEBPS/content.opf`, its CSS classes) and
  needs its config, so it is not a checker for any EPUB.
- **shivanshuag/vermicell-epub**: https://github.com/shivanshuag/vermicell-epub. Apache-2.0,
  **37 stars**, created 2026-12-05, pushed 2026-12-20, one contributor, no releases. **Read** (blog
  post); **seen** (README). A rule-based, deterministic converter that runs in the browser. Every
  behaviour is a numbered rule in `rules.md`, with its reason and tests. It is graded automatically
  for lost words ("the median paper keeps 99.8% of its words"). It is automatic: there is no per-book
  config.
- **girisandeep/pdf2epub** (PyPI `pdf2epub3`): https://github.com/girisandeep/pdf2epub. AGPL-3.0,
  2 stars, 303 commits by one author, created 2026-11-24, last release 1.1.0 on 2026-12-17.
  **Read** (README). Automatic, heuristic PyMuPDF pipeline with an optional Docling layout model.
  Outputs EPUB or a single HTML file. `tests/accuracy.py pdf epub` reports word recall and precision
  against the PDF text layer, without order or emphasis checks.

### Established tools (pass the adoption bar)

- **calibre**: https://github.com/kovidgoyal/calibre. GPL-3.0, 26,808 stars, pushed 2026-12-20.
  **Seen** (`ebooks/pdf/reflow.py`; manual). Its PDF input finds headings with one global rule (a
  font 1.1× the body size). It has no per-book rules and no fidelity check.
- **ePubLift**: https://github.com/ePubLift/epublift. AGPL-3.0, 111 stars, release cli-v7.7.0 on
  2026-12-20. **Read** (README, `docs/pdf-import.md`). Repairs, validates and upgrades EPUBs. Its
  PDF `import` is marked "experimental" and is automatic (title, cover, text layer or OCR). It has no
  per-book config and no word-level check against the PDF.
- **Docling** (72,225 stars, MIT), **Marker** (41,308 stars, Apache-2.0), **MinerU** (85,471
  stars): **seen** only. Layout models that turn PDFs into Markdown/JSON. They don't give the same
  output every time on any machine, and they don't check output against the PDF. pdf2epub3 uses
  Docling's labels while taking all text from the PDF itself.

### Small or abandoned, for ideas

- **koreyba/Claude-Skill-pdf-to-epub** (MIT, 41 stars, last commit 2026-02-04): JSON per-book config
  (`page_ranges.skip`, `heading_detection.font_size_threshold`) plus a heading score classifier.
  **Seen**.
- **sroberts/decant**, **daltsubnet/pdf2epub**, **lingkarnarasi/pdf2epub**,
  **TechnoRiver/pdf2epub**, **danielkoryat/pdf2epub**, **ciriguaya/pdf2epub**, **Han8931/unbind**
  (0–2 stars each): heading detection by font size or PDF bookmarks. lingkarnarasi counts on how
  many distinct pages a bold size recurs to filter out title-page noise. danielkoryat has a review
  step in a web UI. **Seen**.
- **bennettftomlin/codicology** (2 stars): an OCR pipeline. Its README notes that every content
  loss "looked fine in the log and showed up in `verify`". **Seen**.
- **JunjoSick/bookforge** (19 stars): EPUB translation; not relevant beyond its pinned-corpus
  regression idea. **Read**.

### Deep dive: pagefree (`scripts/pagefree.py`, 4,064 lines, commit `b8c5482`)

How it works:
- `survey` measures fonts and sizes and writes a commented draft config, listing sample lines for
  each style rule.
- Style rules are tried in order and the first match wins: `font` regex, `min_size`/`max_size`,
  optional `text` regex and `pages`, then a role. Layout bands drop running heads and folios.
- `verify` (`norm_words`, `epub_text`, `align`) aligns word streams with `difflib` in 3,000-word
  windows so long books stay linear. Footnotes and pull quotes are checked as separate streams, and
  the printed contents page is checked to have every entry appear as a heading.
- `diff` compares two builds by block kind, as a regression check after any config change.

Compared with ours:

| | ours | pagefree |
|---|---|---|
| Structure rules | hard-coded in `convert.py` for this book | per-book YAML, drafted by `survey` |
| Outputs | Sphinx source → HTML site, EPUB, PDF | EPUB only |
| Internal links | resolved to sections or paragraphs (447/449) | not handled |
| Word check | whole book, plus per-section order (difflib) | whole book in reading order, windowed |
| Emphasis check | bold and italic counts | changes reported only by `diff` between builds |
| Footnotes, tables, columns | none needed for this book | supported |
| Visual check | screenshots, done by hand | `render` contact sheets |

Failure modes it names: tables flattened, headings glued to paragraphs, merged list items. Its
skill text treats a word check as necessary but not enough: "verify proves the words are there, but
only looking shows wrong structure".

### Reddit (read 2026-12-20)

- r/kindle 1viv0bs, "Made a PDF to EPUB converter that actually handles scanned books (free, no
  account)", score 466, 99 comments: a hosted, free tool. **Read** (top comments).
  - Users tried it on textbooks and reported mangled math and broken images.
  - Commenters asked where the code was, though the site said it was open source.
  - Several called it LLM-built without disclosure, and one asked whether Calibre already does this.
  - Lessons: demand is real, and trust (open code, privacy) matters to users as much as quality.
- r/kindle 1rnfjic, "PDF to Epub Converter (i made one)", score 320, 112 comments: freepub.app.
  **Read** (top comments). It renders each page to an image and packs them as a fixed-layout EPUB.
  There is no reflow, and users were happy for scans. A different approach from ours: it keeps the
  page's look but loses resizable text.

## Verdict

1. **Has it been built?** Yes, in December 2026, more than once. pagefree is nearly our design: a
   per-book config, deterministic output and an every-word check. vermicell-epub and pdf2epub3 are
   automatic, rule-based converters with word-loss grading. None makes Sphinx source or a website
   plus PDF, and none checks any EPUB against its PDF independently of its own converter.
2. **Adopt entirely or in part?** Nothing meets the adoption bar for this job. The candidates that
   do the job are 2–37 stars, one author, weeks old and without releases. The established tools
   (calibre, ePubLift, Docling, Marker, MinerU) don't do the job: no per-book rules, no fidelity
   check, and with the layout models, no identical output across runs.
3. **Ideas to borrow:**
   - pagefree's config schema: style rules of font regex + size range + text regex + pages → role,
     tried in order, first match wins, with layout bands for running heads.
   - pagefree's `survey` command, which drafts the config with sample lines for each rule.
   - Windowed difflib alignment, so the check scales to long books.
   - A build-to-build `diff` by block kind, to catch regressions after a rule change.
   - Rendered contact sheets for the visual check, which words alone can't do.
   - vermicell's numbered rules with reasons and tests.
   - pdf2epub3's precision measure (extra words) alongside recall.
   - What didn't work for others: one global font-size threshold (calibre, most small tools)
     misclassifies headings across books. Vermicell found that each rule needs a list of exceptions
     that keeps growing, and that fixing one kind of document quietly breaks another, so a regression
     corpus is required.

**Summary: Borrow parts.** If we generalize, build our own tool and take pagefree's config schema,
`survey` and build `diff` as ideas, rewritten in our code. Stop conditions:
- pagefree, vermicell-epub and pdf2epub3 fail the adoption bar (2–37 stars, one author, weeks old,
  no releases).
- pagefree would also need a fork to emit Sphinx source and resolve links.
- calibre, ePubLift and Docling/Marker/MinerU would carry the plan's purpose themselves: their
  automatic structure finding is what we would replace with per-book rules and a check.

What we take on by building: the config format, `survey`, tests on a second book with a different
layout, and maintaining the heuristics.

### Narrowed to PDF → EPUB only (Joe, 2026-12-20)

Joe is looking for PDF → EPUB now, not the website. Two uses:
- **for himself:** it can be full-featured;
- **for others:** as simple as possible, just PDF → EPUB.

That shifts the comparison:
- **pagefree** is exactly that scope: one Python file with `survey`, `build`, `verify` and
  `render`, plus a Claude skill that writes the config. It is the nearest thing to a "for others"
  tool, but it fails the bar (2 stars, 4 days of commits, one author).
- **For others,** a per-book config is not simple. The simple tools are automatic:
  - pdf2epub3: `pip install`, then `pdf2epub book.pdf -o book.epub`;
  - ePubLift: a web page or a binary, but its PDF import is experimental;
  - vermicell-epub: runs in the browser.
  None of them proves its result against the PDF for the user.
- **A gap none fills:** automatic conversion by default, a per-book config only when the automatic
  result fails the check, and the check report shown to the user.

The verdict stays **Borrow parts**. Before building, a cheap step would answer the open question:
run pagefree, pdf2epub3 and calibre on this book's PDF and score each EPUB with our `verify.py`.
If one scores as well as our converter, point others to it and keep ours for our own use.

### Head-to-head on this book (2026-12-20)

Each tool ran with its defaults on `pdf/FOPP3_2Single.pdf`:
- calibre 9.21.0, `ebook-convert`;
- pdf2epub3 1.1.0;
- pagefree `b8c5482`, using the config its `survey` drafted, untuned (its Claude skill would tune it).

They were scored with a tool-neutral scorer (`~/workspace/pdf-epub-compare/score.py`). It reads any
EPUB by its spine and takes bold and italic from tags or CSS.

| | ours | calibre | pdf2epub3 | pagefree |
|---|---|---|---|---|
| Words kept (of 114,948) | 100% (0 missing) | 99.99% (7) | 99.99% (14) | 100% (4) |
| 5-word sequences kept | 100% | 99.92% | 99.33% | 99.98% |
| Sections (86) as headings | 86, in order | 0 | 86, in order | 86, in order |
| Sections in the e-reader's contents | 86 | 0 | 78 | 0 (one level only) |
| Images (12) | 12 | 14 | 14 | 10 |
| Internal links | 463, all resolve | 603, 600 resolve | none | 269, all resolve |
| Paragraphs under 8 words | 6.6% | 13.6% | 3.6% | 3.2% |

All five known paragraph starts in section (2) begin a paragraph in every EPUB.

Reading:
- On a clean, born-digital PDF like this one, keeping the text is solved: every tool keeps
  essentially every word, in order.
- The tools differ in structure. calibre gives a flat book with no headings and no contents
  entries. pdf2epub3 finds the headings but drops all internal links and 8 contents entries.
  pagefree untuned finds the headings, but its contents lists only the top level and it loses
  2 images.
- None of them tells the user any of this; we found it only with our own scorer.

This is one book, so it is weak evidence. A decision to build should first score these tools on
5–10 PDFs of different kinds: two-column, footnotes, tables, scanned with a text layer.

## Still unknown

- **Reddit:** three of the 15 searches got no data, after the archive timed out.
- **pagefree in practice:** not run on our PDF. Its result on this book is unknown.
- **The standalone checker:** whether a generic "any EPUB vs its PDF" checker exists outside
  GitHub. None turned up in these searches.
