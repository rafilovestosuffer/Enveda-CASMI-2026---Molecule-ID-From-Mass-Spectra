#!/usr/bin/env bash
# Run the official Kaggle CLI as team account rhrhrhrhrh (CLAUDE.md "Most importantly", 12 Oct 2026).
# The token is read at runtime from the file Rafi saved and handed to the CLI via KAGGLE_API_TOKEN.
# It is never printed, copied or logged.   usage: scripts/kg_rhrh.sh kernels push -p DIR
F="${RHRH_TOKEN_FILE:-C:/Users/Rafi/Desktop/New Text Document.txt}"
[ -s "$F" ] || { echo "missing token file"; exit 2; }
T=$(grep -o 'KGAT_[A-Za-z0-9]*' "$F" | head -1)
[ -n "$T" ] || { echo "no KGAT_ token in file"; exit 2; }
if [ "${1:-}" = "--py" ]; then shift; KAGGLE_API_TOKEN="$T" exec python "$@"; fi   # 25 Oct: as kg_k4.sh (scripts/kernel_version.py)
KAGGLE_API_TOKEN="$T" exec kaggle "$@"
