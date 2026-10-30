# GPU queue and compute budget from the 31 Oct 2026 Kaggle reset to the 14 Dec deadline (Enveda CASMI 2026)

Scope and labels. Read-only research. All live reads were taken on Fri 30 Oct 2026 between 09:21 and 09:36 UTC (15:21-15:36 Dhaka), about 14.5 h before the reset (Sat 31 Oct 00:00 UTC = 06:00 Dhaka). **Verified** = read from a log, CLI, status output or file at the stated time. **Inferred** = my arithmetic or my reading of code, not observed. Nothing was started, stopped, pushed, submitted, queued or committed. No token or key file was read or printed.

---

## Q1. What is armed for the reset: per chain and kernel (account, GPU-h, runtime, gates, decision IDs, yield, evidence)

### Takeaway
Three chains are live under the supervisor, one copy each, and each retries its push about every 30 min. **c076c078bc** (rhrhrhrhrh) runs, in order, child-078b-c, the t-c076 code-path test and the real child-076. **c082** (rhrhrhrhrh) runs child-082. **nis** (shahedtheboss = k4) runs the expA184 S1 GPU pilot, then S2 seeds. All four rhrh kernels are 12-molecule commit smokes of about 0.4-0.6 GPU-h each, roughly 2 GPU-h in total. The expA184 line is capped at about 10 GPU-h planned and 12 GPU-h hard on k4. Only child-082 is a base candidate. child-078b-c and child-076 are public measurements expected to move less than 1 molecule. expA184 gives research readings on day 1-2 and a child only after an S3 PASS.

### Cited Findings
**Chain mechanics (verified)**
- Only three chains in `managed.txt` have no `.done` file: `c076c078bc|scripts/c076_c078bc_after.sh`, `nis|scripts/nis_s1_after.sh` and `c082|scripts/c082_after.sh` — [managed.txt](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/tmp/chains/managed.txt), [tmp/chains listing](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/tmp/chains/).
- `ps -ef` at 09:22 UTC showed exactly one `run_chain.sh` plus one chain script for each of c076c078bc, nis and c082. All were started 08:10:17-08:10:24 UTC by supervisor pid 1066, which logged "started" at 08:08:58 UTC — [post_reset_push.log](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/post_reset_push.log) and live `ps`.
- Latest refusals:
  - c078b-c at 08:10:31 UTC and child-082 at 08:10:35 UTC, both "Kernel push error: Maximum weekly GPU quota of 30.00 hours reached".
  - nis at 08:10:33, 08:40:48 and 09:11:05 UTC: "TPU pilot KernelWorkerStatus.CANCEL_ACKNOWLEDGED; GPU push refused".
  - Sources: [c076c078bc.log](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/tmp/chains/c076c078bc.log), [c082.log](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/tmp/chains/c082.log), [nis.log](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/tmp/chains/nis.log).
- Retry loops:
  - The rhrh chains try up to 240 times x 30 min (5 days) and log only every 6th refusal.
  - The nis S1 loop tries every 30 min until the TPU pilot is RUNNING or COMPLETE, or the GPU push succeeds. It deletes the TPU kernel only if that kernel is still QUEUED.
  - The S2 `pushk` tries 96 x 30 min.
  - Sources: [c076_c078bc_after.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/c076_c078bc_after.sh), [c082_after.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/c082_after.sh), [nis_s1_after.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/nis_s1_after.sh).
- Kernel status via the official CLI at 09:32:50 UTC:
  - rhrh c078bc and c082 return 404 (no session).
  - rhrh t-c076 and c076 return "Permission 'kernels.get' was denied … wrong kernel slug" (never created).
  - k4 `enveda-exp184-s1-pilot` returns 404; `enveda-exp184-s1-cpu` is CANCEL_ACKNOWLEDGED; train-s0, s1, s2 and eval were never created.
  - The restart guard `needs_push_dir` skips a push only on RUNNING, QUEUED or COMPLETE, so every armed kernel will be pushed as a fresh version. No stale output can be read.
  - Sources: live `kg_rhrh.sh` / `kg_k4.sh kernels status`, [lib_restart.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/lib_restart.sh).

**(a) child-078b-c (rhrhrhrhrh/enveda-exp002-c078bc-c064b-nrr)**
- Kernel: T4 notebook, internet off. Datasets include `sanpier/casmi-spectrum-model-v1` and `rhrhrhrhrh/enveda-c064b-assets` — [kernel-metadata.json](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/EXP/EXP002/kernels/c078bc_c064b_nrr/kernel-metadata.json).
- Recipe: child-064b r3 plus sanpier's neural RRF in a leader-safe form. Rank 1 comes from RRF w 0.25, offset 3; ranks 2-25 come from RRF 0.75, offset 3. This is alexchilton's 0.472 recipe, public-tuned and post-hoc. Its only difference from c078b-a is the recipe line — [message.txt](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/EXP/EXP002/kernels/c078bc_c064b_nrr/message.txt), [HANDOFF 28 Oct 21:30](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md).
- Rule D-2026-10-28-08 — [DECISION_LOG](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md):
  - The reading is d = public(c078b-c) - public(c078b-a, 0.466).
  - d >= +0.003: it replaces c078b-a as the **slot-2** clump-parity candidate, never slot 1.
  - -0.002 < d < +0.003: keep c078b-a.
  - d <= -0.002: close leader-safe w_mid > 0.25 for this lineage. No w_mid ladder.
  - Gate B: in the smoke, top-1 may differ from c064b r3 only where the base leader's neural rank is >= 18; report the count.
- Chain smoke: markers `RERUN False|C3_INSERT_APPLIED|N78_NEURAL_APPLIED`, no `N78_NEURAL_FAILED`, compared with the c064b r3 smoke, wait cap 300 min — [c076_c078bc_after.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/c076_c078bc_after.sh).
- Cost proxy: the c078b-a smoke (same notebook except the recipe) ran 1,391 s wall, with runtime_seconds 1,285 — [c078b-a smoke log](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/val/enveda-exp002-c078ba-c064b-nrr/enveda-exp002-c078ba-c064b-nrr.log). GOLD_PLAN estimated about 0.5 GPU-h — [GOLD_PLAN_2026-10-28 rank 3](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/GOLD_PLAN_2026-10-28.md).
- Evidence on value — [GOLD_PLAN_2026-10-28](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/GOLD_PLAN_2026-10-28.md) (F4, F6, rank 3):
  - Our panels show w_mid 0.75 as negative: H -0.0042 [-0.0066, -0.0018] and N_dbdrop -0.0132 [-0.0237, -0.0016]. These are post-hoc.
  - In the c078b-a geometry, rank 1 can never change.
  - Expected private gain is about ±1 molecule, sign unknown: "slot-2 insurance only".

**(b) t-c076 code-path test (rhrhrhrhrh/enveda-exp002-t-c076-c064b-r2-r3, never submitted)**
- Kernel: T4, with `rhrhrhrhrh/enveda-ms2ds-plain` attached — [kernel-metadata.json](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/EXP/EXP002/kernels/t_c076_c064b_r2_r3/kernel-metadata.json).
- Pass conditions in the chain and smoke_check — [c076_c078bc_after.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/c076_c078bc_after.sh) lines 37-43, [smoke_check.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/smoke_check.sh) lines 35-38:
  - markers `RERUN False|C3_INSERT_APPLIED|C76_GEN_APPLIED`;
  - `"with_cands" >= 1`, `"inserted" >= 1` and `"from_c76" >= 1`;
  - no `V pool error` and no Traceback;
  - wait cap 420 min.
