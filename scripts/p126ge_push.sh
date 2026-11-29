#!/usr/bin/env bash
# D-2026-11-29-05: follow-up probe p126ge (P126GD + --gl-extra --why, rhrh). Same executor as p126gd; the commit log must also
# show GLACIER's extra time (> 0 s), else the probe is not queued. Its reading is band-checked by hand (D-2026-11-29-05 (2)).
export EXTRA_PAT="(?s)(?=.*glacier term 1[0-2]/12 molecules)(?=.*diag sentinel written)(?=.*diag glacier status \{'ok': True)(?=.*glacier extra time [1-9][0-9]* s)"
exec bash /c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/gold-score-improvement-1d2a84/scripts/p126_push.sh probe p126ge enveda-exp002-p126ge-vnewglacier
