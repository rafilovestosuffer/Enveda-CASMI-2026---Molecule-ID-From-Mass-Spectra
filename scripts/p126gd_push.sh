#!/usr/bin/env bash
# D-2026-11-29-03: diagnostic re-probe p126gd (P126G's reading config + --gl-strat --gl-2gpu --diag, rhrh). Same executor
# as p126a/b/c/g; the commit log must also show the diag sentinel, GLACIER status ok and the GLACIER term on >= 10 of the
# 12 smoke molecules, else the probe is not queued. Its reading is band-checked by hand (D-2026-11-29-03 (3)).
export EXTRA_PAT="(?s)(?=.*glacier term 1[0-2]/12 molecules)(?=.*diag sentinel written)(?=.*diag glacier status \{'ok': True)"
exec bash /c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/gold-score-improvement-1d2a84/scripts/p126_push.sh probe p126gd enveda-exp002-p126gd-vnewglacier