- Codex's 28 Oct fixes are in the working tree but **uncommitted**: undefined `_VN`, test mode forcing generation but not insertion, and the new `from_c76` counter. They touch the c076 and t-c076 notebooks and `children/child-076/build.py`. 12 synthetic integration tests pass. A real GPU smoke is still pending — [HANDOFF 28 Oct Codex entry](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md), [CLAUDE_NEXT_ACTION_2026-10-28_CODEX.md](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/CLAUDE_NEXT_ACTION_2026-10-28_CODEX.md), and `git diff --stat` at 09:33 UTC.

**(c) child-076 R2 (rhrhrhrhrh/enveda-exp002-c076-c064b-r2-r3)**
- What it is: child-064b r3 with only the gated rank-3 class-3 insert replaced. The new insert comes from lab v12's generator (spectral ∪ MS2DeepScore parents, per-parent derive + SWAP) and is ordered by lab v12's ranker R2 — [chain message](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/c076_c078bc_after.sh), [D-2026-10-28-06](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md).
- Rule D-2026-10-28-06 (reading vs c064b r3 = 0.465, in molecules d = 127 x delta):
  - d >= +1.0: lab v12 + R2 becomes the insert source for later stacks, and the child becomes a final-pick candidate.
  - -1 < d < +1: noise.
  - d <= -1: closed.
  - The log notes that "the expected effect of a single rank-3 insert is below 1 molecule".
- Evidence: lean-V0 0.015 and lean-V2 0.027 give b - a = +1.5 molecules (bounded to [+1.40, +1.65]) — [D-2026-10-28-06](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md), confirmed with the official CLI at 09:30 UTC.
- Cost proxy: the c064b r3 smoke ran 1,984 s wall — [log](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/val/enveda-exp002-c064b-c3sr3-r2b/enveda-exp002-c064b-c3sr3-r2b.log).

**(d) child-082 (rhrhrhrhrh/enveda-exp002-c082-c078ba-pcn15k)**
- What it is: child-078b-a with only PC_N1 changed from 5,000 to 15,000 in cell 33. Cell 33 also prints `C82_PC_N1 15000` (checked in the notebook) — [D-2026-10-29-08](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md), [notebook](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/EXP/EXP002/kernels/c082_c078ba_pcn15k/enveda-exp002-c082-c078ba-pcn15k.ipynb).
- Chain smoke: markers `RERUN False|C3_INSERT_APPLIED|N78_NEURAL_APPLIED|C82_PC_N1`, no `N78_NEURAL_FAILED`, compared with the c078b-a smoke, wait cap 420 min — [c082_after.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/c082_after.sh).
- Evidence (expA182 arm A1 PASS) — [D-2026-10-29-08](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md):
  - N (NP hold panel, 2,818 molecules): +0.0076 [+0.0051, +0.0105], rank 1 +25 / -0.
  - H (HOLD-180, 1,200 molecules): +0.0215 [+0.0177, +0.0255].
- Adoption rule: the public reading is "below the 3-molecule noise floor and does not decide adoption". child-082 replaces c078b-a as the base candidate unless the hidden run fails (error, time-out, health marker missing). Logged caveat: the slot proxy assumes the c078b-a merge geometry — [D-2026-10-29-08](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md).
- Earlier size estimates conflict:
  - ROOT_CAUSE gave PC_N1 recall loss as "about 4 molecules, range 2–9" — [ROOT_CAUSE_2026-10-28](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/ROOT_CAUSE_2026-10-28.md).
  - The 28 Oct class-mix note called the widening "< 1 molecule" and said the "about 4 molecules" figure "has no script behind it" — [HANDOFF 28 Oct 14:45](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md).

**(e) expA184 FRAGX-PB on k4 (chain nis)**
- S1 GPU pilot `shahedtheboss/enveda-exp184-s1-pilot`:
  - T4 script kernel, internet off, inputs `shahedtheboss/enveda-nis-inputs` plus the s0-build output.
  - Runs `train_fragx.py --stage s1 --seed 0 --epochs 2 --max-hours 0.5 --workers 3`.
  - Sources: [pilot script](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/EXP/EXP002/nis/kernels/enveda-exp184-s1-pilot/enveda_exp184_s1_pilot.py), [metadata](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/EXP/EXP002/nis/kernels/enveda-exp184-s1-pilot/kernel-metadata.json).
- The cap is wall-clock from kernel BOOT. At the cap, the best dev reading so far is kept; if no epoch has finished, the current weights are read once. The reserve is 2 x the measured dev-pass time + 2 min — [train_fragx.py header](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/EXP/EXP002/nis/train_fragx.py).
- S0 and the S1 gate:
  - S0 has 119,978 train queries and 6,351 dev lists — [s0 log](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/val/nis/s0/enveda-exp184-s0-build.log).
  - Dev MFL top-1 is 0.6531, so the S1 KILL line is dev top-1 < 0.6731 — [D-2026-10-28-05](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md), [HANDOFF 28 Oct 16:45](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md).
  - D-2026-10-30-01 restored the original S1 compute: 2 epochs (7,498 steps), 0.5 GPU-h cap, gate unchanged — [DECISION_LOG](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md).
- S2 in the chain — [nis_s1_after.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/nis_s1_after.sh), [D-2026-10-28-05](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md):
  - After S1 PASS, the chain rebuilds the kernels with `NIS_PILOT`, then pushes train-s0 and train-s1 together, which uses both k4 GPU sessions.
  - train-s2 is pushed only if seed 0 PASSes its dev gates.
  - Per seed: at most 12 epochs, patience 2, 3.0 GPU-h cap.
  - Seed-0 KILL if dev top-1 < MFL + 0.06 (= 0.7131).
  - FREEZE rule; provenance-shift KILL if |shift| > 0.20 SD.
- S3 eval: pushed by hand with `build_kernels.py --line-gpu-hours H` — [build_kernels.py](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/EXP/EXP002/nis/build_kernels.py).
- S3 PASS requires all of:
  - (A) on every seed, H blend d >= +0.010 with CI90 low > 0 and top-1 W/L >= 1.3;
  - (B) LightGBM gain >= +0.015 with CI90 low > 0;
  - (C) seed-mean N_dbdrop d >= -0.002.
- Stops: seed-0 H blend d < 0 stops the line; 12 GPU-h without a 3-seed reading stops the line.
- After a PASS:
  - The code and weights go into a public rhrh dataset.
  - The child is **child-078b-a + overlay**: strict smoke, >= 95 % of eligible lists scored, self-test r >= 0.999, k4 full-size run <= 25,000 s.
  - It gets one slot. Against c078b-a: >= +0.008 makes it a candidate base (needs a second non-negative reading); (-0.016, +0.008) puts it in the portfolio; <= -0.016 kills it.
  - Prior of a real gain: about 10 %.
  - Source: [D-2026-10-28-05](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md).
