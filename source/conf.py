"""Sphinx configuration for the 3rd edition of Fundamentals of Piano Practice."""

project = "Fundamentals of Piano Practice"
author = "Chuan C. Chang"
copyright = "2016, Chuan C. Chang. Copy permitted if authorship, Chuan C. Chang, is included"
version = "Third Edition"
release = "Third Edition"
language = "en"

root_doc = "index"
exclude_patterns = ["_build"]
templates_path = []

html_theme = "sphinx_rtd_theme"
html_title = "Fundamentals of Piano Practice, 3rd edition"
html_short_title = "Piano Practice"
html_logo = "_static/img/cover.png"
html_static_path = ["_static"]
html_css_files = ["custom.css"]
html_theme_options = {"navigation_depth": 3}

latex_documents = [
    ("index", "FundamentalsofPianoPractice.tex", "Fundamentals of Piano Practice", "Chuan C. Chang", "manual"),
]
latex_engine = "xelatex"
latex_use_xindy = False
latex_elements = {
    "papersize": "letterpaper",
    "releasename": "",
    # Times-like, as in the author's PDF; loaded by file name so no system fonts are needed
    "fontpkg": r"""\setmainfont{texgyretermes}[Extension=.otf, UprightFont=*-regular,
  BoldFont=*-bold, ItalicFont=*-italic, BoldItalicFont=*-bolditalic]""",
}

epub_title = "Fundamentals of Piano Practice, Third Edition"
epub_author = "Chuan C. Chang"
epub_publisher = "Chuan C. Chang"
epub_copyright = copyright
# Not the paperback's ISBN: this is a different edition of the text. Sphinx
# writes epub_uid into toc.ncx, so the identifier must equal it.
epub_uid = "fundamentals-of-piano-practice-3e"
epub_identifier = epub_uid
epub_cover = ("_static/img/cover.png", "")
epub_show_urls = "no"
epub_tocdepth = 3
epub_exclude_files = ["search.html"]
epub_css_files = ["epub.css"]

# Sphinx backs up its own .buildinfo after a config change and the ePub builder then
# warns about the unknown file; it is never part of the book.
suppress_warnings = ["epub.unknown_project_files"]
