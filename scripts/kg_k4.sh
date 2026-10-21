#!/usr/bin/env bash
# Run the official Kaggle CLI (or a python script) as account shahedtheboss ("k 4"; Rafi 22 Oct 2026: "use k 4 gpu",
# team merge promised before 7 Dec). Same pattern as scripts/kg_rhrh.sh: the new-style token in the k 4 kaggle.json is
# handed to the CLI via KAGGLE_API_TOKEN for this one command. It is never printed, copied or logged.
#   usage: scripts/kg_k4.sh kernels push -p DIR      |   scripts/kg_k4.sh --py scripts/gpu_quota.py
F="C:/Users/Rafi/.kaggle/k 4/kaggle.json"
[ -s "$F" ] || { echo "missing k 4 kaggle.json"; exit 2; }
T=$(python -c "import json,sys; print(json.load(open(sys.argv[1]))['key'])" "$F")
[ -n "$T" ] || { echo "no key in k 4 kaggle.json"; exit 2; }
if [ "${1:-}" = "--py" ]; then shift; KAGGLE_API_TOKEN="$T" exec python "$@"; fi
KAGGLE_API_TOKEN="$T" exec kaggle "$@"
