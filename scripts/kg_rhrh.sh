#!/usr/bin/env bash
# Run the official Kaggle CLI as team account rhrhrhrhrh (CLAUDE.md "Most importantly", 12 Oct 2026).
# The token lives only in C:\Users\Rafi\.kaggle\rhrh\access_token (saved there by Rafi). It is read by the CLI from
# that path; this script never prints, copies or logs it.   usage: scripts/kg_rhrh.sh kernels push -p DIR
T="C:/Users/Rafi/.kaggle/rhrh/access_token"
[ -s "$T" ] || { echo "missing $T"; exit 2; }
KAGGLE_API_TOKEN="$T" exec kaggle "$@"
