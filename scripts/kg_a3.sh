#!/usr/bin/env bash
# Run the official Kaggle CLI as account abrarbangladesh ("3"; CLAUDE.md "gpu use", Rafi 22 Oct). Legacy API key in its
# own config folder; the global KAGGLE_API_TOKEN (rafiurrahman01's login) is removed for this command only. Nothing printed.
#   usage: scripts/kg_a3.sh kernels push -p DIR
exec env -u KAGGLE_API_TOKEN KAGGLE_CONFIG_DIR="C:\Users\Rafi\.kaggle\3" kaggle "$@"
