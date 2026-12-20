PREFIX = CV_Bonomi
LATEX = lualatex
PYTHON = python
FLAGS = -interaction=nonstopmode -halt-on-error
.PHONY: all generate scholar pdf clean distclean
all: scholar
	$(MAKE) pdf
scholar:
	bash scripts/update_scholar.sh
generate:
	$(PYTHON) scripts/generate_cv.py
pdf: generate
	$(LATEX) $(FLAGS) $(PREFIX).tex
	$(LATEX) $(FLAGS) $(PREFIX).tex
clean:
	rm -f $(PREFIX).aux $(PREFIX).log $(PREFIX).out $(PREFIX).toc $(PREFIX).pdf
distclean: clean
	rm -f $(PREFIX).pdf
