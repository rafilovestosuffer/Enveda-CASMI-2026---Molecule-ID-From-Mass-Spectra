#!/usr/bin/env bash
# D-2026-10-24-14: child-073 = child-064b r3 + child-070's network insert (rules). Run by the watchdog.
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
exec bash scripts/stack_after.sh c073 enveda-exp002-c073-c064b-net-r2 EXP/EXP002/kernels/c073_c064b_net_r2 enveda-exp002-t-c073-d2-full-k4 \
  "RERUN False|lean-NET r2b ranker:|NET_APPLIED|C070_INSERT|C3_INSERT_APPLIED|N1_CHALLENGER_FINAL" \
  "exp002 child-073 = child-064b r3 (public 0.465) + test-set networking insert at rank 2 (child-070's cells) before its rank-3 SWAP insert; D-2026-10-24-14"
