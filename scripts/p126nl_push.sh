#!/usr/bin/env bash
# D-2026-11-29-06: probe p126nl (P126A + transform neutral-loss term, rhrh). Same executor as p126gd / p126ge; the commit log
# must show the term with >= 1 matched candidate, the diag sentinel and an ok status, else the probe is not queued.
# Its reading is band-checked by hand (D-2026-11-29-06 (4)).
export EXTRA_PAT="(?s)(?=.*neutral-loss term: \d+ molecules, \d+ candidates \(\d+ with a transform mask\), \d+ with a cleavable transform, [1-9]\d* matched)(?=.*diag sentinel written)(?=.*diag glacier status \{'ok': True)"
exec bash /c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/gold-score-improvement-1d2a84/scripts/p126_push.sh probe p126nl enveda-exp002-p126nl-vnewnl
