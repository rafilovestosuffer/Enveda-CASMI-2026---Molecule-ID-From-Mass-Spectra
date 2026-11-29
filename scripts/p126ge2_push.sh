#!/usr/bin/env bash
# D-2026-11-29-08: weak-branch follow-up probe p126ge2 (P126GE with GLACIER w 2.0, rhrh). Same executor and commit check as p126ge;
# its reading is band-checked by hand (D-2026-11-29-08 (2)-(3)).
export EXTRA_PAT="(?s)(?=.*glacier term 1[0-2]/12 molecules)(?=.*diag sentinel written)(?=.*diag glacier status \{'ok': True)(?=.*glacier extra time [1-9][0-9]* s)"
exec bash /c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/gold-score-improvement-1d2a84/scripts/p126_push.sh probe p126ge2 enveda-exp002-p126ge2-vnewglacier