- Planned budget: "S1 0.5 + S2 3 × ≤ 3.0 + eval 0.5 is about 10 GPU-h on k4". The line cap is 12 GPU-h. rhrh pays only the K6 smoke (about 0.3 h); rafiurrahman01 pays nothing — [NEURAL_ISOMER_PLAN §5](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/NEURAL_ISOMER_PLAN_2026-10-28.md).
- Reopened by Rafi with only the probe gate removed (D-2026-10-29-03) — [DECISION_LOG](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md).
- Earlier S1 attempts produced no reading:
  - TPU host: 6.4 s/step, about 13 h for 2 epochs. Kaggle cancelled the session at 5,596 s.
  - Colab account 2: a 444 MB upload took 70 min with 22 failed parts, and the session was reclaimed before launch.
  - The 20-step TPU mechanics check gave dev top-1 0.4617 and logged a "KILL", but that is a 640-query check, not a reading.
  - Sources: [D-2026-10-30-01](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md), [HANDOFF 30 Oct](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md), [s1-cpu log](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/val/nis/enveda-exp184-s1-cpu/enveda-exp184-s1-cpu.log).
- The plan's original calendar — [NEURAL_ISOMER_PLAN §8](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/NEURAL_ISOMER_PLAN_2026-10-28.md):

  | Day | Planned work |
  | --- | --- |
  | D2 Fri 30 Oct | S1 |
  | D3 Sat 31 Oct | seed-0 gates and H/N eval |
  | D4 Sun 1 Nov | S3 decision |
  | D5 Mon 2 Nov | P1 + K6 smoke |
  | D6 Tue 3 Nov | K7 full-size timing, queue |
  | D7 Wed 4 Nov | public reading |

  D8-D10 are slack. "If S3 has not been read by D7, the line is reviewed and not extended by default."

