"""Generate the Sphinx source tree from the official 3rd-edition PDF.

Usage:
    uv run python tools/convert.py FOPP3_2Single.pdf source

The PDF is Chuan C. Chang's own free download (pianopractice.org,
"FOPP3_2Single.pdf", July 2016). The script reads its fonts and layout:
Times-Bold 18 marks chapters, "(n)" + Times-Bold 13 marks the 86 numbered
sections, an indented first line starts a paragraph. Every internal link
in the PDF becomes a Sphinx cross-reference, and every web link stays a
link.
"""

from __future__ import annotations

import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf

LIGATURES = {
    "\ufb00": "ff",
    "\ufb01": "fi",
    "\ufb02": "fl",
    "\ufb03": "ffi",
    "\ufb04": "ffl",
    "\u00a0": " ",
    "\uffeb": "\u2192",  # halfwidth arrow, missing from most fonts
}
TEXT_WIDTH = 456  # points between the PDF's left (79) and right (535) margins
SKIP_PAGES = {0, 3, 4, 5}  # cover (rendered as an image) and the printed contents
BACK_MATTER = {
    82: "references",
    83: "book-reviews",
    84: "beyer",
    85: "about-the-author",
    86: "back-cover",
}
CHAPTER_WORDS = {"One": 1, "Two": 2, "Three": 3}

Link = tuple[str, int | str] | None  # ("page", int) or ("uri", str)


def clean(text: str) -> str:
    for a, b in LIGATURES.items():
        text = text.replace(a, b)
    return unicodedata.normalize("NFC", text)


def titlecase(text: str) -> str:
    """'EXAMPLES OF APPLICATIONS' -> 'Examples of Applications'; mixed case is kept."""
    if not text.isupper():
        return text
    small = {"a", "an", "and", "of", "the", "to", "in", "on", "for"}
    out = [w.lower() if i and w.lower() in small else w.capitalize() for i, w in enumerate(text.split())]
    return " ".join(out)


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48].strip("-")


def words(text: str) -> str:
    text = unicodedata.normalize("NFKD", clean(text)).encode("ascii", "ignore").decode()
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


@dataclass
class Event:
    kind: str  # chapter | section | sub | para | image
    page: int
    y: float
    title: str = ""
    number: int = 0
    runs: list[tuple[str, str, Link]] = field(default_factory=list)
    image: str = ""
    width: int = 100  # percent of the text width, as in the PDF
    label: str = ""


# ---------------------------------------------------------------------------
# 1. Read the PDF into a flat list of events


def span_style(span: dict) -> str:
    font = span["font"]
    return ("b" if "Bold" in font else "") + ("i" if "Italic" in font else "")


def span_link(span: dict, links: list[tuple[pymupdf.Rect, Link]]) -> Link:
    r = pymupdf.Rect(span["bbox"])
    area = max(r.get_area(), 1.0)
    for rect, link in links:
        if (r & rect).get_area() >= 0.5 * area:
            return link
    return None


