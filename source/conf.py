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

html_theme = "sphinx_book_theme"
html_title = "Fundamentals of Piano Practice, 3rd edition"
html_short_title = "Piano Practice"
html_static_path = ["_static"]
html_theme_options = {
    "repository_url": "https://github.com/v13b9/fundamentals-of-piano-practice",
    "path_to_docs": "source",
    "use_repository_button": True,
    "use_issues_button": True,
    "use_download_button": False,  # the page's .rst source is no use to a reader
    "show_toc_level": 2,
}
# the theme's default sidebar also has a search field, duplicating the header's search
html_sidebars = {"**": ["navbar-logo.html", "icon-links.html", "sbt-sidebar-nav.html"]}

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
