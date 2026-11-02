#!/usr/bin/env bash
# Run the official Kaggle CLI as account 3 (inshaallah001, login folder "C:\Users\Rafi\.kaggle\5 in"), as the gpu tool
# does: the key from that folder's kaggle.json is passed as KAGGLE_API_TOKEN for this one command, never printed or logged.
#   usage: scripts/kg_in.sh kernels push -p DIR
D="C:/Users/Rafi/.kaggle/5 in"
T=$(/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe -c "import json,sys;print(json.load(open(sys.argv[1]+'/kaggle.json',encoding='utf-8-sig'))['key'])" "$D")
KAGGLE_API_TOKEN="$T" KAGGLE_CONFIG_DIR="$D" kaggle "$@"