def read_events(doc: pymupdf.Document, img_dir: Path) -> list[Event]:
    events: list[Event] = []
    para: Event | None = None
    pending_chapter = ""
    img_count = 0

    def flush() -> None:
        nonlocal para
        if para and "".join(t for t, _, _ in para.runs).strip():
            events.append(para)
        para = None

    for pno in range(doc.page_count):
        if pno in SKIP_PAGES:
            continue
        page = doc[pno]
        links: list[tuple[pymupdf.Rect, Link]] = []
        for lk in page.get_links():
            if lk["kind"] == pymupdf.LINK_GOTO:
                links.append((pymupdf.Rect(lk["from"]), ("page", lk["page"])))
            elif lk["kind"] == pymupdf.LINK_URI:
                links.append((pymupdf.Rect(lk["from"]), ("uri", lk["uri"])))
        items = []
        for b in page.get_text("dict")["blocks"]:
            if b["type"] == 1:
                items.append((b["bbox"][1], "img", b["bbox"]))
            else:
                items.extend((ln["bbox"][1], "line", ln) for ln in b["lines"])
        items.sort(key=lambda it: it[0])
        # lines on one baseline (top within 3pt) are read left to right
        snapped, base = [], -100.0
        for it in items:
            if abs(it[0] - base) >= 3:
                base = it[0]
            x = it[2][0] if it[1] == "img" else it[2]["bbox"][0]
            snapped.append(((base, x), it))
        items = [it for _, it in sorted(snapped, key=lambda p: p[0])]

        first_on_page = True
        prev_bottom: float | None = None
        prev_right = 600.0
        prev_top = -100.0
        for _, kind, obj in items:
            if kind == "img":
                rect = pymupdf.Rect(obj)
                if rect.width < 30 or rect.height < 30:
                    continue
                flush()
                img_count += 1
                name = f"p{pno:03d}-{img_count}.png"
                page.get_pixmap(clip=rect, dpi=200).save(img_dir / name)
                events.append(
                    Event("image", pno, rect.y0, image=name, width=min(100, round(rect.width / TEXT_WIDTH * 100)))
                )
                prev_bottom = rect.y1
                continue

            spans = [s for s in obj["spans"] if s["text"]]
            if not spans:
                continue
            text = clean("".join(s["text"] for s in spans)).strip()
            s0 = spans[0]
            x0, top, x1, bottom = obj["bbox"]
            if s0["font"] == "Courier" and text.isdigit():
                continue  # page number

            # chapter titles (Times 16-18)
            if s0["size"] >= 16 and s0["font"].startswith("Times"):
                flush()
                if text.startswith("CHAPTER "):
                    pending_chapter = text.split()[1].title()
                elif pending_chapter:
                    num = CHAPTER_WORDS[pending_chapter]
                    events.append(Event("chapter", pno, top, f"Chapter {pending_chapter}: {text}", num))
                    pending_chapter = ""
                elif text == "Beyer":  # page title inside section (84)
                    events.append(Event("sub", pno, top, text))
                else:
                    events.append(Event("chapter", pno, top, titlecase(text)))
                prev_bottom = bottom
                continue

            # numbered section headings: "(n)" then Times-Bold 13
            m = re.fullmatch(r"\((\d+)\)\s*", clean(s0["text"]))
            whole = re.fullmatch(r"\((\d+)\)\s+(.+)", text)
            if m and len(spans) > 1 and spans[1]["font"] == "Times-Bold" and spans[1]["size"] == 13:
                title = clean("".join(s["text"] for s in spans[1:])).strip()
            elif whole and all(s["font"] == "Times-Bold" and s["size"] == 13 for s in spans):
                m, title = whole, whole.group(2)
            else:
                m = None
            if m:
                flush()
                events.append(Event("section", pno, top, title, int(m.group(1))))
                prev_bottom = bottom
                continue

            # unnumbered headings: whole line bold 13/14 in capitals, or "Tables ..."
            if all(s["font"] == "Times-Bold" and s["size"] in (13, 14) for s in spans) and (
                text.isupper() or text.startswith("Tables")
            ):
                flush()
                events.append(Event("sub", pno, top, titlecase(text)))
                prev_bottom = bottom
                continue

            # body text
            indented = x0 >= 95
            gap = top - prev_bottom if prev_bottom is not None else 0
            if para is None:
                new = True
            elif abs(top - prev_top) < 3:
                new = False  # a second text line on the same baseline
            elif first_on_page:
                new = indented  # a paragraph carries over the page break
            else:
                new = indented or gap > 8 or prev_right < 430
            if new or para is None:
                flush()
                para = cur = Event("para", pno, top)
            else:
                cur = para
                last = cur.runs[-1][0] if cur.runs else ""
                if not (re.search(r"[A-Za-z]-$", last) and not last.endswith("--")) and not last.endswith(" "):
                    cur.runs.append((" ", "", cur.runs[-1][2] if cur.runs else None))
            for s in spans:
                t = clean(s["text"])
                if s["size"] <= 9.5 and s["font"].startswith("Times") and cur.runs:
                    prev = cur.runs[-1]
                    cur.runs[-1] = (prev[0].rstrip(), prev[1], prev[2])  # 3rd, 4th
                cur.runs.append((t, span_style(s), span_link(s, links)))
            prev_bottom, prev_right, prev_top = bottom, x1, top
            first_on_page = False
    flush()
    return events


# ---------------------------------------------------------------------------
# 2. Resolve internal links to labels


