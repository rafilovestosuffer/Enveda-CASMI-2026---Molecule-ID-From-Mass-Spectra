# Analog-channel submit plan, 4-6 Dec 2026 (written 3 Dec)

Sources: the verified streams promotion, features and frontier (wf4). Binding rule D-2026-12-02-04:
- Panels may only veto.
- A difference of less than 0.008 against a same-day control carries no information.
- A lever that only touches ranks 2 and below needs +0.008.
- A lever that can change rank 1 needs a one-candidate probe first, then +0.016.

All gates are stated in **score units**, because N_public is 127 or 267 (enveda-harness-leak). Nothing here is
submitted or queued until the orchestrator writes a D-entry.

## Bottom line
- Only one analog lever could plausibly move public by 0.016 or more: **PAT1 → pat1p**, which promotes the analog
  top-1 to rank 1 when the own-ranker pred is at least 1.5. Everything else (expA239 F12, NLC, AINS) is expected to
  move public by less than 0.008. Each of those costs a slot and returns "no information".
- **AINS-last** (analog insertion at slots 3/5/7) is the only cheap lever that adds class-3 recall. Its honest public
  expectation is 0 to +0.010 (UNVERIFIED), so most likely it reads "no information". Give it a slot only if one is free.
- **Do not spend slots on:** NLC (it reorders 0 of 400 lists in the commit), child-155b with F12 (below 0.008 by
  construction; commit it only), or P154B resubmits (byte-equal to public, so it loses the private tie).

## Gate 0, before 4 Dec: read the 3 Dec scores (c155 59287482, P154B 59278580)
| Reading | Meaning | Action |
|---|---|---|
| c155 differs from P154B by any amount | the analog channel ran in the hidden rerun (it is the only difference) | PAT1 can be pushed as designed |
| c155 equals P154B | not informative, since the agree cell touched only 4 commit molecules | PAT1 is still allowed; a probe reading of 0.43-0.48 is then blamed first on the 6.5 h `ANALOG_MAX_HOURS` guard |
| c155 < max(c153, P154B) - 0.008 | possible damage from the NP-slice deficit (own NP MRR 0.590 vs 0.629, run_v3/eval_per_query.csv) | run the strict-exclusion CPU diagnostic (below) before anything else on the c155 line; PAT1 is built on the Pick A base, which then falls back to c153 per the D-2026-12-03-05 ladder |

## 4 Dec
**Slot 1: PAT1 one-candidate probe** (role: probe, never a pick)
- Notebook: `EXP/EXP002/analog_own/pat1/build_pat1.py` (commit 748902a). Probe sha f85f50d9...; base child-155 sha 867cbb75....
- Kernel: `enveda-exp002-pat1-c155-analogtop1`, account 1, T4, internet off.
- Before pushing, as a separate D-entry and change: move the analog cell's time guard so the channel cannot be skipped
  in a 7-8 h rerun. Set `ANALOG_MAX_HOURS` to 8.3 in the cell-31 copy only, with the analog stage capped as it is now
  (it took 442 s in the c155 commit log). Otherwise a 0.43-0.48 reading is ambiguous. If the orchestrator does not log
  this change, push without it and accept the ambiguity.
- The commit counts as good only if all of these hold:
  - status COMPLETE
  - `[pat1] marker written`
  - `[pat1]` line with selftest ok, analog_rows 290 and **S = 12 ±2, with S > 0**
  - single-candidate lists only on the S molecules
  - score 0 against tmp/dummy_truth.parquet
  - submit_gate PASS
- Pre-registered reading on public score s:

  | s | Reading | Action |
  |---|---|---|
  | ≥ 0.49 | void (the pipeline file was scored) | no build |
  | 0.43-0.49 | the cell failed (time guard first) | no build |
  | 0.30-0.43 | unexplained | no build |
  | ≤ 0.035 | | close analog rank-1 promotion |
  | 0.035-0.039 | | close (conservative) |
  | ≥ 0.039 | | build pat1p |

  No relaxation of these bands after the reading.

**Slot 2: same-day control child-155 resubmit.** Only useful if pat1p goes on 5 Dec. Otherwise leave it empty. The
probe needs no control.

**Slots 3-5:** empty, unless the Pick A line needs them (outside this plan).

## 5 Dec
**If PAT1 s ≥ 0.039:**
- **Slot 1: pat1p** (`build_pat1.py promote 1.5`, sha 4487ca7d...). Role: Pick A candidate.
  - Commit check: changed rows = S (12 ±2), every other row byte-identical to child-155's commit, submit_gate PASS.
- **Slot 2: child-155 same-day control.**
- Reading: pat1p - c155 ≥ +0.016 means adopt into Pick A; anything less means close. No re-run with another T.
- Caveat to log: the probe and pat1p are read on the same public molecules, so this is not an independent
  confirmation. Private is unknown. Expected gain is +0.02 to +0.07 (UNVERIFIED model).

**If PAT1 closed or void:**
- **Slot 1 (optional): child-155 + AINS-last.** Copy banany338 cells 35 and 41 byte for byte, with only these changes:
  `AINS_MAX_HOURS 8.3` and the own ranker taken from child-155 cell 31. Role: probe toward Pick A.
  - Commit check: `[ains]` audit present; ranks 1-2 identical to the c155 commit on all 12 visible molecules;
    worst-case runtime ≤ 8.7 h; submit_gate PASS.
  - **Slot 2:** child-155 same-day control (needed).
  - Reading: d ≥ +0.008 means adopt; d ≤ -0.008 means drop; otherwise no information and not adopted.
    `[ains] skipped` in the rerun means closed, with no retry.
- Blunt: expect "no information". Run it only because the slot is otherwise empty.

## 6 Dec
- Leave slots for the main Pick A line and the private-first final portfolio.
- Analog work gets a slot only to repeat a borderline pat1p reading. It does not: the gates allow no rereads.
- **Empty.**

## Offline / no-slot work (Kaggle CPU, fine to run now)
1. **child-155b commit only** (expA239 F12 model + F2 features in cell 31).
   - Check: analog_cands.json written for about 290 molecules, stage time +3 min or less.
   - Not submitted. It enters a line only through a later D-entry with a probe.
   - Basis: held-out F12 +0.068 [0.047, 0.089], t70 +0.062 (stress_eval.json).
2. **Strict-exclusion diagnostic** (only if Gate 0 shows c155 down by 0.008 or more).
   - Re-run expA238 generation with all enveda-np-examples InChIKey14s removed from the neighbour library, on 265 NP
     queries plus about 1,000 held-out queries. About 1.5 h CPU.
   - Veto: if own MRR < 0.9 × original on NP, child-155 leaves the Pick A ladder.
3. Check that the wait_c155 / P154B gate downloads actually fetched submission.csv. The CLI 2.2.4 `kernels output`
   404 is UNVERIFIED.

## Slot budget for the analog channel (4-6 Dec)
| Day | Max analog slots | Contents |
|---|---|---|
| 4 Dec | 1 | PAT1 |
| 5 Dec | 2 | pat1p + c155 control, or AINS + c155 control |
| 6 Dec | 0 | |

Total: at most 3 of 15 slots.
