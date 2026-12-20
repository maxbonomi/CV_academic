#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
URL='https://scholar.google.com/citations?user=nnVS26YAAAAJ&hl=en'
mkdir -p generated
OUTPUT=generated/scholar_metrics.tex
if HTML=$(curl -fsSL --max-time 20 "$URL"); then
    METRICS=$(printf '%s' "$HTML" | grep -oE 'class="gsc_rsb_std">[0-9]+' | grep -oE '[0-9]+$' || true)
    CITATIONS=$(printf '%s\n' "$METRICS" | sed -n '1p')
    HINDEX=$(printf '%s\n' "$METRICS" | sed -n '3p')
    if [[ "$CITATIONS" =~ ^[0-9]+$ && "$HINDEX" =~ ^[0-9]+$ ]]; then
        TMP=$(mktemp "${OUTPUT}.XXXXXX")
        printf '\\newcommand{\\scholarCitations}{%s}\n\\newcommand{\\scholarHindex}{%s}\n\\newcommand{\\scholarDate}{%s}\n' "$CITATIONS" "$HINDEX" "$(date +%F)" > "$TMP"
        mv "$TMP" "$OUTPUT"
        echo "Google Scholar: $CITATIONS citations, h-index $HINDEX"
        exit 0
    fi
fi
printf '%s\n' 'Warning: Google Scholar unavailable; retaining any cached metrics.' >&2