def resolve_links(events: list[Event]) -> dict[tuple[str, int], str]:
    sections = {e.number: e for e in events if e.kind == "section"}
    for e in sections.values():
        e.label = f"sec-{e.number}"
    chapters = [e for e in events if e.kind == "chapter"]
    for e in chapters:
        e.label = f"ch-{slugify(e.title)}"

    def page_anchor(page: int) -> Event:
        best = events[0]
        for e in events:
            if e.page > page:
                break
            best = e
            if e.page == page:
                break
        return best

    def label_for(e: Event) -> str:
        if not e.label:
            e.label = f"p{e.page}-{events.index(e)}"
        return e.label

    resolved: dict[tuple[str, int], str] = {}

    def resolve(text: str, page: int) -> str:
        key = (text, page)
        if key in resolved:
            return resolved[key]
        m = re.search(r"\((\d+)\)", text)
        w = words(text)
        target: Event | None = None
        if m and int(m.group(1)) in sections:
            target = sections[int(m.group(1))]
        if target is None and len(w) >= 4:
            for e in list(sections.values()) + chapters:
                tw = words(e.title)
                if abs(e.page - page) <= 1 and (tw.startswith(w) or w.startswith(tw)):
                    target = e
                    break
        if target is None and len(w) >= 3:
            for e in events:
                if e.kind == "para" and e.page in (page, page + 1):
                    lead = words("".join(t for t, st, _ in e.runs[:3] if "b" in st))
                    if lead and (lead.startswith(w) or w.startswith(lead)):
                        target = e
                        break
        if target is None and w:
            first = w.split()[0]
            for e in events:
                if e.kind == "para" and e.page in (page, page + 1):
                    lead = words("".join(t for t, st, _ in e.runs[:3] if "b" in st))
                    if lead and lead.split()[0] == first:
                        target = e
                        break
        if target is None:
            on_page = [e for e in sections.values() if e.page == page]
            if len(on_page) == 1:
                target = on_page[0]
        if target is None:
            target = page_anchor(page)
        resolved[key] = label_for(target)
        return resolved[key]

    for e in events:
        if e.kind != "para":
            continue
        for t, _, link in merge_runs(e.runs):
            if link and link[0] == "page":
                resolve(t, int(link[1]))
    return resolved


# ---------------------------------------------------------------------------
# 3. reStructuredText rendering

RST_SPECIAL = re.compile(r"([\\*`|_])")
URL = re.compile(r"https?://[A-Za-z0-9][^\s\]\)]*[^\s\]\).,;:]")  # needs a host


def esc(text: str) -> str:
    return RST_SPECIAL.sub(r"\\\1", text)


def esc_with_urls(text: str) -> str:
    # the PDF has "http:// www.vocalist.org.uk/..."; a bare "http://" would become a broken link
    text = re.sub(r"(https?://) (?=[A-Za-z0-9])", r"\1", text)
    out, pos = [], 0
    for m in URL.finditer(text):
        out.append(esc(text[pos : m.start()]))
        out.append(f"\\ `{m.group(0).replace('`', '')} <{m.group(0)}>`__\\ ")
        pos = m.end()
    out.append(esc(text[pos:]))
    return "".join(out)


def merge_runs(runs: list[tuple[str, str, Link]]) -> list[tuple[str, str, Link]]:
    merged: list[tuple[str, str, Link]] = []
    for t, st, link in runs:
        if merged and ((merged[-1][1], merged[-1][2]) == (st, link) or (not t.strip() and merged[-1][2] == link)):
            merged[-1] = (merged[-1][0] + t, merged[-1][1], merged[-1][2])
        else:
            merged.append((t, st, link))
    return merged


def ref_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).replace("`", "'").replace("<", "(").replace(">", ")")


def render_para(e: Event, resolved: dict[tuple[str, int], str]) -> str:
    parts = []
    for t, st, link in merge_runs(e.runs):
        if not t.strip():
            parts.append(t)
            continue
        lead = t[: len(t) - len(t.lstrip())]
        trail = t[len(t.rstrip()) :]
        core = t.strip()
        # keep brackets around a link outside it
        while core[:1] in "[" and len(core) > 1 and link:
            lead, core = lead + core[0], core[1:].lstrip()
        while core[-1:] in "],;." and len(core) > 1 and link and link[0] == "page":
            trail, core = core[-1] + trail, core[:-1].rstrip()
        if link and link[0] == "page":
            label = resolved[(t, int(link[1]))]
            parts.append(f"{esc(lead)}\\ :ref:`{ref_text(core)} <{label}>`\\ {esc(trail)}")
        elif link and link[0] == "uri" and re.match(r"(https?://[A-Za-z0-9]|mailto:\S)", str(link[1])):
            parts.append(f"{lead}\\ `{ref_text(core)} <{link[1]}>`__\\ {trail}")
        elif st:
            mark = "*" if st == "i" else "**"
            parts.append(f"{lead}\\ {mark}{esc(core)}{mark}\\ {trail}")
        else:
            parts.append(esc_with_urls(t))
    s = "".join(parts)
    # "\ " (an escaped space, which renders as nothing) is only needed where
    # inline markup touches a non-space character; next to a real space it
    # would swallow that space when spaces are collapsed below.
    s = re.sub(r"(?<!\\)\\ (?=\s)", "", s)
    s = re.sub(r"(?<=\s)\\ ", "", s)
    s = re.sub(r"[ \t]+", " ", s).strip()
    s = re.sub(r"^(\\ )+", "", s)
    s = re.sub(r"(\\ )+$", "", s)
    # text that would otherwise parse as a list, directive or section marker
    if re.match(r"(\(?[0-9A-Za-z#]{1,8}[.)]\s|:(?!ref:`)\w|[-+*•]\s|\.\.\s|[=\-~^#*]{4,}$)", s):
        s = "\\" + s
    return s


