#!/usr/bin/env bash
# D-2026-10-24-14: child-074 = child-064b r3 + child-071's network insert (rules + SWAP on network parents). Run by the watchdog.
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
exec bash scripts/stack_after.sh c074 enveda-exp002-c074-c064b-netsw-r2 EXP/EXP002/kernels/c074_c064b_netsw_r2 enveda-exp002-t-c074-d2-full-k4 \
  "RERUN False|lean-NET r2b ranker:|NET_APPLIED|NETSW_APPLIED|C070_INSERT|C3_INSERT_APPLIED|N1_CHALLENGER_FINAL" \
  "exp002 child-074 = child-064b r3 (public 0.465) + test-set networking insert at rank 2 with SWAP on network parents (child-071's cells) before its rank-3 SWAP insert; D-2026-10-24-14"
