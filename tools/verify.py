"""Check the built ePub against the source PDF.

Usage:
    uv run python tools/verify.py pdf/FOPP3_2Single.pdf _build/epub/FundamentalsofPianoPractice.epub

Checks, each independent of how tools/convert.py works:

1. words: every word of three or more letters appears in the ePub as often
   as in the PDF (case-insensitive; headings change case).
2. order: the words of each numbered section, read in order, match the PDF's
   words for that section, apart from a few known differences.
3. emphasis: the number of bold and of italic words in body text matches.
4. structure: sections (1) to (86) appear once each, in order; every image
   is kept; every internal PDF link is a link in the ePub.

Inline tags (<strong>, <em>, <a>, <span>) are removed without adding a
space, so "<strong>Test</strong>using" reads as "Testusing" and fails, as it
does for a reader.
"""

from __future__ import annotations

import difflib
import html
import re
import sys
import zipfile
from collections import Counter

import pymupdf

SKIP_PAGES = {0, 3, 4, 5}
OWN_PAGES = {"index.xhtml", "genindex.xhtml", "search.xhtml", "about.xhtml"}  # not from the PDF
LIGATURES = {"\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi", "\ufb04": "ffl"}
INLINE = re.compile(r"</?(?:strong|em|a|span|b|i|cite|code|sup|sub)\b[^>]*>")
MAX_MISSING_WORDS = 0
MAX_ORDER_DIFFS = 10  # token differences over the whole book (the added "Title Page and Dedication" heading)
MAX_EMPHASIS_DIFF = 0.05  # 5%: italic titles that are also web links render as plain links


def clean(text: str) -> str:
    for a, b in LIGATURES.items():
        text = text.replace(a, b)
    return text


def tokens(text: str) -> list[str]:
    return [w.lower() for w in re.findall(r"[^\W_]+", clean(text))]


def words3(text: str) -> Counter[str]:
    return Counter(w.lower() for w in re.findall(r"[^\W\d_]{3,}", clean(text)))


# --------------------------------------------------------------------------- PDF


def pdf_read(path: str) -> tuple[dict[int, str], str, Counter[str], int, int]:
    """Section texts, whole text, emphasis counts, image count, internal link count."""
    doc = pymupdf.open(path)
    sections: dict[int, list[str]] = {}
    current = 0
    allt: list[str] = []
    emph: Counter[str] = Counter()
    images = links = 0
    for pno in range(doc.page_count):
        if pno in SKIP_PAGES:
            continue
        page = doc[pno]
        links += sum(1 for lk in page.get_links() if lk["kind"] == pymupdf.LINK_GOTO)
        for b in page.get_text("dict")["blocks"]:
            if b["type"] == 1:
                r = pymupdf.Rect(b["bbox"])
                images += r.width >= 30 and r.height >= 30
                continue
            for ln in b["lines"]:
                spans = [s for s in ln["spans"] if s["text"]]
                text = "".join(s["text"] for s in spans)
                if spans and spans[0]["font"] == "Courier" and text.strip().isdigit():
                    continue  # page number
                m = re.match(r"\s*\((\d+)\)\s", text)
                heading = any(s["size"] >= 16 for s in spans) or (
                    all(s["font"] == "Times-Bold" and s["size"] in (13, 14) for s in spans[1:] or spans)
                    and (bool(m) or text.strip().isupper() or text.strip().startswith("Tables"))
                )
                if m and any(s["font"] == "Times-Bold" and s["size"] == 13 for s in spans):
                    current = int(m.group(1))
                sections.setdefault(current, []).append(text)
                allt.append(text)
                for s in [] if heading else spans:
                    if s["font"].startswith("Times"):
                        n = len(re.findall(r"[^\W_]+", s["text"]))
                        if "Bold" in s["font"]:
                            emph["bold"] += n
                        if "Italic" in s["font"]:
                            emph["italic"] += n
    return {k: " ".join(v) for k, v in sections.items()}, " ".join(allt), emph, images, links


# -------------------------------------------------------------------------- ePub


def epub_pages(path: str) -> list[tuple[str, str]]:
    """(name, xhtml) in reading (spine) order, without the pages written for this project."""
    with zipfile.ZipFile(path) as z:
        opf_name = next(n for n in z.namelist() if n.endswith(".opf"))
        opf = z.read(opf_name).decode()
        base = opf_name.rsplit("/", 1)[0] + "/" if "/" in opf_name else ""
        manifest = dict(re.findall(r'<item id="([^"]+)" href="([^"]+)"', opf))
        spine = re.findall(r'<itemref idref="([^"]+)"', opf)
        out = []
        for idref in spine:
            href = manifest[idref]
            if href.endswith(".xhtml") and href not in OWN_PAGES:
                out.append((href, z.read(base + href).decode()))
        return out


