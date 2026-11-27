#!/usr/bin/env bash
# D-2026-11-28-00 (5): p126c is the third rhrh GPU push of the night and rhrh runs at most 2 GPU sessions at once, so it
# starts at 00:40 UTC 28 Nov (p126a / p126b commits take ~13-25 min from 00:05), then runs the same executor as the others.
until [ "$(date -u +%Y%m%d%H%M)" -ge 202611280040 ]; do sleep 300; done
exec bash /c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/gold-score-improvement-1d2a84/scripts/p126_push.sh probe p126c enveda-exp002-p126c-vnewweak
