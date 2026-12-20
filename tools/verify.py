"""Check that the built ePub holds all of the PDF's text.

Usage:
    uv run python tools/verify.py pdf/FOPP3_2Single.pdf _build/epub/FundamentalsofPianoPractice.epub

Counts every word of three or more letters in the PDF (skipping the cover
and the printed contents pages) and in the ePub, and fails if more than a
handful are missing. Headings change case in the conversion ("CHAPTER ONE"
becomes "Chapter One"), so words are compared case-insensitively.
"""

from __future__ import annotations

import html
import re
import sys
import zipfile
from collections import Counter

import pymupdf

SKIP_PAGES = {0, 3, 4, 5}
ALLOWED_MISSING = 10
OWN_PAGES = {"index.xhtml", "genindex.xhtml", "search.xhtml", "about.xhtml"}  # not from the PDF


def count_words(text: str) -> Counter[str]:
    for a, b in {"\ufb01": "fi", "\ufb02": "fl", "\ufb00": "ff", "\ufb03": "ffi", "\ufb04": "ffl"}.items():
        text = text.replace(a, b)
    return Counter(w.lower() for w in re.findall(r"[^\W\d_]{3,}", text))


def main() -> int:
    pdf_path, epub_path = sys.argv[1], sys.argv[2]
    doc = pymupdf.open(pdf_path)
    pdf_words = count_words(" ".join(doc[i].get_text() for i in range(doc.page_count) if i not in SKIP_PAGES))
    with zipfile.ZipFile(epub_path) as z:
        pages = [z.read(n).decode() for n in z.namelist() if n.endswith(".xhtml") and n not in OWN_PAGES]
    epub_words = count_words(html.unescape(re.sub(r"<[^>]+>", " ", " ".join(pages))))
    missing = pdf_words - epub_words
    total = sum(missing.values())
    print(f"PDF words: {sum(pdf_words.values())}, ePub words: {sum(epub_words.values())}, missing: {total}")
    if missing:
        print("missing:", ", ".join(f"{w} x{n}" for w, n in missing.most_common(20)))
    return 1 if total > ALLOWED_MISSING else 0


if __name__ == "__main__":
    sys.exit(main())