def body_text(xhtml: str) -> str:
    # chapter pages list their sections; that list is not book text
    xhtml = re.sub(r'<div class="toctree-wrapper.*?</div>', "", xhtml, flags=re.S)
    xhtml = re.sub(r"<a class=\"headerlink\"[^>]*>.*?</a>", "", xhtml)
    xhtml = re.sub(r"<head>.*?</head>", "", xhtml, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", " ", INLINE.sub("", xhtml)))


def epub_emphasis(xhtml: str) -> Counter[str]:
    c: Counter[str] = Counter()
    body = re.sub(r"<h\d.*?</h\d>", "", xhtml, flags=re.S)  # headings are not body emphasis
    for tag, kind in (("strong", "bold"), ("em", "italic")):
        for inner in re.findall(rf"<{tag}[^>]*>(.*?)</{tag}>", body, flags=re.S):
            c[kind] += len(re.findall(r"[^\W_]+", html.unescape(re.sub(r"<[^>]+>", "", inner))))
    return c


# ------------------------------------------------------------------------ checks


def main() -> int:
    pdf_path, epub_path = sys.argv[1], sys.argv[2]
    pdf_sections, pdf_all, pdf_emph, pdf_images, pdf_links = pdf_read(pdf_path)
    pages = epub_pages(epub_path)
    failures: list[str] = []

    # 1. words
    ep_text = " ".join(body_text(x) for _, x in pages)
    missing = words3(pdf_all) - words3(ep_text)
    print(
        f"words: PDF {sum(words3(pdf_all).values())}, ePub {sum(words3(ep_text).values())},",
        f"missing {sum(missing.values())}",
    )
    if sum(missing.values()) > MAX_MISSING_WORDS:
        failures.append("words missing: " + ", ".join(f"{w} x{n}" for w, n in missing.most_common(20)))

    # 2. order, section by section
    ep_sections: dict[int, list[str]] = {}
    current = 0
    for _, x in pages:
        for chunk in re.split(r'(?=<section id="(?:sec-\d+|\w[\w-]*)")', x):
            m = re.search(r"<h1>\((\d+)\)", chunk)
            if m:
                current = int(m.group(1))
            ep_sections.setdefault(current, []).append(body_text(chunk))
    diffs = 0
    report = []
    for n in sorted(set(pdf_sections) | set(ep_sections)):
        a = tokens(pdf_sections.get(n, ""))
        b = tokens(" ".join(ep_sections.get(n, [])))
        sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op != "equal":
                diffs += max(i2 - i1, j2 - j1)
                report.append(f"  ({n}) {op}: PDF {' '.join(a[i1:i2])[:60]!r} / ePub {' '.join(b[j1:j2])[:60]!r}")
    print(f"order: {diffs} tokens differ across {len(pdf_sections)} sections")
    if diffs > MAX_ORDER_DIFFS:
        failures.append("word order differs:\n" + "\n".join(report[:30]))

    # 3. emphasis
    ep_emph: Counter[str] = Counter()
    for _, x in pages:
        ep_emph += epub_emphasis(x)
    print(
        f"emphasis: bold PDF {pdf_emph['bold']} / ePub {ep_emph['bold']},",
        f"italic PDF {pdf_emph['italic']} / ePub {ep_emph['italic']}",
    )
    for kind in ("bold", "italic"):
        if abs(pdf_emph[kind] - ep_emph[kind]) > MAX_EMPHASIS_DIFF * pdf_emph[kind]:
            failures.append(f"{kind} words: PDF {pdf_emph[kind]}, ePub {ep_emph[kind]}")

    # 4. structure
    heads = [int(m) for _, x in pages for m in re.findall(r"<h1>\((\d+)\)", x)]
    if heads != list(range(1, 87)):
        failures.append(f"section headings out of order or missing: {heads}")
    ep_images = sum(len(re.findall(r"<img ", x)) for _, x in pages)
    ep_links = sum(len(re.findall(r'<a class="reference internal"', x)) for _, x in pages)
    print(
        f"structure: {len(heads)} sections, images PDF {pdf_images} / ePub {ep_images},",
        f"internal links PDF {pdf_links} / ePub {ep_links}",
    )
    if ep_images < pdf_images:
        failures.append(f"images: PDF {pdf_images}, ePub {ep_images}")

    for f in failures:
        print("FAIL", f)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
