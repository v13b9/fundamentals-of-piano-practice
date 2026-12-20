"""Sphinx configuration for the 3rd edition of Fundamentals of Piano Practice."""

project = "Fundamentals of Piano Practice"
author = "Chuan C. Chang"
copyright = "2016, Chuan C. Chang. Copy permitted if authorship, Chuan C. Chang, is included"
version = "3rd edition"
release = "3rd edition (July 28, 2016)"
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
latex_elements = {"papersize": "letterpaper"}

epub_title = "Fundamentals of Piano Practice, Third Edition"
epub_author = "Chuan C. Chang"
epub_publisher = "Chuan C. Chang"
epub_copyright = copyright
epub_identifier = "urn:isbn:9781523287222"
epub_scheme = "ISBN"
epub_uid = "fopp3"
epub_cover = ("_static/img/cover.png", "")
epub_show_urls = "no"
epub_tocdepth = 3
epub_exclude_files = ["search.html"]
epub_css_files = ["epub.css"]
