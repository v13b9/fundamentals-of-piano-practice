# Build the book. Needs uv; `make pdf` also needs XeLaTeX (TeX Live).
PDF_SRC := pdf/FOPP3_2Single.pdf
SPHINX := uv run sphinx-build -W --keep-going -q -d _build/doctrees

.PHONY: html epub pdf source check clean
html:
	$(SPHINX) -b html source _build/html
epub:
	$(SPHINX) -b epub source _build/epub
pdf:
	uv run sphinx-build -M latexpdf source _build -q
source:  ## regenerate source/ from the PDF
	uv run python tools/convert.py $(PDF_SRC) source
check:
	scripts/check
clean:
	rm -rf _build