**Runtime vs the 9 h limit (verified)**
- The scoring notebook must finish in 9 h (32,400 s) — [CLAUDE.md](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/CLAUDE.md).
- Commit smokes (RERUN False) score 12 visible molecules and fill 388 rows with a placeholder. The c078b-a receipt shows processed 12, placeholder 388 — [c078b-a log](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/val/enveda-exp002-c078ba-c064b-nrr/enveda-exp002-c078ba-c064b-nrr.log), [memory enveda-gpu-quota](file:///C:/Users/Rafi/.claude/projects/C--Users-Rafi-Desktop-ENVEDA-CASMI/memory/enveda-gpu-quota.md).
- After a submit, Kaggle runs the hidden-test rerun (about 4.7 h). It works even with the quota spent and does not use quota (observed 14-17 Oct) — [memory enveda-gpu-quota](file:///C:/Users/Rafi/.claude/projects/C--Users-Rafi-Desktop-ENVEDA-CASMI/memory/enveda-gpu-quota.md).

### Inferences
- **rhrh GPU on day 1** is about 2.0 GPU-h, at 1 quota-hour per session wall-hour (the project's convention):

  | Kernel | GPU-h | Basis |
  | --- | --- | --- |
  | c078b-c | ~0.39 | c078b-a smoke |
  | child-082 | ~0.4-0.45 | 12-molecule PubChem difference is small |
  | t-c076 | ~0.55-0.7 | c064b r3 smoke; generation forced on every smoke molecule |
  | child-076 | ~0.55-0.6 | c064b r3 smoke |
  | **Total** | **~2.0** | |

- **k4 GPU on day 1:**
  - S1 PASS: 0.5 + up to 9 (S2) + ~0.5 (eval) ≈ 10 GPU-h, plus about 3-3.5 GPU-h later for K7 full-size timing. K7 is estimated from the 9.6-12.7k s full-size runs.
  - S1 KILL: 0.5 GPU-h and the line ends.
- **Throughput risk for S1 (unmeasured on GPU).** 7,498 steps must fit in 0.5 h minus BOOT and the 2 x dev-pass reserve. That is roughly 20-25 min of training, so about 5-6 steps/s (about 0.18 s/step or faster).
  - No GPU step rate has been measured for this model. The T4 machine also has only a few vCPUs feeding 3 data-loader workers.
  - D-2026-10-30-01's "projected < 2 epochs → not a reading" abort covers only the Colab environment. On Kaggle the run "is read exactly as registered", and a cap hit before 2 epochs reads under-trained weights against the KILL line.
- **Yield by item:**
  - child-082: candidate base (Pick A track).
  - child-078b-c: candidate for slot 2 only.
  - child-076: a measurement, with an expected effect below 1 molecule.
  - expA184: research readings (S1 on 31 Oct; S2/S3 on 31 Oct-1 Nov if nothing stalls). A child is possible only about 3-5 days later.

### Gaps
- No measured GPU wall time exists for t-c076, child-076 or child-082 on GPU, for S1 or S2 on GPU, or for the nis K6/K7 kernels.
- I found no project evidence on whether Kaggle bills a T4 x2 session at 1 or 2 quota-hours per wall-hour. The project assumes 1:1.

---

## Q2. Conflicts, redundancies, implied order, and what blocks what

### Takeaway
The scripts set this order on rhrh:
1. child-078b-c and child-082 are pushed at the first retry after 00:00 UTC.
2. t-c076 is pushed when a session frees.
3. The real child-076 is pushed only after t-c076 passes and after the chain has finished checking the c078b-c smoke.

The k4 line is independent. The main conflict is about bases:
- child-076 and child-078b-c are built on child-064b r3, in the c078b-a geometry.
- The expA184 child is pre-registered on c078b-a.
- But D-2026-10-29-08 makes child-082 the base candidate, and HANDOFF says to build later children on child-082.

So a positive reading from c076, c078b-c or expA184 still needs another c082-based child, and for expA184 a logged amendment, before it can become a final pick.

### Cited Findings
- **HANDOFF 29 Oct:** "Next after child-082 is scored: build later children (e.g. a c076 or expA184 overlay) on child-082 rather than c078b-a, if child-082 runs clean." — [HANDOFF](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md).
- **Pre-registered bases** — [DECISION_LOG](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md):
  - c076 = c064b r3 + insert, read vs c064b r3 (D-2026-10-28-06).
  - c078b-c read vs c078b-a, slot 2 only (D-2026-10-28-08).
  - expA184 child = "child-078b-a + overlay" (D-2026-10-28-05).
  - "A decision is locked only when it is logged here" — DECISION_LOG header.
- **Pick rules that DECISION_LOG has overtaken** — [GOLD_PLAN_2026-10-28 §3](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/GOLD_PLAN_2026-10-28.md), [DECISION_LOG](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md):
  - GOLD_PLAN §3 says Pick A = c078b-a now. Pick B is the expA181 child, else c078b-c if d >= +0.003, else c064b r3. It also says "never pick any class-3 / generated-insert child unless P4 opened it".
  - D-2026-10-28-06 says P4 "was never logged, so it is not binding" and lets c076 become a final-pick candidate at d >= +1.0.
  - D-2026-10-28-03 recorded expA181 as FAIL. D-2026-10-29-08 makes c082 the base candidate.
- **Script order**, from [c076_c078bc_after.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/c076_c078bc_after.sh), [c082_after.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/c082_after.sh) and [nis_s1_after.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/nis_s1_after.sh):
  - **c076c078bc**:
    1. `push c078bc`
    2. `push t_c076`
    3. smoke-check c078bc (wait up to 300 min), then queue it
    4. smoke-check t-c076 (wait up to 420 min), then the from_c76 / with_cands / inserted / V-pool checks
    5. `push c076`
    6. smoke-check c076 (wait up to 420 min), then queue it
    - Any failed check stops the chain with `exit 1`.
  - **c082**: push, smoke (wait up to 420 min), queue.
  - **nis**: S1, then S2 (s0 and s1, then s2), then a "run the S3 eval kernel by hand" message.
- **Session limit:** c082_after.sh expects to wait for "the 2-session limit while the c076c078bc chain runs". Kaggle allows at most 2 concurrent GPU batch sessions per account ("Maximum batch GPU session count of 2 reached") — [c082_after.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/c082_after.sh), [memory enveda-gpu-quota](file:///C:/Users/Rafi/.claude/projects/C--Users-Rafi-Desktop-ENVEDA-CASMI/memory/enveda-gpu-quota.md).
- **Retry cadence:** the 3-hourly log lines of the previous chain instances run from 01:37:35 to 04:38:11 UTC for c076c078bc and from 01:37:41 to 04:38:18 UTC for c082. That is 1,806 s per attempt. nis lines are 1,815-1,817 s apart — [post_reset_push.log](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/post_reset_push.log).
- **Duplicates:** one copy of each chain is running (live `ps`, 09:22 UTC). The retry loop does not call `needs_push_dir`. It treats a push as done only when the last output line contains "successfully" — [c076_c078bc_after.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/c076_c078bc_after.sh).
- **k4 copies:**
  - `c078bc_c064b_nrr_k4` matches the rhrh notebook (28 Oct 21:24, same size). `t_c076_c064b_r2_r3_k4` dates from 25 Oct 09:49, before Codex's 28 Oct fix.
  - Codex: "k4 copies were not rebuilt."
  - Both k4 CPU dry runs died early (logs end at 102 s and 222 s): "The k4 CPU dry runs failed at the pipeline's first cell (`assert 'T4' in gpu`)".
  - No chain in managed.txt pushes them.
  - Sources: directory listing at 09:33 UTC, [HANDOFF 28 Oct](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md), [k4 t-c076 log](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/val/enveda-exp002-t-c076-c064b-r2-r3-k4/).

### Inferences
- **First post-reset attempts.** If the laptop stays awake and the phases hold, the first attempts are about:
  - c078b-c at 00:13:43 UTC;
  - child-082 at 00:13:53 UTC;
  - S1 pilot at 00:19 UTC.

  Each could be off by a few minutes, and a supervisor restart re-phases them.
- **Who gets rhrh's second session.** t-c076 is attempted only after the c078b-c push returns and a status call runs. So child-082 (about 10 s after c078b-c) probably takes rhrh's second session, and t-c076 is refused for the session limit and retries at about 00:44 or 01:14 UTC. This is the opposite of what the c082 script comment expected. It is not harmful; it delays child-076 by 30-60 min.
- **Blocked items:**
  - child-076 is blocked by t-c076 passing.
  - The queue line for c078b-c cannot be written until t-c076's push succeeds, because the chain runs in sequence. If rhrh sessions stay full (for example, other projects' gpu-tool jobs spill onto account 2), c078b-c waits even after its smoke has finished.
  - If t-c076 or c078b-c fails its smoke, the chain logs it. A t-c076 failure ends the chain (`exit 1` → `.done`), and child-076 then needs a human to restart it.
- **Rebasing cost.** If child-082 runs clean, any positive reading from c078b-c (d >= +0.003) or c076 (d >= +1 molecule) must be rebuilt on c082 (c082 + w_mid 0.75, or c082 + R2 insert) before it can be a final pick. Each rebuild costs about 0.4-0.6 rhrh GPU-h and one slot.
  - PRIVATE_LB_POLICY wants both picks to share the well-evidenced changes. PC_N1 is the strongest-evidenced change pending, so a Pick B without PC_N1 would differ from Pick A on a lever that is not uncertain.
- **expA184 base switch.** Moving the expA184 child to c082 needs a DECISION_LOG amendment before the child is built. The registered rule names c078b-a.
- **Low information value of the two side readings.** Both c078b-c and c076 are expected to move less than 1 molecule.
  - 1 public molecule is 0.0079, and the public SE of a difference is about 0.016 — [HANDOFF 28 Oct and 24 Oct](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md).
  - So single readings will mostly fall in the noise bands.
  - They are cheap: about 1.6 rhrh GPU-h and 2 of the 5 slots on 31 Oct. Slots are not scarce, since 29-30 Oct used none.

### Gaps
- Scoring-run logs are not visible, so D-2026-10-29-08's "health marker missing" cannot be checked on the hidden run. In practice "hidden run fails" means error or time-out only.
- A silent PubChem-channel fallback ("Any exception there silently gives 'base lists only'") would not show as a failure — [CLASSMIX_RECALL_2026-10-28](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/CLASSMIX_RECALL_2026-10-28.md).

---

## Q3. GPU / TPU / Colab / CPU budget now, after the reset, and to 14 Dec

### Takeaway
Every Kaggle account is at or over its 30 GPU-h this week, so no push can succeed before 31 Oct 00:00 UTC. A 24 Oct precedent shows an overdraft is not carried over: each account restarts at 30 GPU-h and 20 TPU-h.

For Enveda, the reliable pool is rhrhrhrhrh plus shahedtheboss: 60 GPU-h/week, or about 420 GPU-h over the 7 remaining resets. rafiurrahman01 is shared with other projects that overdraw it. IN SHA ALLAH001 is not set up for Enveda, and abrarbangladesh's key does not work.

Six Saturday resets remain before the 7 Dec merger deadline and seven before the 14 Dec final deadline.

### Cited Findings
**Quota reads**

| Account | GPU used / 30 h (left) | TPU used / 20 h (left) | Source |
| --- | --- | --- | --- |
| rafiurrahman01 | 38.00 (-8.00) | 1.72 (18.28) | `gpu_quota.py` 09:28:33 UTC |
| rhrhrhrhrh | 33.90 (-3.90) | 3.40 (16.60) | `gpu_quota.py` 09:28:33 UTC |
| shahedtheboss (k4) | 30.01 (-0.01) | 5.60 (14.40) | `gpu_quota.py` 09:28:33 UTC |
| inshaallah001 | 37.02 (-7.0) | 20.0 left on 29 Oct | gpu.cmd cache 09:18 UTC; HANDOFF 29 Oct |
| abrarbangladesh | unknown | unknown | gpu.cmd |

- The `gpu_quota.py` reads also return `quotaRefreshTime 2026-10-31T00:00:00.000Z`. They ran through `kg_rhrh.sh --py` and `kg_k4.sh --py` for the team and k4 accounts — [gpu_quota.py](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/gpu_quota.py).
- `gpu.cmd status` at 09:27:25 UTC (cache refreshed 09:18:09-09:27:51 UTC) shows the same GPU figures, and "Colab 1:busy 2:busy 3:busy 4:free 5:free" — [gpu.cmd](file:///C:/Users/Rafi/tools/gpu.cmd), [quota_cache.json](file:///C:/Users/Rafi/tools/gpu/quota_cache.json).
- IN SHA ALLAH001's 20.0 TPU-h comes from [HANDOFF 29 Oct 12:45](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md) and was not re-checked.
- abrarbangladesh's key was rejected (401 on 22 Oct; "abrarbangladesh's key is rejected" on 29 Oct) — [memory enveda-extra-accounts](file:///C:/Users/Rafi/.claude/projects/C--Users-Rafi-Desktop-ENVEDA-CASMI/memory/enveda-extra-accounts.md), [HANDOFF 29 Oct](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md).

**Reset behaviour**
- The overdraft was forgiven at the last reset. On 23 Oct Rafi showed "GPU -6.5 h, TPU 14.5 h left (both refresh 24 Oct 00:00 UTC)". At 24 Oct 02:35 UTC it showed "Rafi GPU 28.1 h / TPU 20 h left this week" — [HANDOFF lines 314 and 282](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md).
- The limit is enforced at push time. A session started before the limit runs to completion, which is how accounts reach 36.5-38 of 30 h — [memory enveda-gpu-quota](file:///C:/Users/Rafi/.claude/projects/C--Users-Rafi-Desktop-ENVEDA-CASMI/memory/enveda-gpu-quota.md).
- Quota can go fast. rhrh had "22.7 h left" on 27 Oct around 02:30 Dhaka, and its push was refused for quota by 28 Oct about 15:30 UTC — [HANDOFF](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md).

**Concurrency limits**
- 2 GPU sessions at once per account, and "5 sessions total" per account — [kaggle-token-fallback rule](file:///C:/Users/Rafi/.claude/rules/kaggle-token-fallback.md), [memory enveda-gpu-quota](file:///C:/Users/Rafi/.claude/projects/C--Users-Rafi-Desktop-ENVEDA-CASMI/memory/enveda-gpu-quota.md).
- TPU: 20 h/week per account, separate from GPU. Only ONE TPU session per account, and a queued kernel already holds it. Queue waits ran over 1 h. The host is a v5e-8 VM with 224 vCPU and about 405 GB RAM — [memory kaggle-tpu-facts](file:///C:/Users/Rafi/.claude/projects/C--Users-Rafi-Desktop-ENVEDA-CASMI/memory/kaggle-tpu-facts.md).

**Who else uses the accounts**
- rafiurrahman01's GPU is shared with other projects: GEMMA4-AGENT (~4 h/week), reteco and others. Enveda's 9 Oct estimate was ~22 h/week — [memory enveda-gpu-quota](file:///C:/Users/Rafi/.claude/projects/C--Users-Rafi-Desktop-ENVEDA-CASMI/memory/enveda-gpu-quota.md).
- D-2026-10-26-02 moved every child-064b / child-068 kernel to rhrh because Rafi's quota was "overdrawn (37.3 of 30 h, other projects)" — [DECISION_LOG](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md).
- The gpu tool tries accounts in order 1 → 5 (rafiurrahman01, rhrhrhrhrh, IN SHA ALLAH001, shahedtheboss, abrarbangladesh). It skips an account with too few hours left or with 2 GPU runs — [gpu tool PLAN.md](file:///C:/Users/Rafi/tools/gpu/PLAN.md).
- Other projects were active on 30 Oct:
  - blp smokes on Colab 1-3, running at 09:27 UTC;
  - physgate CPU runs on Kaggle account 1;
  - three mmcqa GPU jobs, 3.5 h each, with status `not_started`;
  - `gpu.py` has no automatic retry for not-started runs (grep).
  - Sources: `gpu.cmd status`, [E:/runs/mmcqa run.json](file:///E:/runs/mmcqa/).

**k4, IN SHA ALLAH001 and compliance**
- k4 has the same 30 GPU-h/week limit (refused 28 Oct 15:50 UTC). Rafi ruled "Keep using them" (D-2026-10-28-04). k4 and account "3" never submit — [memory enveda-extra-accounts](file:///C:/Users/Rafi/.claude/projects/C--Users-Rafi-Desktop-ENVEDA-CASMI/memory/enveda-extra-accounts.md), [DECISION_LOG](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md).
- The k4 wrapper's comment says "team merge promised before 7 Dec" — [kg_k4.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/kg_k4.sh).
- No project script, kernel or decision uses IN SHA ALLAH001 (its login folder is "5 in"). A repo grep found no hit — [kaggle-token-fallback rule](file:///C:/Users/Rafi/.claude/rules/kaggle-token-fallback.md).

**Colab**
- 30 Oct, account 2: T4 at about 06:15 Dhaka. The upload took 70 min with 22 failed parts and the session was reclaimed: "On this connection, Colab is not viable for S0-sized inputs" — [HANDOFF 30 Oct](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md).
- 29 Oct — [HANDOFF 29 Oct 04:45](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md):
  - No T4 on any of the 3 accounts ("Service Unavailable" or "precondition failed").
  - Uploads over about 10 MB abort.
  - Idle sessions are reclaimed in about 30 min.
  - The free TPU v5e1 hosts had 24 vCPU / 47 GB but "a CPU quota of about 4 cores in practice".
- The gpu tool's Colab fallback covers only jobs of up to 4 h "without Kaggle-only sources" — [gpu-jobs rule](file:///C:/Users/Rafi/.claude/rules/gpu-jobs.md).

**Kaggle CPU and the T4 requirement**
- CPU kernels use no GPU quota. Rafi ruled that heavy CPU work runs on Kaggle CPU kernels — [memory heavy-cpu-on-kaggle](file:///C:/Users/Rafi/.claude/projects/C--Users-Rafi-Desktop-ENVEDA-CASMI/memory/heavy-cpu-on-kaggle.md).
- expA182 ran 4 CPU kernels at once on rafiurrahman01, estimated at 3-3.5 h each — [D-2026-10-29-06](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md), commit 67b23cd.
- The production pipeline asserts a T4 GPU (`assert 'T4' in gpu`), so scoring children cannot run on CPU or TPU — [HANDOFF 28 Oct 16:20](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md).

**Calendar**
- `date` shows that 31 Oct, 7/14/21/28 Nov and 5/12 Dec 2026 are Saturdays, 7 Dec is a Monday and 14 Dec is a Monday.
- Deadlines: "entry / merger 7 Dec, final 14 Dec 2026 23:59 UTC" — [HANDOFF line 239](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md).
- Merger "decide by about 1 Dec"; P5 compliance audit "by 7 Dec" — [GOLD_PLAN_2026-10-28 §4](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/GOLD_PLAN_2026-10-28.md).

### Inferences
- **After the reset:** each account starts with 30 GPU-h and 20 TPU-h, following the 24 Oct precedent.
- **Resets left:** 6 before the 7 Dec merger deadline (31 Oct; 7, 14, 21, 28 Nov; 5 Dec) and 7 before the 14 Dec final deadline (adding 12 Dec). The last quota week runs only from 12 Dec 00:00 to 14 Dec 23:59 UTC, about 3 days.
- **Total GPU-h, 31 Oct 00:00 to 14 Dec 23:59 UTC:**

  | Pool | GPU-h | Note |
  | --- | --- | --- |
  | Per account | 210 | 7 x 30 |
  | rhrh + k4 | 420 (~60/week) | the Enveda-reliable pool |
  | rafiurrahman01 | 210 nominal | Enveda share maybe ~22 h/week (~154) but drained by other projects, so unreliable |
  | IN SHA ALLAH001 | 210 nominal | 0 usable until wired up for Enveda |
  | All 4 working accounts | 840 | 1,050 if abrarbangladesh works |

- **TPU:** 140 TPU-h per account through 14 Dec, or 420-560 nominal on 3-4 accounts.
  - TPU is useful only for torch_xla training (the DreamsFP style) or 224-core host-CPU jobs.
  - It cannot run scoring children (T4 assert).
  - It was too slow for expA184 S1 (6.4 s/step).
- **The weekly cap binds, not concurrency.** 2 sessions x 24 h = 48 h/day per account, so a whole week's 30 h can go in under a day. Two 3-GPU-h S2 seeds plus smokes can take a big share of k4's week on day 1.
- **Colab is not a fallback for Enveda.** Enveda kernels need Kaggle competition data and private Kaggle datasets, uploads above ~10 MB fail on this connection, and idle sessions are reclaimed.
- **gpu-tool contention.** If other sessions re-run the mmcqa jobs after the reset, they fill rafiurrahman01 first and then rhrh (account 2), before k4. That can take one or both of rhrh's sessions and some of its quota.

### Gaps
- abrarbangladesh's current status is unknown.
- It is unknown whether IN SHA ALLAH001 has accepted the Enveda rules (needed for `competition_sources`) and whether it could read the private datasets.
- T4 x2 quota billing (1:1 or 2:1) is unverified.
- Kaggle CPU session limits beyond "5 sessions total" are unverified.
- The deadline times come from the project's HANDOFF summary. I did not re-check them on the competition page.

---

## Q4. Inference-time headroom (runtime per stage, GPU memory) for adding a new scorer

### Takeaway
Measured full-size runs take 9.5-12.9k s of the 32.4k s limit. The c082 lineage is projected at about 12.2-15.3k s, which leaves roughly 17-20k s (about 4.7-5.6 h) of runtime headroom.

The only logged GPU-memory peak is ICE at 4.51 GB on one 16 GB T4, and the machine has 2 T4s. Memory for a small scorer (expA184 adds ≤ 600 s) is not a constraint on the evidence. The real unknowns are the never-measured full-size time of c078b-a / c082 and silent stage fallbacks.

### Cited Findings
**Full-size run times (verified)**
- ROOT_CAUSE: "Six full-size reruns took 9,518–12,858 s out of 32,400 s, with 400/400 rows each" — [ROOT_CAUSE_2026-10-28](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/ROOT_CAUSE_2026-10-28.md).
- k4 full-size logs (IS_RERUN forced, 400 visible molecules, "Tesla T4\nTesla T4"):

  | Run | Last log time | Receipt elapsed |
  | --- | --- | --- |
  | t-c070 | 9,586 s | — |
  | t-c071 | 10,959 s | 10,825 s |
  | t-c073 | 12,702 s | 12,648 s |
  | t-c074 | 12,388 s | — |

  Sources: [t-c071 log](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/val/enveda-exp002-t-c071-d2-full-k4/enveda-exp002-t-c071-d2-full-k4.log), [t-c073 log](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/val/enveda-exp002-t-c073-d2-full-k4/enveda-exp002-t-c073-d2-full-k4.log).

**Stage timeline of t-c071 (log time stamps)**
- Engine-1 and library setup run to about 3,185 s. "+ PubChemLite CC0 356,820 new structures" appears at 161 s.
- PubChem `pc_runner done 400 3420s`, at about 200 s per 25 molecules, logged at 6,613 s.
- NETSW and pool work run to about 8,100 s.
- The ICE stage starts at about 9,557 s and GL at about 10,200 s. The metric/fusion verification follows at about 10,523 s.
- The receipt reads 10,825 s.
- Source: [t-c071 log](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/val/enveda-exp002-t-c071-d2-full-k4/enveda-exp002-t-c071-d2-full-k4.log).

**GPU memory**
- t-c073 full size: ICE 1,485 s on cuda, 371 molecules, `max_mem_gb` 4.51. GL 658.5 s, `max_mem_gb` 0.35 — [t-c073 log](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/val/enveda-exp002-t-c073-d2-full-k4/enveda-exp002-t-c073-d2-full-k4.log).
- The c078b-a smoke: ICE `max_mem_gb` 3.81. The N78 neural stage handled 12 molecules in about 7 s of log time (receipt at 1,371 s, N78 marker at 1,378 s) — [c078b-a log](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/val/enveda-exp002-c078ba-c064b-nrr/enveda-exp002-c078ba-c064b-nrr.log).

**PubChem stage and child-082 projection**
- The PubChem subprocess timeout is `timeout=4 * 3600` in cell 33. The expA182 gate used half of it (7,200 s) — [c082 notebook](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/EXP/EXP002/kernels/c082_c078ba_pcn15k/enveda-exp002-c082-c078ba-pcn15k.ipynb), [D-2026-10-29-06](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md).
- PubChem stage measured at 2,795 s for 400 molecules (80 s logits + 2,715 s probing). PC_N1 = 15,000 was modelled at x1.68-2.06, i.e. 4,554-5,584 s; full runs "would become about 11.4k–16.6k s" — [CLASSMIX_RECALL_2026-10-28](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/CLASSMIX_RECALL_2026-10-28.md).
- child-082 projection: PubChem 5,099-6,423 s; whole kernel "9,600-12,700 s + ~2,600 s <= 20,000 s" — [D-2026-10-29-08](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md).

**New-scorer headroom and known blind spots**
- expA184 overlay: fragments plus graphs for about 10k candidates take 1-2 min CPU; scoring takes under 1 min on GPU or at most 10 min on CPU. "That adds at most 600 s to today's 9.5-12.9k s runs" — [NEURAL_ISOMER_PLAN §5](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/NEURAL_ISOMER_PLAN_2026-10-28.md).
- The child gate requires ≤ 25,000 s on a k4 full-size dry run — [D-2026-10-28-05](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md).
- Unverified risks — [ROOT_CAUSE_2026-10-28](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/ROOT_CAUSE_2026-10-28.md):
  - "the hidden-run wall time has never been measured";
  - the neural, ICE, GL and N1 stages fall back silently on exceptions (`_n78_strict = not IS_RERUN`);
  - the health print is unreliable.
- The t-c073 log shows that last point directly: "CLAW STAGE HEALTH | ICE NOT RUN | GL NOT RUN" next to "ice=371 gl=366" — [t-c073 log](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/val/enveda-exp002-t-c073-d2-full-k4/enveda-exp002-t-c073-d2-full-k4.log).
- The c078b-a neural stage did run on the scored hidden run: c078b-a scored 0.466 while c064b r3 scored 0.465, and a fallback would have matched c064b r3 exactly — [HANDOFF 28 Oct 16:45](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md).

### Inferences
- **Runtime headroom:**

  | Item | Seconds | Note |
  | --- | --- | --- |
  | child-082 full-size estimate | ~12,200-15,300 | |
  | Headroom to the 32,400 s limit | ~17,100-20,200 | about 4.7-5.6 h |
  | Headroom to the nis child's 25,000 s gate | ~9,700-12,800 | |
  | expA184 overlay cost | ≤ 600 | uses under 5 % of the headroom |

- **GPU memory:** during ICE one T4 has at least ~10-11 GB free. Other stages' memory was never logged.
- **No full-size c078b-a / c082 run exists.** If the 15k PubChem stage ran past its 4 h timeout on the hidden test, the channel would silently degrade to base lists, and the submission would still score. A k4 full-size timing dry run of c082 (about 3.5-4.3 GPU-h) is the only direct check. None is armed and no k4 copy of c082 exists.

### Gaps
- No RAM figures.
- No full-size N78 time.
- No GPU memory for the engine-1, FPNet or PubChem-logit stages.
- No hidden-test wall time.
- The Kaggle scoring hardware for reruns is not documented in the repo.

---

## Q5. Submission logistics (cap, scripts, queue, hold files, final-2 policy)

### Takeaway
The queue is empty. The hourly gated submitter will submit whatever the three chains queue: at most child-082, child-078b-c and child-076 on 31 Oct, leaving at least 2 of the 5 daily slots free. Nothing has been submitted since 28 Oct 07:48 UTC.

Final picks are a robust A plus a bold B, chosen and logged by the team before 14 Dec 23:59 UTC. Kaggle must never auto-pick, and a sub-1-molecule public reading never changes a pick on its own.

### Cited Findings
**The submitter**
- `daily_submit.sh` runs from Task Scheduler "EnvedaDailySubmit" every hour at :04, through hidden wscript — [daily_submit.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/daily_submit.sh), [daily_submit.cmd](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/daily_submit.cmd); live `schtasks` at 09:35 UTC showed next run 16:04 Dhaka, last result 0. Each run:
  1. Counts today's (UTC) submissions with the official CLI.
  2. While the count is below 5, pops the queue head and runs `submit_gate.py`.
  3. Submits the kernel version, using `kg_rhrh.sh` for rhrh-owned kernels.
  4. On a gate fail, moves the line to `submit_queue_failed.txt`. On a CLI error, puts the line back at the head and retries next hour.
  5. Resubmits Kaggle "system error" submissions once.
- `submit_gate.py` checks three things: `splits/FROZEN` exists; EXP_SUMMARY has no "CV↑ / own-public↓" pattern; submissions today are below `daily_submit_limit`, which is 5 in config.yaml (D-2026-10-17-01) — [submit_gate.py](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/submit_gate.py), [config.yaml](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/config.yaml).
- `smoke_check.sh` writes `queue_line.txt` with the kernel's current version and never queues by itself. k4 runs are dry runs and never get a queue line (D-2026-10-22-11) — [smoke_check.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/smoke_check.sh).

**Queue and hold files at 09:30 UTC**
- `submit_queue.txt` has 0 lines.
- Hold files:

  | File | Lines | Content |
  | --- | --- | --- |
  | `_knobs` | 8 | c012 alpha / stau / krr / fusen / relpromo, 13 Oct |
  | `_net` | 2 | c073, c074 |
  | `_arbiter` | 4 | |
  | `_spectraforge` | 2 | |
  | `_old_probes` | 3 | |
  | `_c022`, `_c027`, `_c028`, `_e2deep` | 1 each | |
  | `submit_queue_killed_gate.txt` | 3 | c017, c018, c019 |
  | `submit_queue_failed.txt` | 0 | |

  Source: [reports/](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/).

**Submission history (official CLI, 09:30:42 UTC)**
- The CLI returned the latest 50 rows. The last five were the 28 Oct probes, 07:31-07:48 UTC: lean-V0 0.015, lean-V2 0.027, SWAP12 0.264, R2 0.031, R3P 0.016.
- 5 per day were used from 20 to 28 Oct (6 on 24 Oct, including a system-error resubmit). There were none on 29 or 30 Oct.
- Best public is 0.466, from child-078b-a.
- Source: [competition submissions](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/submissions), via `kaggle competitions submissions --csv`.
- "1 molecule = 0.0079" (N_public = 127, verified); the public SE of a difference is about 0.016 — [HANDOFF 28 Oct 13:50 and 24 Oct 15:00](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md).

**Laptop availability**
- 26 Oct submits went out at 06:50 UTC (laptop off 22:40-06:49 UTC). The 28 Oct slate went out late (07:31 UTC). The note reads: "Keep the laptop awake around 00:00 UTC" — [HANDOFF](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md), [daily_submit.log](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/daily_submit.log).
- The 30 Oct 13:04 Dhaka (07:04 UTC) hourly run is missing from `daily_submit.log`.

**Final-2 policy** — [PRIVATE_LB_POLICY_2026-10-16](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/PRIVATE_LB_POLICY_2026-10-16.md)
- Up to 2 final submissions; if none is selected, Kaggle auto-selects.
- Picks are decided in the last week and "logged in DECISION_LOG before 14 Dec 23:59 UTC; never left to Kaggle".
- Pick A is the best-validated full stack. Pick B is the strongest candidate whose lists differ most from A. Never pick two near-identical lists.
- Rank-1 rules may enter Pick A only at d >= +4 public molecules, and Pick B at d >= +2.
- The memory note says to judge by private, report both boards, and pick a robust A plus a bold B — [memory enveda-private-lb-first](file:///C:/Users/Rafi/.claude/projects/C--Users-Rafi-Desktop-ENVEDA-CASMI/memory/enveda-private-lb-first.md).
- GOLD_PLAN §3 adds: never pick c060b or the child-016…019 gate variants; never let Kaggle auto-pick; a single public reading under 1 molecule never changes a pick — [GOLD_PLAN_2026-10-28 §3](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/GOLD_PLAN_2026-10-28.md).
- Submissions come only from rafiurrahman01 and rhrhrhrhrh (D-2026-10-28-04) — [DECISION_LOG](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md).

### Inferences
- **Slots on 30 Oct:** today's 5 slots will go unused, since nothing is armed to be queued before 23:59 UTC.
- **Slots to the deadline:** 31 Oct to 14 Dec is 45 submission days, so at most 225 slots.
- **Day-1 submit timing** (laptop awake, smokes pass):

  | Line | Queued (UTC) | Submitted (UTC) |
  | --- | --- | --- |
  | child-082 | ~00:40-00:55 | 01:04 run |
  | c078b-c | ~00:45-01:20 | 01:04 or 02:04 run |
  | child-076 | ~02:05-02:20 | 03:04 run |

  - Public scores follow about 4.7 h after each submit, plus about 0.5-0.8 h for child-082's longer PubChem stage. That puts readings at roughly 05:45-08:00 UTC (11:45-14:00 Dhaka).
  - From child-082's score onward (if it scores without error), c082-based children are allowed under D-2026-10-29-08.
- **Final picks from the current rules:** Pick A moves from c078b-a to child-082 (D-2026-10-29-08). Pick B's ordering in GOLD_PLAN §3 is out of date (expA181 FAIL, c082 base), and a refreshed DECISION_LOG entry is needed before December.

### Gaps
- The hidden-rerun duration for the c082 lineage has not been measured. The 4.7 h figure is from 17 Oct.
- Whether a submission made shortly before 14 Dec 23:59 UTC is still scored after the deadline was not checked against the competition rules.

---

## Q6. Operational risks

### Takeaway
1. **Laptop availability at the reset.** The reset falls at 06:00 Dhaka. The laptop was off or asleep for about 1.5 h this morning and for about 8 h on 26 Oct.
2. **HANDOFF's supervisor note is out of date.** The supervisor now running was launched by the EnvedaWatchdog task, not by a session.
3. **No automatic retry after a smoke-output download failure.** The c082 chain exits after one failure, with nothing queued.
4. **Unmeasured S1 step rate on a T4 against a 0.5 h cap.**
5. **Contention for rhrh sessions** from other projects' gpu-tool jobs.

Colab is not a fallback, and the stale k4 t-c076 copy is not armed.

### Cited Findings
**Supervisor**
- Process tree at about 09:35 UTC (PowerShell `Win32_Process`; `schtasks /query /v`):
  - The running supervisor is bash PID 7964 (MSYS pid 1066), created 14:08:52 Dhaka (08:08:52 UTC).
  - Its parent is `wscript.exe` PID 8476, running `run-hidden.vbs ... bash.exe -l .../scripts/supervisor.sh`. That is exactly the EnvedaWatchdog action.
  - EnvedaWatchdog shows "Running", repeats every 10 min, and its last result is -2147020576.
- [HANDOFF 30 Oct](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md) still says the supervisor "runs as a background task of the 30 Oct Claude session (pid 15704)". That is out of date:
  - pid 15704's last "alive" check was 06:38:51 UTC;
  - no log line appears from 06:39 to 08:08 UTC;
  - then "supervisor: started (pid 1066)" at 08:08:58 UTC;
  - source: [post_reset_push.log](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/post_reset_push.log).
- The heartbeat `supervisor.beat` (content 1066) was refreshed at 15:32:43 Dhaka (09:32 UTC) — `stat`.
- Earlier failures — [HANDOFF 30 Oct](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md):
  - A Task Scheduler-launched supervisor "hangs right after logging 'started'".
  - Running `watchdog.sh` by hand started EnvedaCh_* chain tasks whose processes died.
  - The procedure if the session ends: delete a stale `supervisor.beat`, start the supervisor, check `ps -ef | grep _after.sh` for duplicates.
- From memory — [laptop-restart-kills-chains](file:///C:/Users/Rafi/.claude/projects/C--Users-Rafi-Desktop-ENVEDA-CASMI/memory/laptop-restart-kills-chains.md), [taskstop-leaves-orphans](file:///C:/Users/Rafi/.claude/projects/C--Users-Rafi-Desktop-ENVEDA-CASMI/memory/taskstop-leaves-orphans.md):
  - Reboots and session restarts kill chains.
  - Closing a console ends attached processes with 0xC000013A. The old EnvedaChains task's last result is -1073741510 = 0xC000013A.
  - Expired Monitor tail/grep processes are left as orphans.
  - TaskStop kills only the wrapper, so duplicate chains can double-push and fight for the 2 GPU sessions.
  - Never edit a script while a copy of it is running.
- The running chains read their scripts from the working tree. `scripts/c076_c078bc_after.sh` and `scripts/smoke_check.sh` have uncommitted edits — `git status` at session start.

**Smoke failures**
- Transient output-download failures have failed healthy smokes (c064b and c066 on 24 Oct; c078b-a "missing csv/log" at 26 Oct 16:22 UTC, re-run by hand at 16:57 UTC). smoke_check retries the download 3 times — [smoke_check.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/smoke_check.sh), [post_reset_push.log](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/post_reset_push.log), [HANDOFF 26 Oct](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md).
- smoke_check fails on any of these — [smoke_check.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/smoke_check.sh):
  - the kernel is not COMPLETE within the wait cap;
  - csv or log is missing;
  - a marker is missing;
  - the log contains "PubChemLite CC0 skipped" or any "Traceback";
  - the csv is wrong (needs 400 rows, at most 25 candidates, no empty row, unique ids);
  - the version lookup fails.
- c082_after.sh exits 1 on a smoke failure. `run_chain.sh` then writes `.done`, so the supervisor never retries it — [c082_after.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/c082_after.sh), [run_chain.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/run_chain.sh).
- D-2026-10-28-08's Gate B (top-1 differences allowed only where the base leader's neural rank >= 18) is not checked by `c076_c078bc_after.sh`. The chain queues c078b-c whenever the markers pass; smoke_check only logs the top-1 difference count — [c076_c078bc_after.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/c076_c078bc_after.sh), [smoke_check.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/smoke_check.sh).

**expA184, Colab, k4 copies and contention**
- S1 on the TPU host ran at 6.4 s/step (about 13 h for 2 epochs) and was cancelled at 5,596 s. Colab upload failures and a reclaim also happened — [D-2026-10-30-01](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md), [HANDOFF 30 Oct](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md).
- A k4 dev pass on the TPU host took about 10.5 min (reserve 23 min) — [s1-cpu log](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/val/nis/enveda-exp184-s1-cpu/enveda-exp184-s1-cpu.log).
- The stale k4 copy `t_c076_c064b_r2_r3_k4` (25 Oct, pre-fix) is not armed. "k4 copies were not rebuilt" — [HANDOFF 28 Oct Codex](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md).
- At 09:22-09:35 UTC another Claude session was running a `gpu.cmd pull` loop for blp smokes. The mmcqa GPU jobs are `not_started`. The gpu tool's account order puts rhrhrhrhrh second — `ps`, `gpu.cmd status`, [gpu tool PLAN.md](file:///C:/Users/Rafi/tools/gpu/PLAN.md).

### Inferences
- **Code -2147020576** is 0x800710E0 ("request refused"). That is the usual Task Scheduler result when a trigger fires while the previous instance is still running. Here the instance is the live supervisor, so the backup trigger is effectively paused while it lives.
  - If this supervisor dies, its wscript instance ends and the next 10-min trigger should start a new one. That is what happened at 08:08 UTC today.
  - The chains were started with `nohup` and are not bound to the supervisor, so a supervisor death alone should not kill them.
- **Laptop asleep or offline at 00:00-00:30 UTC (06:00-06:30 Dhaka).** All pushes, smoke checks and submits wait until wake. The precedents are about 7 h on 26 Oct and about 1.5 h on 30 Oct. A shift of more than about 3 h pushes the day-1 scores into the Dhaka evening.
- **A c082 smoke-download failure** leaves child-082 unqueued until someone re-runs `smoke_check.sh` and appends the queue line by hand. For c078b-c, the same failure is logged and the chain moves on to t-c076.
- **Concurrent rhrh demand** from the gpu tool (other projects) or by hand can starve t-c076 and child-076 of sessions. It also delays the c078b-c queue line, which waits behind the t-c076 push.
- **If S1 is cap-truncated** and KILLs on under-trained weights, the registered rule says the line stops with no retuning. The data loader and the GPU step rate are the deciding unknowns.

### Gaps
- No direct evidence on whether this laptop wakes for scheduled tasks; Task Scheduler wake settings were not checked.
- Kaggle T4 machine vCPU and RAM for the S1 data loader are not recorded in the repo.
- I did not check whether other projects' sessions plan to re-run their not-started jobs right after the reset.
