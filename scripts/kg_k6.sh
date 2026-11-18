#!/usr/bin/env bash
# Run the official Kaggle CLI as account 6 (kmiftuh), login folder C:\Users\Rafi\.kaggle\k6, as the gpu tool does: the key from
# that folder's kaggle.json is passed as KAGGLE_API_TOKEN for this one command, never printed or logged.
#   usage: scripts/kg_k6.sh kernels push -p DIR
D="C:/Users/Rafi/.kaggle/k6"
T=$(/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe -c "import json,sys;print(json.load(open(sys.argv[1]+'/kaggle.json',encoding='utf-8-sig'))['key'])" "$D")
KAGGLE_API_TOKEN="$T" KAGGLE_CONFIG_DIR="$D" kaggle "$@"
