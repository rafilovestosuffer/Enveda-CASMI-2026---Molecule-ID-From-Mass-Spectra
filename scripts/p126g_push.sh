#!/usr/bin/env bash
# D-2026-11-28-01: probe p126g (p126a + GLACIER-E1 term in the tier re-order, rhrh). Same executor as p126a/b/c; the
# commit log must also show the GLACIER term on at least 10 of the 12 smoke molecules, else the probe is not queued.
export EXTRA_PAT='glacier term 1[0-2]/12 molecules'
exec bash /c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/gold-score-improvement-1d2a84/scripts/p126_push.sh probe p126g enveda-exp002-p126g-vnewglacier
