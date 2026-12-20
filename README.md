# Fundamentals of Piano Practice, 3rd edition

A [Sphinx](https://www.sphinx-doc.org/) adaptation of the **3rd edition**
(July 28, 2016) of Chuan C. Chang's book,
[Fundamentals of Piano Practice](http://www.pianopractice.org/). It follows
Griffin Moe's [Sphinx adaptation of the 2nd edition](https://github.com/gmoe/piano_fundamentals)
and improves on the PDF with:

* Inter-document links: all of the PDF's internal links, including the
  references and book reviews
* One page per section, mobile-friendly HTML
* ePub for e-readers, with a cover and a three-level table of contents

## Downloads

* [Online Book](https://v13b9.github.io/fundamentals-of-piano-practice/)
* [ePub and PDF](https://github.com/v13b9/fundamentals-of-piano-practice/releases/latest)
  (each release attaches both)

I am not the author of this book. Please consider supporting Chuan C. Chang
by buying the [paperback](https://www.amazon.com/dp/1523287225) or
[Kindle edition](https://www.amazon.com/dp/B01BI1P07W).

Copyright © 2016 Chuan C. Chang, copy permitted if authorship, Chuan C. Chang,
is included.

## How it is made

Unlike the 2nd-edition project, which was copied over by hand, the text here
is generated from the author's free PDF (`pdf/FOPP3_2Single.pdf`) by
`tools/convert.py`, which reads the PDF's fonts, layout and links. So the
whole book is here, with the author's wording, numbering and emphasis, and a
conversion fix is made once in the script rather than in 90 files.
`tools/verify.py` checks that the ePub holds every word of the PDF.

## Building

Needs [uv](https://docs.astral.sh/uv/); `make pdf` also needs XeLaTeX (TeX Live).

```sh
make html     # _build/html
make epub     # _build/epub
make pdf      # _build/latex
make source   # regenerate source/ from the PDF
make check    # lint, regenerate-and-compare, build, word check
```

GitHub Actions runs `make check` on every pull request, publishes the HTML
to GitHub Pages from `main`, and builds the ePub and PDF for each `v*` tag as
a release. `.readthedocs.yaml` is there too, for a Read the Docs site.

## Contributing

Spotted a formatting problem? Most come from the conversion, so the fix
belongs in `tools/convert.py`; run `make source` and commit the regenerated
files with it. `index.rst`, `about.rst`, `conf.py` and the CSS are
hand-written.

## License

The book is © 2016 Chuan C. Chang, copy permitted if authorship is
included. The conversion tools and build files are MIT; see `LICENSE`.