def heading(title: str, char: str, over: bool = False) -> list[str]:
    t = esc(title)
    bar = char * len(t)
    return ([bar] if over else []) + [t, bar, ""]


# ---------------------------------------------------------------------------
# 4. Lay the events out as a Sphinx source tree


@dataclass
class Doc:
    path: str
    lines: list[str] = field(default_factory=list)
    children: list[tuple[str, str]] = field(default_factory=list)  # (caption, path)


def build_tree(events: list[Event], resolved: dict[tuple[str, int], str]) -> dict[str, Doc]:
    docs: dict[str, Doc] = {}
    root_children: list[str] = []

    def new_doc(path: str, title: str, label: str, parent: Doc | None, caption: str = "") -> Doc:
        d = Doc(path)
        if label:
            d.lines += [f".. _{label}:", ""]
        d.lines += heading(title, "=")
        docs[path] = d
        if parent is None:
            root_children.append(path)
        else:
            parent.children.append((caption, path))
        return d

    current = new_doc("front-matter", "Title Page and Dedication", "", None)
    chapter: Doc | None = None
    group: Doc | None = None
    for e in events:
        if e.kind == "chapter":
            if e.number:
                chapter = new_doc(f"chapter{e.number}/index", e.title, e.label, None)
                current, group = chapter, None
            else:
                chapter = group = None
                current = new_doc(slugify(e.title), e.title, e.label, None)
        elif e.kind == "section":
            title = f"({e.number}) {e.title}"
            if e.number in BACK_MATTER:
                chapter = group = None
                current = new_doc(BACK_MATTER[e.number], title, e.label, None)
            else:
                parent = group or chapter
                assert parent is not None, e.title
                folder = parent.path.rsplit("/", 1)[0]
                current = new_doc(f"{folder}/{e.number:02d}-{slugify(e.title)}", title, e.label, parent)
        elif e.kind == "sub" and e.title.startswith("Examples") and chapter is not None:
            folder = chapter.path.rsplit("/", 1)[0]
            group = new_doc(f"{folder}/examples/index", e.title, f"ch-{slugify(e.title)}", chapter, caption="")
            current = group
        elif e.kind == "sub":
            current.lines += [f".. rubric:: {esc(e.title)}", ""]
        elif e.kind == "image":
            if e.label:
                current.lines += [f".. _{e.label}:", ""]
            current.lines += [f".. image:: /_static/img/{e.image}", f"   :width: {e.width}%", "   :alt: Figure", ""]
        elif e.kind == "para":
            if e.label:
                current.lines += [f".. _{e.label}:", ""]
            text = render_para(e, resolved)
            if current.path == "abbreviations" and re.match(r"[A-Z][A-Z-]* = ", text):
                # "AP = Absolute Pitch, (17) ..." lines become glossary entries;
                # some PDF lines hold two entries
                if ".. glossary::" not in current.lines:
                    current.lines += [".. glossary::", ""]
                for entry in re.split(r"\s+(?=[A-Z][A-Z-]* = )", text):
                    term, definition = entry.split(" = ", 1)
                    current.lines += [f"   {term}", f"      {definition.strip()}", ""]
            else:
                current.lines += [text, ""]
    docs["__root__"] = Doc("index", children=[("", p) for p in root_children])
    return docs


def toctree(children: list[tuple[str, str]], base: str, maxdepth: int) -> list[str]:
    rel = [c[len(base) :] if c.startswith(base) else c for _, c in children]
    return ["", ".. toctree::", f"   :maxdepth: {maxdepth}", ""] + [f"   {r}" for r in rel] + [""]


def main() -> None:
    pdf, out = Path(sys.argv[1]), Path(sys.argv[2])
    img_dir = out / "_static" / "img"
    img_dir.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(pdf)
    doc[0].get_pixmap(dpi=150).save(img_dir / "cover.png")

    events = read_events(doc, img_dir)
    resolved = resolve_links(events)
    docs = build_tree(events, resolved)

    docs.pop("__root__")  # index.rst is hand-written
    for d in docs.values():
        base = d.path.rsplit("/", 1)[0] + "/" if "/" in d.path else ""
        lines = d.lines + (toctree(d.children, base, 1) if d.children else [])
        path = out / f"{d.path}.rst"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines).rstrip() + "\n")

    n_sections = sum(e.kind == "section" for e in events)
    n_links = sum(1 for e in events if e.kind == "para" for _, _, lk in merge_runs(e.runs) if lk)
    print(f"{len(docs)} files, {n_sections} sections, {n_links} links, {len(resolved)} internal targets")


if __name__ == "__main__":
    main()
