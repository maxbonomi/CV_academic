# Academic CV

Academic curriculum vitae of Massimiliano Bonomi, built using **LuaLaTeX, YAML and Python**.

The project separates academic data from document formatting, simplifying maintenance and enabling automatic calculation of academic metrics.

## Requirements

- LuaLaTeX (TeX Live or MacTeX)
- Python 3
- PyYAML
- GNU Make
- Bash and cURL

On macOS, PyYAML can be installed using Homebrew:

```bash
brew install pyyaml
```

## Repository structure

```text
.
├── CV_Bonomi.tex
├── Makefile
├── README.md
├── requirements.txt
├── data/
│   ├── publications.yaml
│   ├── grants.yaml
│   ├── conference_funding.yaml
│   └── talks.yaml
├── scripts/
│   ├── generate_cv.py
│   └── update_scholar.sh
└── generated/
```

- `data/`: structured academic records.
- `scripts/`: data processing and Google Scholar retrieval.
- `generated/`: automatically generated LaTeX files, excluded from version control.
- `CV_Bonomi.tex`: main CV template, layout and static content.

## Compilation

Generate the complete CV and update Google Scholar metrics:

```bash
make
```

Compile without contacting Google Scholar:

```bash
make pdf
```

Additional commands:

| Command | Description |
|---|---|
| `make generate` | Generate LaTeX files from YAML |
| `make scholar` | Update Google Scholar metrics |
| `make clean` | Remove temporary compilation files |
| `make distclean` | Remove temporary files and the PDF |

## Updating the CV

Edit the corresponding YAML files in `data/` to add or update publications, research grants, conference funding and invited talks.

The Python generator automatically handles formatting, chronological ordering and calculation of summary statistics, including:

- Total publications and preprints.
- Research funding allocated to the laboratory.
- Number of grants as PI and co-PI.
- Conference funding.
- Invited talks and scheduled presentations.

Static sections and document styling can be modified directly in `CV_Bonomi.tex`.

Files in `generated/` should not be edited manually.

## Google Scholar integration

Citation counts and h-index are retrieved automatically from the [Google Scholar profile](https://scholar.google.com/citations?user=nnVS26YAAAAJ).

If retrieval fails, the last successfully retrieved metrics are retained locally.

## Design principles

- Clean and minimalist academic layout.
- Separation of data, processing and presentation.
- Single source of truth for academic records.
- Automatic calculation of quantitative summaries.
- Reproducible document generation.
