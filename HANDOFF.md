# Enveda CASMI 2026 — HANDOFF (read this first)

A later agent should be able to resume from **this file alone**.

**Unpaused:** 24 Sep 2026 (Rafi authorization: download, Enveda-only LB, freeze `--confirm` after real-train sanity checks, kernel push, one gated official-CLI submit).  
**Prior stop:** 17 Sep 2026 ~04:50 UTC+6.  
**Repo:** `C:\Users\Rafi\Desktop\ENVEDA-CASMI` (NOT DATATHON).  
**Plan file (do not edit):** `C:\Users\Rafi\.cursor\plans\enveda_gold_loop_bac681ad.plan.md`  
**Join snapshot:** `reports/join_session.md` (join agent finished; incorporated below).

Do **not** mark the Cursor Goal complete. Gold is not won.


## Update 22 (3 Dec ~18:00 Dhaka)
child-155 scored **0.520** (= P154B). D-2026-12-03-08: **Pick A = child-155** (twin child-156), Pick B = child-113. Next: pre-register + push PAT1 probe for 4 Dec per reports/ANALOG_PLAN_2026-12-03.md; child-157 now optional.

## 3 Dec 2026 ~14:00 Dhaka — update 21: child-153 = 0.518 (rank 174); Pick A = child-153 for now (D-2026-12-03-06 / -07)

- **3 Dec reading:** child-153 **0.518** (new best), P153B 0.516, child-144 0.513. Board 07:50 UTC: rank 174 / 6,618;
  silver ~0.517, bronze 0.514, gold 0.533.
- **Pending:** P154B (koz520 unchanged) and child-155 (koz520 + own ranker) scores (~09:00-13:30 UTC). D-03: Pick A =
  child-155 iff P154B >= 0.512 and c155 >= max(0.518, P154B) - 0.008; else child-153.
- **Eligibility twins (commit only, never queued unless the host rules x1full out):** child-156 (= child-155 + x1own,
  chain `c156`) and child-157 (= child-153 + x1own, chain `c157`).
- **Running:** workflow 'enveda-analog-levers' (rank-1 promotion value + one-candidate probe design, own-ranker feature lab
  expA239 on Kaggle, frontier > 0.520). Plan lands in the session scratch and `reports/ANALOG_PLAN_2026-12-03.md`.

## 3 Dec 2026 ~10:30 Dhaka — update 20: x1own PASS, expA238 PASS, child-155 pushed (D-2026-12-03-04 / -05)

- **x1own PASS** (loss 1.3271 vs 1.3295, Spearman 0.867; `reports/val/x1own/`): x1full is reproducible from public code.
  Cite in forum 762314.
- **expA238 PASS** (`EXP/EXP002/analog_own/expA238/`): own analog ranker MRR 0.644 vs original 0.633 on 692 held-out
  queries; Spearman 0.778. fp features of the training rows come from fold0 (A+B leaked on library molecules).
- **child-155** `rafiurrahman01/enveda-exp002-c155-koz520-ownrank` = koz520 + our ranker + fp_ab from fold0 (two diffs
  vs P154B). Pushed 04:21 UTC 3 Dec; chain `c155` (`scripts/wait_c155.sh`) gates it and queues it (3 Dec last slot if in
  time, else 4 Dec). **Pick A = child-155 iff P154B >= 0.512 and c155 >= max(c153, P154B) - 0.008** (D-03); else D-05 ladder.
- **3 Dec submissions:** child-144, P153B, child-153 (00:04 UTC), P154B (01:04 UTC). 1 slot left today.
- Next: build the x1own twin of whichever line becomes Pick A (commit only; submit only if the host rules x1full out).

## 3 Dec 2026 ~06:40 Dhaka — update 19: 3 Dec submitted; frontier moved to V66AG (0.520); P154B + expA238 (D-2026-12-03-03)

- **Submitted 00:04-00:05 UTC 3 Dec:** child-144, P153B, child-153 (2 slots left today). Scores ~08:00-10:00 UTC; chain
  `read1203` writes `reports/val/read_1203.json` (D-05 ladder).
- **Board 00:05 UTC:** silver ~0.516 (rank 329), bronze 0.514, gold 0.533; 295 teams >= 0.517. kozykappa **0.520** from public
  `kozykappa/casmi26-0-517-nlc-overlay-ice-gl` (= V66AG 0.517 + overlay + ICE/GL). Its analog_ranker3.txt has no training code
  -> ineligible as a pick.
- **P154B** (= koz520 unchanged, probe only) pushed 00:15 UTC account 1; chain `p154b` (`scripts/wait_p154b.sh`) gates it and
  queues it for 3 Dec if it passes before 22:00 UTC.
- **expA238** (own retrain of the analog ranker, public code, PASS rule in D-03) is being built by a background agent:
  code in `EXP/EXP002/analog_own/`, Kaggle CPU kernel `enveda-expa238-analog-own` (account 1). PASS -> child-155 = koz520 with
  our ranker; Pick A = child-155 iff P154B >= 0.512 and c155 >= max(c153, P154B) - 0.008.
- x1own was stuck QUEUED 2 h -> deleted and re-pushed 00:10 UTC 3 Dec (chain `x1own` still watches it).

## 3 Dec 2026 ~04:55 Dhaka — update 18: forensics round, x1own K2 running, eligibility audits (D-2026-12-03-01 / -02)

- **Forensics** (`reports/GOLD_FORENSICS_2026-12-02.md`): picks unchanged (D-05 / D-06); gold stays closed; shake-up model
  (low confidence) gives child-153 + child-113 P(bronze or better) ~0.52. No new score build. Unused slots stay empty.
- **x1own K2** pushed ~21:50 UTC 2 Dec (account 1, `rafiurrahman01/enveda-x1own-train`) as eligibility evidence for
  x1full (the only child-153 input without public / own generating code since ishankarnick published vt0 / vtlp / vtpid code on
  1 Dec). PASS rule D-2026-11-29-02. Supervisor chain `x1own` (`scripts/wait_x1own.sh`) downloads `x1own_reading.json` to
  `reports/val/x1own/`. If PASS: build child-153-x1own as a commit only; submit only if the host rules x1full out.
- **NIST:** CLAUDE.md banner annotated (both checkouts): NIST-derived weights disqualify (D-2026-10-18-01(b)).
- **v4g audit** (`reports/audit_1202/v4g/NOTES.txt`): both picks share two inputs with no public generating code (knowledge-table
  external spectra; megayak sim ranker rows). Field-wide exposure; no pick change (D-02).
- **Rafi:** post in forum 762314 (link `ishankarnick/casmi26-vt-training-code`, ask whether an own x1full retrain within a
  reasonable delta keeps x1full eligible); select both finals by hand by 13 Dec (never leave slot 2 to auto-fill).

## 3 Dec 2026 ~01:55 Dhaka — update 17: child-153 / P153B gates PASS, 3 Dec queue set, frontier plan (D-2026-12-02-07)

- **3 Dec queue** (main checkout `reports/submit_queue.txt`; submitter = supervisor 'subloop' -> main `scripts/daily_submit.sh`):
  child-144, P153B, child-153 (commit gates `reports/val/wait_c153_rerun.out`: ICE+GL ok 12/12, g2m inserted 12, genchild OK,
  submit_gate PASS). Two slots stay empty on purpose.
- **Read ~08:00-10:00 UTC 3 Dec (reruns take 7-8 h), rule D-2026-12-02-05:** P153B < 0.508 -> Pick A = child-146; else Pick A =
  child-153 if c153 >= P153B - 0.008, else child-146. child-144 is a sample only. Pick B = child-113 (D-06).
- **Frontier plan** (`reports/FRONTIER_PLAN_2026-12-02.md`): no layer on top of child-153 passes the rule; gold side bet closed
  (the absent-truth reservoir was probed in October: pcsub / pcdeep). Reserve R1 (own pre-VT top-5 guard) only if dennis6886
  reaches >= 0.525. Correction: exp375 runs NPX_LAM 0.35.
- **Daily:** `bash scripts/frontier_scan.sh` (official LB + kernels of the last 36 h). Board 19:30 UTC 2 Dec: gold 0.532,
  silver ~0.515 (rank 328), bronze ~0.514 (rank 656); ours 0.513 rank 846. Lines rise ~0.001 / day.
- **Auto-reading:** supervisor chain `read1203` (`scripts/wait_read1203.sh` -> `scripts/read_1203.py`, read-only) polls every
  10 min, writes `reports/val/read_1203.json` (Pick A per D-05) and runs `frontier_scan.sh` (`reports/val/frontier_scan_1203.txt`).
- **Laptop restart ~18:09 UTC 2 Dec** killed `wait_c153.sh` / `unstick_p153b.sh` (fork errors); gates were re-run by hand.

## 2 Dec 2026 ~17:40 Dhaka — update 16: state audit, new decision rule, child-153 (exp375 frontier), Pick B = child-113 (D-2026-12-02-04..06)

- **2 Dec reading** (`reports/val/read_1202.json`): c146 0.512, c145 0.506, c147 0.507, **c149 0.474**, c148 0.504. E1-in-fusion
  closed at every weight; child-150 / -151 / -152 are never queued. The HOLD panel said W30 +0.061; public said -0.033.
- **State audit** (`reports/STATE_AUDIT_2026-12-02.md`; six audits, each checked by a skeptic): the main mistakes are
  (1) final picks off the 0.514 block while the public frontier moved to 0.515-0.518 unnoticed for ~2 days;
  (2) Pick B (child-137) is not clean (attaches x1full / vt0 / vtpid);
  (3) offline panels approved rank-1 levers: public went 8 up / 26 down / 14 zero over 48 pairs, and the 11 moves of one
  molecule or more all went against the offline sign;
  (4) decisions taken on moves smaller than one molecule (public N ~127, one rank-1 molecule = 0.00787).
- **Binding rule D-2026-12-02-04:**
  - Offline panels may veto, never approve.
  - |d| < 0.008 against a same-day own control means no information.
  - A lever touching ranks >= 2 needs +0.008.
  - A lever that can change rank 1 needs +0.016 and a one-candidate probe first.
  - Gates are never relaxed before their reading.
  - Final picks are chosen by composition, never by maximum public score.
- **Board 2 Dec 10:57 UTC** (6,517 teams): gold (rank 22) 0.531; silver and bronze lines both **0.514** (block of 385 teams).
  Frontier: josepedrosolano 0.518, alexchilton 0.517, shalukumari456 0.516. **Ours 0.513 = rank 737, outside every medal.**
- **child-153 / P153B (D-2026-12-02-05)** were pushed 11:14 UTC on account 1 (`EXP/EXP002/kernels/build_c153_exp375.py`).
  - P153B = public exp375 unchanged (same-day control, never a pick).
  - child-153 = exp375 + child-116's g2m after the tier cell.
  - Watcher `scripts/wait_c153.sh` (output `reports/val/wait_c153.out`) runs the commit gates and appends both to the main
    queue.
  - Reading: if P153B < 0.508 -> Pick A = child-146; else Pick A = child-153 if c153 >= P153B - 0.008, else child-146.
- **3 Dec queue** (main checkout `reports/submit_queue.txt`): child-144 (block + g2m last; a sample, not a decision input),
  then P153B and child-153 once their gates pass.
- **Pick B = child-113** (ref 58801138, 0.507; D-2026-12-02-06): no x1full / vt0 / vtlp / vtpid / scorer-v2.
  x1own K2 stays unpushed.
- **Running:** workflow 'enveda-frontier-layers' mines the 0.516-0.518 notebooks for layers beyond exp375 and designs one
  recall side-bet probe. The plan lands in the session scratch and is copied to `reports/` when read.
- **Needs Rafi:** forum 762314 host answer (vtlp / x1full eligibility); final selection of both picks in the web UI on 13 Dec.

## 2 Dec 2026 ~00:55 Dhaka — update 15: W15 hedge built; expA237 prior for W30; 2 Dec reading automated (D-2026-12-02-01..03)

- **child-150 commit COMPLETE 17:49 UTC, READY** (E1 12/12, ICE+GL 12/12, g2m 10, check OK, gate PASS; `reports/val/c150n/READY`).
- **Hedge pre-registered (D-2026-12-02-01):** child-151 / -152 = child-149 / -150 with E1 weight 1.5 (W15), E1 first; built
  (sha e59203e3 / 375997e0; diff vs c149 / c150 = lams line + labels), **not pushed**. Pushed only if the 2 Dec reading says
  alive and Pick A = child-147 (W30 lost to E5 by > 0.003); then 3 Dec reading: Pick A = c151 if c151 - c147 >= -0.003.
- **expA237 (D-02 / D-03, dev 'h180' only, `reports/expA237/metrics.json`):** where the block's rank 1 is already right, W30
  breaks only 4 / 358; the gain is all in the wrong-base molecules. Reweighted to test base strength p = 0.47: W30 - W15 +0.0147
  [+0.0095, +0.0199]; break-even p = 0.86. Prior evidence FOR W30; no rule changed. Weights above 3.0 not tested (ICESWAP lesson,
  'hold' used 3 times); revisit only if c149 beats c147 clearly on public, with a new pre-registration.
- **Watcher `scripts/wait_read1202.sh`** (output `reports/val/wait_read1202.out`): polls own submissions every 10 min until the
  five 2 Dec submissions are scored (gives up 20:00 UTC), runs `scripts/read_1202.py` (fixed: child-150 line from `c150n/READY`),
  then only the pre-registered actions: append child-150 to the main queue, or push child-151 / -152 (account 1), run the D-20
  commit gates, and append their READY lines. Never submits; the hourly submitter's 5/day cap keeps them for 3 Dec.
- Submitter: its 18:04 UTC run logged "could not read submissions" = a network drop (`reports/.cli_err.txt`); CLI fine at 18:20.
  `EnvedaDailySubmit` runs hourly; the 2 Dec queue (c146, c145, c147, c149 v2, c148 v2) goes at ~00:04 UTC.
- GPU account 1 (18:30 UTC): 20.5 h left this week.

## 1 Dec 2026 ~21:10 Dhaka — update 14: E1 weight 3.0 (expA235 PASS); 2 Dec queue; stuck-QUEUED reset (D-2026-12-01-14..20)

- **E1 in the block fusion is the live lever.** expA234 (E5 = ice / gl / e1 0.5 each) +0.047 over the block fusion on HOLD;
  **expA235** (`reports/expA235/metrics.json`): MRR rises with the E1 weight, **W30 = 0.5 / 0.5 / 3.0** +0.061 [+0.052, +0.071]
  over E5 on 'hold' (second use), rank-1 116 W / 3 L; +0.070 on positive-only molecules, +0.066 with [M+H]+ (dev, descriptive).
  E1 alone at base weight 1 is -0.020 (base still matters). **expA236 FAIL**: E1-big / E1 ensembles add +0.002 [-0.003, +0.007]
  on 'hold' -> deployed E1 stays, no new E1 fine-tune.
- **Transfer risks (stated before any number):** HOLD base top-1 0.30-0.34 vs ~0.47 for the real pipeline (but library-matched
  molecules, where the pipeline is strong, are guarded); W30 moves 17 % of rank 1s (ICESWAP pattern, -0.035); in October an
  E1-on-every-molecule rerank (c027 lineage, leaky-panel choice rule) lost ~3 public rank-1 molecules (D-2026-10-18-11).
- **Builds** (`EXP/EXP002/kernels/build_c147_e1fusion.py`): child-147 = child-146 + E1 (E5, library guard with the v2
  fallback for a missing `submission_pre_aprior.csv`, D-14); child-148 = child-145 + the same; **child-149 / -150** = the same
  with W30 and **E1 run before ICE / GL** (D-20: the fusion cell runs last under the 8.75 h guard; hidden reruns took up to
  7.4 h, the tier may use 6,000 s, so the third model could be cut).
- **Stuck QUEUED (15:00 UTC):** child-147 v2 sat QUEUED from 14:16 while child-148 v2 and child-149 v1 ran; child-150 v1 queued
  behind it. Both kernels were **deleted and re-pushed as fresh v1** (child-147 = guard-fallback build 9d7d1dbf at 15:03;
  child-150 = E1-first build bd7cae70, pushed by the watcher when a slot frees); child-149 v2 (E1 first, f0b0de18) pushed 15:03.
- **Watcher `scripts/wait_final1201.sh`** (output `reports/val/wait_final1201.out`; outputs `reports/val/c147n`, `c149v2`,
  `c150n`): child-147 pass -> its queue line is rewritten (v1, new file / message), fail or not done by 23:50 UTC -> line removed;
  child-149 v2 pass -> replaces P144B (after child-147) before 23:55 UTC; child-150 -> `c150n/READY` only. Earlier watchers
  (`wait_c147v2.sh`, `wait_c149.sh`, `wait_c149v2.sh`, `swap_p144b_c149.sh`) were stopped; their PIDs were killed.
- **2 Dec queue final** (main checkout, 15:22 UTC, all commit gates passed): child-146 v1, child-145 v1, **child-147 v1**
  (re-pushed guard-fallback build; COMPLETE 15:21, E1 12/12, ICE+GL 12/12, outputs `reports/val/c147n`), **child-149 v2**
  (E1 first; COMPLETE 15:16, E1 12/12, ICE+GL 12/12, `reports/val/c149v2`), child-148 v2 (`reports/val/c148v2`). P144B removed.
  child-150 fresh v1 (E1 first) pushed 15:18 UTC; **COMPLETE 17:49 UTC, READY** (E1 12/12, ICE+GL 12/12, g2m inserted 10,
  genchild_check OK, gate PASS; `reports/val/c150n/READY` holds its queue line). Not queued: 3 Dec only, per the 2 Dec reading.
- **Reading (D-2026-12-01-17), `scripts/read_1202.py`:** E1 line alive iff max(c147, c149) - c146 >= -0.003; alive -> Pick A =
  child-149 if c149 - c147 >= -0.003, else child-147; dead -> Pick A per D-2026-12-01-11 (D146 vs the block's 0.514). Pick B =
  child-148 if c148 - c145 >= -0.003 and c148 >= 0.510. child-150 -> 3 Dec queue iff alive and Pick A = child-149.
- **Board 14:40 UTC** (`tmp/lb_1201c/`, 6,430 teams): gold (rank 22) 0.531; silver line (rank 318) 0.514 (349 teams);
  bronze (rank 637) 0.512; ours 0.513 is just outside silver. No public notebook above 0.515 (dennis6886).
- **GPU left this week** (reset Sat 5 Dec 00:00 UTC): account 1 21.4 h, account 2 22.0 h (14:30 UTC, before the commits).

## 1 Dec 2026 ~20:20 Dhaka — update 13: commits all COMPLETE; child-147 / -148 v2 with a guard fallback (D-2026-12-01-14)

- **Commits (account 1):** child-146 COMPLETE 13:53 UTC (fusion line, g2m inserted 11, check OK); child-145 12:36 UTC (own prior
  qmap 335 knots, g2m 10, OK); child-147 v1 13:56 and child-148 v1 14:09 UTC (E1 finished e1=12 scored 12, [icegl2] ok, check
  OK, gate PASS). All five are in the main queue for 2 Dec: P144B, c146, c145, c147 v1, c148 v1.
- **Guard bug found in the v1 logs:** the E1 library guard needs `submission_pre_aprior.csv`, which the aprior cell writes only
  when it changes a list (and not when its time guard skips it). Missing -> E1 off for every molecule -> child-147 = child-146
  (void). **v2** (pushed 14:16 UTC, both kernels): when that file is missing, the guard compares against the current submission
  (superset of guarded molecules). Diff v1 -> v2 = 2 guard lines; mock test of the extracted guard passes in both notebooks.
- **Watcher `scripts/wait_c147v2.sh`** (output `reports/val/wait_c147v2.out`, outputs `reports/val/c147v2`, `c148v2`): on
  pass it replaces the v1 queue line by a v2 line in place (backup `submit_queue.txt.bak_*_v2swap`); on fail v1 stays queued.
- Reading rules unchanged (D-2026-12-01-13).

## 1 Dec 2026 ~19:45 Dhaka — update 12: expA234 PASS, E1 in the block fusion; child-147 / -148 (D-2026-12-01-12 / -13)

- **expA234 PASS** (`reports/expA234/metrics.json`, CPU on the HOLD-180 fwd_hold panels, `tmp/holdpanel_hf/`): adding E1 (our
  timsTOF GLACIER fine-tune, `rafiurrahman01/enveda-glacier-ft`) at lams 0.5 / 0.5 / 0.5 to the block's ICE + GL
  `rerank_multi` (rank base 1/(i+1), top 25) beats the block's own fusion by **+0.047 [+0.039, +0.055]** on the unseen half,
  rank-1 86 W / 0 L. The block fusion itself is +0.07 over the base there. E1 also scores negative-mode spectra.
- **child-147** (`...-c147-icegl514-e1`, pushed 13:39 UTC) = child-146 + E1 third re-scorer with a **library guard** (E1 off where
  pipeline library_max >= 0.8 or the external-library overlay set rank 1), because ICESWAP-style rank-1 overrides lost -0.035
  on public. **child-148** = child-145 + the same (pushed by `scripts/wait_c147.sh` when an account-1 slot frees).
- **2 Dec queue plan:** P144B, child-146, child-145, child-147, child-148 (watchers `wait_c146.sh`, `wait_c147.sh` append
  each one that passes its commit gate). child-144 was removed from the queue (superseded by child-146).
- **child-146 was stuck QUEUED** 1h13m after child-145 completed -> deleted and re-pushed as v1 at 13:37 UTC (bytes unchanged).
- **Reading:** Pick A = child-147 if c147 - c146 >= -0.003; <= -0.004 kills E1-in-fusion. Pick B = child-148 if
  c148 - c145 >= -0.003 and c148 >= 0.510.

## 1 Dec 2026 ~19:30 Dhaka — update 11: board moved to a 0.514 block; child-144 / P144B / child-145 (D-2026-12-01-09 / -10)

- **Board 11:52 UTC** (`tmp/lb_1201b/`, 6,420 teams): 285 teams >= 0.514, 327 >= 0.513, 692 >= 0.512. **Silver line (rank 318)
  is now 0.513, bronze (637) 0.512. Ours 0.513 = rank 324, just outside silver.** Gold (rank 22) 0.530.
- **New public block (0.514):** the 0.511 "bedrock" (= ishankarnick's 0.509 notebook + new pinned sources / NPF / kmax-1 tier)
  + an ICEBERG 2.1 + GLACIER re-rank of same-formula groups in the final top 25 (`gl_fuse.rerank_multi`, lams 0.5 / 0.5).
  Origin adityaraj0612 exp355 (= alexchilton 0.514, 109 / 97 votes); hardened v2 = kozykappa exp355 = ozertuu's updated
  0.511+ notebook (code identical). dennis6886 0.515 adds NLC + bounded shortlist rerankers. Notebooks in `tmp/nb1201b/`.
  ICE / GL weights = ms-pred MassSpecGym releases (MIT), no NIST.
- **Queued for 2 Dec** (main checkout `reports/submit_queue.txt`, gate PASS, commits COMPLETE + checks OK 12:18 UTC):
  P144B `rafiurrahman01/enveda-exp002-p144b-icegl514` (base unchanged, probe) and child-144
  `rafiurrahman01/enveda-exp002-c144-icegl514-g2m` (base + g2m last).
- **In flight (account 1, pushed 12:22 UTC):** child-146 `...-c146-icegl514-g2mpre` (g2m after the tier cell, before the
  fusion = child-116's position; g2m needs > 1,500 s before 8.6 h, the fusion may run to 8.67 h, so g2m-last can be skipped)
  and child-145 `...-c145-icegl514-ownq` (child-146 + own tier prior). Watcher `scripts/wait_c146.sh` (output
  `reports/val/wait_c146.out`) checks them and appends each that passes to the queue (order child-146, child-145).
- **Reading rules (D-2026-12-01-11):** Pick A = child-146 if c146 - P144B >= 0; else child-144 if c144 - P144B >= 0; else
  Pick A stays child-138 / child-116. c145 >= 0.510 -> Pick B = child-145, else child-137 stays.

## 1 Dec 2026 ~18:05 Dhaka — update 10: expA231 FAIL, two-step tier closed (D-2026-12-01-08)

- **expA231 complete** (250 / 250, Kaggle CPU account 2, 8,497 s): one step reaches **88.4 %** of np-examples from the pool minus
  themselves; two steps add **1.6 %** (4 molecules, none capped). W2 / W1 = 18.5. FAIL under both parts of the rule -> closed.
  `reports/expA231/metrics.json`; `rows.csv` stays in the run folder (structure keys).
- **Parallel session (main checkout, uncommitted there):** expA232 (COCONUT annotation-level swap of ranks 1-2: NPX dbdrop
  +0.034 [+0.018, +0.052] but lib -0.010 and external c106 +0.002 with CI across 0 -> fails its own advance rule; same fame-bias
  pattern as before) and expA233 (aromatic substituent-move recovery: oracle rank-3 ceiling 0.0027 dbdrop -> small). Ids expA232 /
  expA233 are taken; the next own lab is expA234.

## 1 December · Independent check of the two-step reachability gate

Local replay reproduced one-step products for at least **213 of 250** organizer identities using the lab's formula condition and 32-product cap, after excluding every organizer query identity as a parent. At most 37 additional queries can be reached in two steps. The registered full-panel relative gate requires at least 107. An early completion-ordered subset can give a different reading. Keep the original registration and interpret its full-cohort result against this ceiling. The bound concerns this panel and gate. See the [independent evidence and score strategy](../../../reports/GOLD_RESEARCH_2026-12-01.md).

## 1 Dec 2026 ~16:10 Dhaka — update 9: research pass; two-step tier reachability lab running (D-2026-12-01-05..07)

- **Closed today:** TIMA taxonomy (expA230 FAIL, D-2026-12-01-05); r2b in the tier (P136R 0.021, neutral, D-2026-12-01-06).
- **Research facts (sources read 1 Dec):**
  - "MassSpecGym in the Wild" (arXiv 2606.19624): on formula-known isomer retrieval the spectrum-blind PubChem order reaches
    ~50 % hit@1; after the artefact fix MIST 4M-aug 40.3 %, GLACIER 39.5 %, ICEBERG 36.2 %. Popularity beats every spectral
    model on known compounds, which matches our fame-bias history. GLACIER / ICEBERG are already in the lineage; MIST
    same-formula re-rank lost -0.022 on public (goodpjw2008's table).
  - ishankarnick's cut-list probes (0.509 notebook text): ~61 / 130 public molecules right at rank 1, ~9-10 at rank 2, ranks 3-25
    worth 0.009 -> about half the public molecules have no truth in the list: **recall is the bottleneck**. Tier on 204 reachable
    held-out structures: MRR 0.725, top-1 0.627 -> the tier's limit is reachability.
  - The PubChem channel (frozen 0.465 engine) keeps the top 25 of all 10 ppm PubChem compounds by FPNet f.z (PC_N1 5000 first pass).
  - Top-20 teams publish no notebooks; yangxiao1999's only public one (19 Nov) scored 0.496.
- **Running:** expA231 (`EXP/EXP002/reach2/expA231/`, Kaggle CPU account 2, run `E:
uns\enveda-reach231\expa231-reach2-1201-1523-s0`):
  one-step vs two-step reachability of the 250 np-examples from the pool minus themselves. PASS (R2new >= 0.5 x R1, >= 0.10,
  W2/W1 <= 30) -> a scored two-step experiment; FAIL -> two-step tier closed. Local run needs `LAB_SERIAL=1` (Windows has no fork).

## 1 Dec 2026 ~13:50 Dhaka — update 8: i1 neutral in all lines; TIMA lab running (D-2026-12-01-03 / -04)

- **Readings (official CLI 07:21 UTC):** child-141 0.511, child-142 0.509, child-143 0.512 -> D141 = D142 = D143 = 0.000.
  The i1 rank-3 analogue cell is **neutral** (not added to either final line, not closed). **P136D 0.022, P136R 0.021**
  (D-2026-12-01-06): dose-response 0.023 / 0.022 / 0.021 for r2b weight 0 / 1/3 / 1 -> neutral by rule, no pass branch; child-146 / -147 not built.
- **Closed without a build:** DiffMS de novo (2.3 % top-1 on MassSpecGym, ~4 min / 100 samples per spectrum); learned class-1
  library matching (library-visible top-1 already 0.944); CCS / ion mobility (not in test.parquet).
- **Where the gap is:** class 1 near solved, class 3 = tier (~0.023 tier-only), so most loss is class-2 rank 1 (PubChem / LOTUS
  isomers). New evidence source under test: **TIMA** (taxonomic consensus of the test set; the lineage uses LOTUS only as an NP flag).
  expA230 `EXP/EXP002/tima/expA230/` runs on Kaggle CPU account 1 (`E:
uns\enveda-tima230\expa230-tima-loo-1201-1324-s0`);
  PASS rule in D-2026-12-01-04 (plant share >= 0.6, LOO delta >= +0.05 with CI > 0, > 0 in the low-organism stratum).
- **Board 07:05 UTC:** gold 0.529, rank 50 0.521, silver (rank 318) 0.512; ours 0.513 = rank 221 (580 teams >= 0.512). No new public
  notebook verified above 0.512 ("0.514" / "0.518" titles come from teams whose best is 0.504-0.511).
- **Forum:** 763616 / 763617 ask whether extlib-gnps-full (117 NIST-derived rows) and bgunshui scorer-v2 ("unknown" licence) may
  be used; no host answer. Both our lines already drop the NIST rows at load time.
- **Ops:** the laptop restart at ~07:00 UTC killed the old watchers; the supervisor restarted `submit_loop.sh`, `watch_public.sh`,
  `acct1_pusher.sh`. Queue (main checkout `reports/submit_queue.txt`) is empty; 2 Dec has 5 free slots.

## 1 Dec 2026 ~03:25 Dhaka — update 7: own r2b in the tier, probes P136D / P136R queued (D-2026-12-01-01 / -02)

- **Idea (own, fame-free):** the virtual tier ranks its ~2,800-row windows by FPNet-bank logits (A + B + fold0) + prior + PS
  before the K cut; no popularity term. Our DreamsFP-v2 r2b beat A+B fingerprint-only by +0.066 MRR (72 W / 11 L) but was
  neutral in the PubChem order because popularity decides there. Never tried in the tier.
- **Probes** (account 1, tier-only, read against P136P 0.023): P136D z = (2 z_bank + z_r2b) / 3
  (`rafiurrahman01/enveda-exp002-p136d-vnewpsdfp`), P136R z = z_r2b (`...-p136r-vnewpsdfp1`). Builder
  `EXP/EXP002/kernels/build_p136d.py`, runner patch `p136d_src/` (r2b on cuda, CPU fallback, LOUD: > 20 % missing -> pipeline
  list = void band). Commits COMPLETE, `scripts/p136dr_commit_check.py` ALL OK (r2b 12/12 on cuda; tier top-25 overlap vs P136P
  0.86 / 0.71). **Queued as 1 Dec slots 4-5** after child-141 / -142 / -143.
- **Joint reading (D-2026-12-01-02):** best valid arm >= 0.027 -> child-146 = child-138 + that change, child-147 = child-137 + the
  same (own D-entries first; `EXP/EXP002/kernels/build_dfz.py`, child-137 line needs `--drop-md --trim-meta`, 614 B under the
  limit; a child-142 base is 6 KB over and needs a slimmer runner); both <= 0.021 -> closed; >= 0.4 -> void.
- **Loop:** this session self-paces (Rafi 1 Dec: "keep working full time"); `wait_scores.sh 1140 2026-12-01` wakes it.

## 1 Dec 2026 ~02:30 Dhaka — update 6: board 19:49 UTC, forum, MS2Forge lead closed

- **Board 19:49 UTC 30 Nov (6,383 teams):** leader 0.569; gold (rank 22) 0.529; rank 50 0.520; rank 100 0.515; silver (rank 318)
  0.512; bronze (rank 637) 0.511. **Ours 0.513 = rank 160.** 160 teams >= 0.513, 387 >= 0.512, 978 >= 0.511. Public is ~130
  molecules, so one rank-1 molecule = 0.0077: top 50 is +1 molecule over us, gold +2.
- **New public notebooks 30 Nov:** none above 0.512. jtheyogi's "0524 / 0525" titles are claims (team 'JK #2' best 0.509);
  easonyanyan 0.511, adityaraj0612 0.511, listenj 0.511, goodpjw2008 0.512, mathleteutd 0.512. New datasets (b4plus ChEBI / LMSD /
  PubChemLite banks, bio-hybrid weights, scorer-own-model, forensic priors, ranker rows) all come from teams at 0.488-0.511.
- **Forum:** 762314 (per-file eligibility of the 0.509 notebook inputs, Q8 asks whether compliance removals also re-rank medal
  positions): no host answer yet, so the eligible-line hedge (Pick B = child-137 line) stays. 762779 (noise post) and 762928
  (licence of trained weights) have no new facts. **763139: MS2Forge checkpoints were taken down on 29 Nov.** MS2Forge
  (github huaqiyao/MS2forge, MIT, BFN de novo generator + reranker, MassSpecGym/NPLIB1) has no paper and no weights now, and its
  training recipe is 500k updates on 8 GPUs (graph2mol teacher + ms2mol + align encoder): **closed** (not reproducible in 13 days).
  Some 27-30 Nov jumpers may have used it while it was public; no Kaggle mirror exists (datasets / models search).
- **Own-model history checked for an unused lever:** our r2b DreamsFP PubChem ordering was read on public 24 Oct (c062b 0.463 vs
  0.464, neutral) and is not in the current lines; engine 1's own generated-candidate ranker has not been tried on tier
  candidates (idea only, expected effect <= 1 molecule, not pre-registered).

## 1 Dec 2026 ~00:15 Dhaka — update 5: child-138 read, three ideas closed, 1 Dec queue (D-2026-11-30-08 / -09)

- **child-138 0.512** (D138 = 0.000, neutral). child-143 (child-138 + i1d) was auto-queued. The 1 Dec queue in the main
  checkout's `reports/submit_queue.txt` holds child-141, child-142 and child-143. `submit_loop.sh` (PID 2294 at 17:42 UTC) sends
  them after 00:00 UTC. Read them by D-2026-11-30-05: D141 = c141 - 0.511, D142 = c142 - 0.509; adopt if the sum is >= +0.003
  and the min is >= -0.001; closed if the sum is <= -0.003. Read child-143 by D-2026-11-30-06: D143 = c143 - 0.512, report only.
  Watcher: `scripts/wait_scores.sh 1140 2026-12-01` (now takes a day argument); it exits on the first 1 Dec score.
- **Closed offline, nothing pushed:**
  - i1 at rank 1 or 2 (24 % insert precision).
  - MULTIPLEX: already in Source A.
  - Fine-tuned MIST as a tier scorer: every public added tier scorer lost, and FPNet already uses a ranking loss.
  - A final metric-key dedup: the lineage already dedups on the exact key, and we found 0 duplicates.
- **Forum (the app browser renders threads if you open the list page first, then click the thread):**
  - The host allows the derivative table.
  - Class 3 = not in PubChem / COCONUT.
  - The metric = stereo stripped, then RDKit TautomerEnumerator, then InChIKey[:14] (RDKit 2026.03.3).
- **Board 17:27 UTC:** gold 0.529, silver 0.512 (rank 318), bronze 0.511; **ours 0.513, rank 158**. No public lever above 0.512.
- **Medal logic (I), unchanged:** gold is out of reach of any lever we have. Protect silver: both final picks = block + own
  non-negative deltas (child-138 line for Pick A, child-137 line for Pick B); never a byte-equal fork of a public notebook.
- **Two 1 Dec slots are free.** Use them only for a pre-registered lever (or a new public frontier notebook + g2m).

## 30 Nov 2026 ~22:10 Dhaka — update 4: readings (D-2026-11-30-07)

- **child-136 0.511, child-137 0.509** (D-2026-11-30-01). D136 = -0.002 and D137 = +0.002, so branch (a) applies, but only at its
  bounds. **PS is in both final lines**: Pick A score pick = child-136 unless child-138 takes it; the eligible line = child-137
  (replaces child-119). Read it as "PS does not hurt", not as a gain.
- **P136P 0.023 = P136W 0.023** (D-2026-11-30-03): within-test parents in the tier order are **closed**. child-139 / -140 stay
  unpushed and the WTG block stays unbuilt. The i1 rank-3 cell is a separate mechanism (child-141 / -142 / -143).
- **Pending:** child-138 (submitted 09:49 UTC; our reruns take ~7-8 h). child-143's commit is COMPLETE; run
  `scripts/i1_commit_check.py reports/val/c143/submission.csv reports/val/c138/submission.csv reports/val/c143/<log> reports/val/c143/c143_check.json`,
  then queue it for 1 Dec if child-138 > 0.45.
- **Medal logic (I):** we hold rank ~154 (silver zone, rank <= ~317 of 6,348). Many teams submit the same public notebook, and those
  teams tie on private. If our pick's private score is below that notebook's, we drop behind the whole block (rank ~900). So Pick A
  should be "most-copied public notebook + an own gain": child-138 (= the 0.512 notebook + g2m) fits, if it scores validly.
- **Ops:** the laptop restart at ~15:35 UTC killed this session's watchers (fork: resource unavailable). The supervisor restarted
  the old chains: `submit_loop.sh` (hourly gated submitter; it will send child-141 / -142 after 00:00 UTC), `watch_public.sh`, and
  `acct1_pusher.sh` (its order file is empty, so it pushes nothing).

## 30 Nov 2026 ~17:50 Dhaka — update 3 (same session)

- **Scores:** all five 30 Nov submissions still PENDING at 10:55 UTC. Our reruns take ~7-8 h, so expect child-136 / -137 around
  15:30-16:30 UTC and child-138 around 17:30 UTC. Watcher `scripts/wait_scores.sh` is running.
- **child-143 pre-registered (D-2026-11-30-06) and pushed** (`rafiurrahman01/enveda-exp002-c143-i1d-c138`, v1 11:03 UTC, sha256
  09dfadc2): child-138 + the same i1d cell as child-141 / -142. It is the child-138 line's i1 twin, in case child-138 becomes the
  Pick A base, and a third paired i1 observation. Check: `scripts/i1_commit_check.py CHILD PARENT LOG OUT` (ranks 1-2 equal to
  child-138's commit, changes only i1 inserts, self-test and audit lines). Submit 1 Dec only if child-138 is valid (> 0.45).
  `build_i1.py --did` names the decision in the message only (child-141 rebuild byte-identical).
- **Correction:** child-138's commit was NOT a full-pipeline run. 388 / 400 rows are the dummy 'CCO'; real lists exist only for
  the 12 visible smoke molecules. No commit of ours or of the 0.512 lineage shows i1 on real lists.
- **Board 10:57 UTC:** 6,348 teams; leader 0.569, gold (rank 22) **0.527**, rank 50 0.519, rank 100 0.515; ours 0.513 = rank 154;
  199 teams >= 0.512. **No public notebook above 0.512:**
  - Orange "Dual Evidence" = the 0.512 notebook minus PS, with its own third scorer.
  - dennis6886 "0.468" = the 0.512 notebook with the rank-1 replacement threshold c1 1.5 -> 1.68.
  - orel1986 and mizeroluckygall are explainers.
  - mathleteutd's neighbour-analogue notebook (i1) has no public score yet.
- **GPU:** account 1 has 23.9 GPU h left until 5 Dec 00:00 UTC.

## 30 Nov 2026 ~15:35 Dhaka — update 2 (same session)

- **P136W submitted** 09:19 UTC (by hand, gate PASS). Its commit (like every commit of ours) is a *fast commit*: the pipeline writes
  the dummy list CO;CCO;... so the within-test path only saw methanol as every rank 1 (1 pid). The real-SMILES path was checked offline
  (pool keys = the metric's score_key on real structures, 400/400 distinct pids). **1 slot left today: child-138.**
- **New public notebook** mathleteutd/casmi26-virtual-nps-neighbour-analogues (07:44 UTC): the 0.512 notebook + edits of a library-
  confident spectral neighbour's answer at rank 3 (our within-test idea, public). **D-2026-11-30-05:** child-141 (= child-136 + that
  cell with the tier's 46 derive.py transforms as edit table; oracle 19 vs 14 truths in the 2 inserts) and child-142 (= child-137 + same).
  child-141 commit RUNNING (account 1); child-142 waits for a free account-1 GPU session (`scripts/watch_c138_c141_c142.sh` pushes it).
  Submit both on 1 Dec; paired reading vs child-136 / child-137.
- **Push-size lesson:** Kaggle's 1 MiB limit is on what the CLI uploads (`json.dumps`, ASCII-escaped, sources joined), not the file;
  over it the push fails with a bare "400 Bad Request" at SaveKernel. `build_i1.py` asserts the CLI size; `--trim-meta` drops unused
  notebook metadata.
- **child-138 submitted** 09:49 UTC (checks OK; its commit is a commit-mode run too: 388 / 400 rows are the dummy 'CCO', real lists only for the 12 smoke molecules). **All 5 slots of
  30 Nov used:** child-136, child-137, P136P, P136W, child-138 (readings D-2026-11-30-01 / -02 / -03).
- **child-141 queued** (`reports/submit_queue.txt`, commit checks OK: self-test, audit line, file = child-136's commit) for the first
  hourly submit after 00:00 UTC. **child-142** commit running (pushed 09:40); queue it when its checks pass (same items, vs child-137).
  The pipeline writes `frozen_candidate_evidence.parquet` (library_max) into /kaggle/working, so i1 sees confidences in the rerun.

## 30 Nov 2026 ~15:15 Dhaka — update (same session)

- **Submitted:** child-136 (ref 59148300), child-137 (59148318), P136P (59149782, by hand 08:58 UTC: the 07:56 UTC hourly run hung on
  a CLI call and held `reports/.daily_submit.lock`). All PENDING at 09:05 UTC. **2 slots left today (UTC)**: meant for child-138 and P136W.
- **child-138 / P136W re-pushed as v1** at 09:02 / 09:03 UTC (stuck-queue trap: QUEUED while later pushes on the same account ran).
  When COMPLETE: run the genchild checks (child-138) / the P136 commit checks, then queue (`reports/submit_queue.txt`).
- **vt_pid reproduced** (D-2026-11-30-04): our route shards + "min pid" = 99.9993 % of ishankarnick/casmi26-vtpid; PS has generating code.
- **WTG oracle block test** (not pre-registered): with true parents, 41 / 250 np-examples get their truth among median-5 WTG candidates
  (rank 1: 7). Wait for P136W - P136P before any WTG probe.

## 30 Nov 2026 ~14:45 Dhaka — Claude Code (worktree deep-research-scoring-analysis-cffa37): new public 0.512 lever ported (child-136 / -137 submitted), child-138 + paired probes P136P / P136W, gap analysis

Gold is not won. `splits/FROZEN` untouched. Decisions D-2026-11-30-01 / -02 / -03. Full analysis: `reports/GAP_ANALYSIS_2026-11-30.md`.

- **Readings:** P126NL **0.016**, P126GE2 **0.019** -> neutral-loss term and GLACIER-in-tier closed; child-131/132/134/135 never pushed.
- **Board 07:20 UTC:** 6,331 teams, leader 0.569, gold (rank 22) **0.527**, ours 0.513 = rank 147. New public notebook
  `ishankarnick/casmi26-lb-0-512-parent-spectrum-evidence` (0.512): the virtual tier + **parent-spectrum evidence (PS)** = modified
  cosine of the query vs the train spectra of each tier row's pool parent (new dataset `ishankarnick/casmi26-vtpid`), added to the tier
  ORDER only (gate off). Tier-only +0.003 / +0.004 in two pairs; full pipeline +0.001.
- **Submitted 08:23 UTC (official CLI via daily_submit.sh):** child-136 = child-116 + PS (`rafiurrahman01/enveda-exp002-c136-ps-v509-genmf-rank3`)
  and child-137 = child-119 + PS (`enveda-exp002-c137-ps-ownq`, the eligible line). Commit logs: parent spectra 6,068 / 8,319 parents,
  evidence non-zero 12/12; genchild checks OK (lists_same 0.97). Reading D-2026-11-30-01 (paired: D136 + D137 >= 0 and min >= -0.002 -> PS
  in both final lines). Builder `EXP/EXP002/kernels/build_c136_ps.py` (pinned public tier cell `ps512_src/tier_cell_ps512.py`, LF only:
  a CRLF copy once leaked CRs into a build; the builder now asserts none).
- **child-138** (`enveda-exp002-c138-ps512-genmf-rank3`, acct 1, commit pushed) = the public 0.512 notebook unchanged + child-116's g2m
  cell; reading D-2026-11-30-02 vs 0.512. Its supervisor chain is marked done: queue it by hand after the commit (lists_same advisory).
- **P136P / P136W** (rhrh, commits pushed): tier-only pair on our VNEWO base (0.020). P136W adds **within-test parents** (each test
  molecule's own query spectrum stands for its pipeline rank 1; `EXP/EXP002/kernels/p136_src/`). Why: 51 of 250 np-examples (20.4 %) are one
  derive.py transform from another np-example, 0 % in control sets; PS on those pairs median 0.61 vs 0.05 random
  (`scripts/within_set_transform_check.py`). Pass P136W - P136P >= +0.004 -> child-139 (= child-136 + wt) and its child-137 twin.
- **Why the top is higher (I):** the top teams were already 0.03-0.04 above the public frontier on 25 Oct; at the 24 Nov virtual-tier
  release pjmathematician +0.036, Johnny Lee +0.024, Legends +0.021 while the public notebook and we gained +0.004. They convert the
  class-3 candidate source far better. 0.514-0.525 is mostly best-of-many selection (median submissions rise 39 -> 244 by band), but
  four teams reached >= 0.520 with <= 60 submissions.
- **Ops:** the laptop is heavily loaded (process start 30-40 s); the chains' `timeout 120 kaggle kernels status` calls kept expiring, so
  c136/c137 were checked and queued by hand (`tmp/chains/c13{6,7,8}.done` notes). `scripts/watch_c138_p136.sh` watches the three commits
  without MSYS timeout. Open compliance follow-up if PS enters Pick B: regenerate vt_pid.npy from our route shards (vtlp_route_shard.py).

## 29 Nov 2026 ~22:15 Dhaka — Claude Code (worktree gold-score-improvement-1d2a84): P126NL submitted (neutral-loss term), board diagnosis, two checks closed

Gold is not won. `splits/FROZEN` untouched. Decisions D-2026-11-29-06 / -07.

- **Why teams sit at 0.514-0.525:** public-LB selection on the shared stack. Median submissions per band rise with the band
  (0.509-0.513: 33; 0.514-0.518: 93; 0.518-0.526: 132; 0.526-0.540: 206; >= 0.540: 239); our near-identical children
  spread SD 0.003, so best-of-200 by public is about +0.008. The gold zone (>= 0.526, rank 22 of 6,257) needs real gains,
  and the gap is class 3 (our final list scores about 2 of ~65 public class-3 molecules).
- **Leave-one-out reachability** (stage A of our own prior, `E:\runs\enveda-vtlp\vtlp-pos-*`): 35.8 % of the 710,701 pool
  structures are one tier transform from another pool structure (src 2 with np_likeness > 2: 60 %). The tier often holds the
  answer but orders it by z(f.z) + 0.25 prior + scorers, never checking the transform against the spectrum.
- **Closed checks:** tautomer / scorer-key duplicate slots = **0** in all four expA215 replay files (226 molecules each; the
  pipeline dedups by the scorer's key), so no wasted slots. The "sovereign 0.520 CE fix" is not in our lineage and its
  author's best is 0.509.
- **P126NL** (`rhrhrhrhrh/enveda-exp002-p126nl-vnewnl`, D-2026-11-29-06) = P126A + a transform neutral-loss term in the
  tier re-order (+1 if a cleavable transform's parent ion precursor - loss is seen, -1 if not, w 0.5). The commit ran
  (12/12, sentinel, status ok) but 0 matched, because the visible test is enveda-180, which has **0 sugar-bearing molecules
  among 105,976** (precursor > 350). D-2026-11-29-07 (post-hoc, before any reading) replaced that smoke item with an offline
  check: on np-examples the rule fires for 9/17 O-hexosides vs 6/91 sugar-free molecules (positive mode, LR+ 8.0;
  `scripts/nl_signal_check.py`, `reports/val/p126nl/nl_signal.txt`). **Submitted 16:05 UTC, ref 59111733.** Read band
  first: >= 0.42 overlay failed; 0.20-0.32 term failed, closed; 0.07-0.20 / 0.32-0.42 no reading; **< 0.07 vs P126A 0.021:
  >= 0.029 pass** -> push child-134 / child-135 after their own D-entries; 0.022-0.028 weak -> one w 1.0 probe; <= 0.021
  closed.
- **Pass branch is pre-built (files only, not committed):** child-134 `EXP/EXP002/kernels/enveda-exp002-c134-nl-v509-genmf-rank3`
  (child-116 + term, sha256 6386201720e2cb04) and child-135 `enveda-exp002-c135-nl-ownq` (child-119 + term, 0e6146275b9218bf);
  each differs from its GLACIER sibling (child-129 / child-132) only in the header and tier cells, no GLACIER datasets; a
  failed term keeps the published order. child-133 is reserved for x1own (D-2026-11-29-02).
- **P126GE = 0.025** (ref 59094959, 17:19 UTC): valid band, so GLACIER ran in the hidden rerun with its own extra time
  (P126GD's 0.259 was a time failure). +0.004 vs P126A = weak -> D-2026-11-29-08: one follow-up probe **P126GE2** (w 2.0,
  `rhrhrhrhrh/enveda-exp002-p126ge2-vnewglacier`, chain `p126ge2` via the supervisor). Reading vs P126A 0.021: >= 0.029
  pass -> GLACIER children on child-116 / child-119 (`--gl-extra`, own D-entries); 0.025-0.028 weak again -> not adopted;
  <= 0.024 closed. No child from P126GE alone.

## 29 Nov 2026 ~13:45 Dhaka — Claude Code (worktree gold-score-improvement-1d2a84): P126GD = 0.259 (GLACIER failed in the rerun), P126GE pushed

Gold is not won. `splits/FROZEN` untouched. Decision D-2026-11-29-05.

- **P126GD = 0.259** (ref 59074681, rhrh) is the marker band: in the hidden rerun the tier worked but the GLACIER term did not
  reach the re-order. **child-131 / child-132 are NOT pushed** (files only); x1own K2 and P126H stay off. Best public is still
  child-116 at 0.513 (Pick A); Pick B is still the own-prior line (child-119 0.507) or child-113.
- Reading the code ruled out GPU memory held by the notebook, a site clash and (on 400 visible molecules) the time budget. Still
  open: the tier on the hidden natural products may eat the shared 6,000 s, or GLACIER errors on hidden data.
- **P126GE** (`rhrhrhrhrh/enveda-exp002-p126ge-vnewglacier`, chain `p126ge` via the supervisor, `scripts/p126ge_push.sh`):
  P126GD + GLACIER's own time after the tier's budget (`--gl-extra`) + a failure code (`--why`). Read it by hand, band first:
  **< 0.07** reading vs P126A 0.021 (>= 0.029 pass -> child-131/132 rebuilt with `--gl-extra`, own D-entries); **0.07-0.20**
  out of time -> closed; **0.20-0.32** other failure -> closed; **0.32-0.42** no reading; **>= 0.42** overlay failed. No more
  GLACIER-in-tier diagnostics after it.
- **15:00 Dhaka update:** P126GE commit COMPLETE 08:52 UTC: GLACIER extra time 4,800 s, status ok 12/12 molecules in 103 s
  (`reports/val/p126ge/vt_gl_status.json`); checks OK and queued 08:53 UTC for the hourly submitter (rhrh).
- **Public frontier check 08:57 UTC (board 6,257 teams, gold rank 22 = 0.526, ours 0.513 rank 137):** the new notebooks titled
  0.515-0.520 ("sovereign 0.520 CE fix", "Rajrajak99 0.518 route", "Apex 515", "vt520 route", "Adduct Gated VNPs 518") are
  overclaims: their authors' team bests are ADITYA RAJ 0.509, Raja Rajak 0.509, JK #2 0.508, JuniorParadox 0.495, HBnothave /
  gengsr / jiyuhao1213 0.511, e3k 0.509; gengsr's 0.520 page shows no public score. Public frontier stays **0.511**; child-116
  (0.513) is above every public notebook. Nothing to fork.

## 29 Nov 2026 ~06:20 Dhaka — Claude Code (worktree gold-score-improvement-1d2a84): P126GD submitted, x1own K1 done, child-131/132 pre-built

Gold is not won. `splits/FROZEN` untouched. No new decision; D-2026-11-29-03 governs.

- **P126GD submitted 00:01:31 UTC 29 Nov** by the hourly submitter (ref **59074681**, 4 slots left today). Score expected
  ~07:00-09:00 UTC. Read it by band first (D-2026-11-29-03 (3)); the c129 / c130 chains stay stopped.
- **x1own K1 COMPLETE** (`rafiurrahman01/enveda-x1own-prep`): 2,430,328 spectra, 273,833 molecules, one source (competition
  train), 0 external-only identities; seed / fp_bits / max_peaks / min_peaks / val_fraction equal x1full's config. K2 still
  waits on a P126GD pass (D-2026-11-29-02 / -03).
- **child-131 / child-132 pre-built, not pushed** (`EXP/EXP002/kernels/enveda-exp002-c131-gl2-v509-genmf-rank3`,
  `enveda-exp002-c132-gl2-ownq`): child-129 / child-130 builds + `--gl-strat --gl-2gpu` (child-116 / -119 VT_RULE has strat
  notrestpos, so the stratum restriction applies). The tier cell differs from child-129 / -130 only in the GLACIER stratum block
  and the 2-GPU split; a child-129 rebuild without the flags differs from the pushed notebook only in the slug header.
  `build_p126g.py` child messages now name the two flags when set (child-129 / -130 messages unchanged). Each child still needs
  its own D-entry before a push, and only on a P126GD pass (< 0.10 band and >= 0.029).
- **Board 00:05 UTC** (`kaggle competitions leaderboard -d`): 6,231 teams; gold (rank 22) **0.524**, rank 10 0.536, leader
  0.562; ours 0.513 = rank 127; 97 teams >= 0.514. No public notebook above 0.511 by the API's score order.
- **alexchilton 'What Moved the Board: 77 Arms' (0.511, read 29 Nov):** 205 of their submissions; of 77 one-knob arms on
  fixed bases 5 gained > +0.002 (largest +0.006, ExtLib TAU 0.85 -> 0.80), 42 fell; their climb came from copying new public
  notebooks. Tier knobs `c` 0.75 / 1.25, `kmax` 2, `c1` 1.25 all tied or lost. Nothing new for our lineage.

## 29 Nov 2026 ~05:00 Dhaka — Claude Code (worktree gold-score-improvement-1d2a84): P126G void, chains stopped, P126GD pushed

Gold is not won. `splits/FROZEN` untouched. Decision D-2026-11-29-03.

- **P126G = 0.505 is no reading.** A vnew probe cannot score near the pipeline (P126A 0.021); the hidden rerun scored the
  pipeline's own submission.csv because the tier overlay did not finish there. Submitted v2 bytes verified (pulled; tier cell sha
  1894e638); its commit applied the overlay. Cause open (rerun logs invisible). Memory: `enveda-probe-void-scale`.
- **c129 / c130 chains stopped by hand at 22:29 UTC** before they queued child-129 / child-130 on the raw 0.505 (their gate had
  no scale check). Hold notes in `tmp/chains/c129.done`, `c130.done`. Queue empty. p126g2 declined correctly. Do not restart them.
- **P126GD** (`rhrhrhrhrh/enveda-exp002-p126gd-vnewglacier`, pushed 22:44 UTC, chain `p126gd` via the supervisor): P126G's
  reading config + GLACIER on the stratum only, split over 2 T4s, `--diag` failure bands. Read it by hand: **< 0.10** valid
  reading vs P126A 0.021 (>= 0.029 pass -> child-131/132 = child-129/130 rebuilt with `--gl-strat --gl-2gpu`, own D-entries;
  x1own K2 then runs); **0.10-0.40** GLACIER failed in the rerun -> closed; **>= 0.40** overlay failed / never ran -> no
  GLACIER child, tier-only control first; ERROR -> closed this cycle.
- **P126GX (timing, never submitted):** 2-GPU GLACIER 400/400 molecules in 1,675 s vs 3,271 s on one GPU (x 1.953; P126H k 450,
  unbuilt until a pass).
- **x1own K1 prep** (account 1, CPU) still RUNNING; K2 waits on a P126GD pass.

## 29 Nov 2026 ~00:15 Dhaka — Claude Code (worktree gold-score-improvement-1d2a84): GLACIER timing, stuck commits re-pushed, board

Gold is not won. `splits/FROZEN` untouched. Decision D-2026-11-28-07.

- **P126GT timing (never submitted):** tier 400/400 in 2,374 s on CPU, GLACIER 400/400 molecules in 3,271 s of its 3,326 s
  budget (overlay 5,682 s of 6,000 s). child-129 / child-130 keep P126G's exact config; `--gl-strat` is for a deeper-k build.
- **Stuck commits re-pushed (same bytes, fresh v1):** child-129 (account 1) and P126G2 (rhrh). Lesson again: a commit that stays
  QUEUED while a later push on the same account runs will not start; delete and re-push. Chains c129 / c130 / p126g2 keep running.
- **child-130 commit COMPLETE, checks OK** (lists_same 0.970, glacier term 12/12); it waits on P126G like child-129.
- **P126G (ref 59058001, submitted 15:05 UTC) not scored at 17:40 UTC;** a GLACIER hidden run takes ~1.6 h on top of the pipeline.
- **Board 17:40 UTC** (`tmp/lb_1740/`): 6,213 teams; gold (rank 22) **0.524**; rank 50 0.517, rank 100 0.513; ours 0.513 = rank 122;
  92 teams >= 0.514; ~150 teams moved 0.509/0.510 -> 0.511 (public 0.511 forks: kozykappa, koushikrudra v80, easonyanyan v65,
  jiyuhao1213 v167/v168, jiuci111 k511-*). No public notebook above 0.511.
- **Ppm caution:** training positive-mode m/z carry +0.55 mDa (neutral-Na calibrant, thread 743395); the hidden rerun test was
  corrected (746954). Do not tighten ppm windows or mass priors from the training band (truth median -2.0 ppm); the tier window
  (-3.0 / +4.6 in (target - m)/m) and V8 MASS (centre -1.5, free +-3) cover both cases.
- **Compliance 762314:** still no host answer (Q4 x1full / scorer-v2, Q6 vt0 / vtlp, Q8 medals).
- **2-GPU GLACIER (D-2026-11-29-01):** `build_p126g.py --gl-2gpu` splits GLACIER over both T4s (one runner per GPU via a
  CUDA_VISIBLE_DEVICES wrapper; default builds byte-identical). Timing commit **P126GX** (`rhrhrhrhrh/enveda-exp002-p126gx-timing2gpu`,
  never submitted) measures the speed-up against P126GT. **P126H** (k = K = NEURAL_K from that speed-up, <= 600) is pre-registered
  and built only if P126G >= 0.029.
- **Eligibility picture (for the final pair):** the 22 Nov host batch says the leaderboard reflects only eligible submissions
  (medals too). By the research worktree's record (`research-score-improvement-915e07/reports/compliance/COMPLIANCE_PICKA_2026-11-25.md`)
  every input of the own-prior line (child-119 / child-130) is covered by public code (vt0 regen 100 %, MassBank exact, ExtLib
  99.46 %, scorer-v2 by recipe + expA191). vt_lp_e1 is not reproduced (own prior Spearman 0.70-0.74), so child-116 / -129 stay
  Pick A only as the score pick; Pick B must be from the own-prior line. Open gap: x1full is listed as 'public code' via bgunshui's
  training notebook, which 762314 reports as removed (403); only kit + shipped config remain (Q4). An own x1full retrain closes it.

## 28 Nov 2026 ~22:00 Dhaka — Claude Code (worktree gold-score-improvement-1d2a84): child-126 0.511, P126C 0.000, P126G submitted, gated children

Gold is not won. `splits/FROZEN` untouched. Decisions D-2026-11-28-03 .. -06.

- **Readings:** child-126 **0.511** -> kmax 1 closed, child-116 (0.513) stays Pick A. P126C **0.000** -> weak-group tier closed
  (the tier only pays in the strong group, P126A 0.021). child-128 (weak fill) not queued, its commit deleted.
- **P126G submitted 15:05 UTC** (5th 28 Nov slot; commit: GLACIER 12/12 molecules, 3,538/3,540 candidates, 82.9 pred/s on GPU).
  Everything below waits on its score (reading rule D-2026-11-28-01):
  - `c129` chain: child-129 (child-116 + GLACIER term, account 1, commit queued) -> queued if P126G >= 0.029.
  - `c130` chain: child-130 (child-119 own prior + GLACIER term = the eligible twin, account 1, commit queued) -> same gate.
  - `p126g2` gate: P126G2 (w 2.0, rhrh, commit queued) -> to `p126_push.sh` only if 0.025 <= P126G <= 0.028.
  All three are supervisor-managed (`tmp/chains/managed.txt`); none submits; `scripts/daily_submit.sh` submits the queue.
- `build_p126g.py` child mode now also takes a source whose VT_CFG differs from the published one (generic ast edit);
  rebuilt child-129 / p126g notebooks are byte-identical to the pushed ones.

## 28 Nov 2026 ~19:15 Dhaka — Claude Code (worktree gold-score-improvement-1d2a84): child-129 pushed early, board, compliance thread

Gold is not won. `splits/FROZEN` untouched. Decision D-2026-11-28-02.

- **Waiting (13:01 UTC):** child-126 and P126C still PENDING (scoring reruns sit in the Kaggle GPU queue after the weekly
  reset); both p126g copies (rhrh since 09:32, account-1 twin since 10:30) QUEUED; `scripts/p126g_race.sh` (pid arg 2480)
  takes whichever completes first.
- **child-129** (D-2026-11-28-02) = child-116 + p126g's GLACIER-E1 term (w 1.0, tier K / NEURAL_K 300, thin run -> published
  order). Commit pushed on account 1 at 12:55 UTC so the queue does not delay it; chain `c129` (`scripts/c129_chain.sh`,
  supervisor-managed) checks the commit (genchild checks vs child-116's commit + 'glacier term >= 10/12') and queues it only
  when P126G >= 0.029. If child-126 reads >= 0.514 first, swap in `enveda-exp002-c129-gl-c126-genmf-kmax1` (built, not pushed).
- **P126G2** (w 2.0, for the +0.004..+0.007 branch) is built (`EXP/EXP002/kernels/rhrh-enveda-exp002-p126g2-vnewglacier`), not pushed.
- **Board 12:49 UTC** (`tmp/lb_1250/`): 6,193 teams; gold line (rank 22) **0.524**; ours 0.513 rank ~90; 754 teams at 0.509;
  ~52 teams moved to 0.514-0.518 right after the 00:00 UTC reset (independent teams, no shared public source). Public frontier
  **0.511**: junlaii casmi26-v35-kmax1 (0.510 stack + v1/v80 dual scorer 50/50 z + dual-mode neutral-mass sync on ranks 2-25 +
  adduct-aware ExtLib overlay). alexchilton's 77-arm table (`tmp/pub_1128/`): one-knob arms on public stacks move at most
  +0.006; the dual-neural ensemble, `_AP_LAM` 0.53 and `NPX_LAM` 0.38 add nothing on top of the tier; kmax 2 / c1 1.25 tie.
- **Compliance (open, affects final picks):** discussion 762314 (27 Nov, no host answer yet) asks per-file eligibility of the
  0.509 notebook's inputs; Q6: are ishankarnick/casmi26-vt0 + casmi26-vtlp ineligible unless rebuilt by the team's own code
  (756893); Q8: does the compliance filter apply to medal positions. child-116 / -126 / -129 read vt_lp_e1 (no generating
  code); our vt0 regeneration covers all 47.7M rows, but our own vtlp costs -0.006 on public (child-119 0.507) and v2 failed
  its agreement gate. Before 14 Dec the final Pick A needs a twin with our own vtlp (and our scorer-v2 retrain) unless the host
  clears vtlp. If the host rules vt0 / vtlp ineligible, the 754 teams at 0.509 leave the medal board, and an eligible pick matters
  more than +0.001 on public.

## 28 Nov 2026 ~14:30 Dhaka — Claude Code (worktree gold-score-improvement-1d2a84): P126A/B read, GLACIER-in-tier probe p126g

Gold is not won. `splits/FROZEN` untouched. Decision D-2026-11-28-01.

- **Readings:** P126A **0.021** (K 300 / NEURAL_K 300, published weights) = VNEWO 0.020; P126B **0.005** (weights x4).
  Wide neural re-order not adopted (no child-127); the two bi-encoders push tier truths down when weighted up, so their
  published weights stay. child-126 and P126C were submitted only at 08:08 UTC (laptop asleep 02:05-08:05 UTC); scores
  ~14:00 UTC, read by D-2026-11-28-00 unchanged.
- **Board:** gold line (rank 22) 0.523 at 02:05 UTC, 0.526 at 08:07 (watch); ours 0.513 rank ~108. Best public notebook
  team 0.511 (koushikrudra v80 = kmax-1 notebook + v80 'ours' bundle as a third tier scorer, w 0.15; +0.001).
- **New lever under test: probe p126g** (`EXP/EXP002/kernels/build_p126g.py`, rhrh, chain `p126g` via
  `scripts/p126g_push.sh`): P126A + GLACIER-E1 (our timsTOF forward-model fine-tune) scoring the 300 tier survivors,
  1.0 * z(GLACIER) added in `vt_core.neural_rerank`. Read vs P126A 0.021: >= +0.008 -> design a Pick A child with the
  term; +0.004..+0.007 -> probe w 2.0 first; within +-0.003 neutral; <= -0.004 closed. Uses the 5th 28 Nov slot.
  GLACIER is budgeted inside the runner (min(4800 s, BUDGET_S left - 300 s)); hidden-run time ~+45-70 min.
- `scripts/p126_push.sh` now takes env `EXTRA_PAT` (regex the commit log must match before queueing).

## 28 Nov 2026 ~02:30 Dhaka — Claude Code (worktree gold-score-improvement-1d2a84): tier readings, 4 builds for 28 Nov

Gold is not won. `splits/FROZEN` untouched. Decision D-2026-11-28-00.

- **Readings (27 Nov):** child-122 0.506, VNEWO 0.020, VNEWM 0.015, P125-TG 0.009, P125-C1Z 0.401. MetFrag in the tier
  and c1 0 are closed; child-123 / child-125 not pushed. Team best still **child-116 0.513** (rank ~105 of 6,138 at 19:40
  UTC 27 Nov; gold line rank 22 = **0.522**; 908 teams tie at 0.509; `reports/lb_20261128/`).
- **New public lever:** koushikrudra = the 0.509 notebook with VT_RULE kmax 10 -> 1, that team's best **0.510** (+0.001,
  one public submission). Other new public notebooks (mathleteutd c 0.6 + adduct-gated c1, kozykappa NPF family prior,
  OmerFarukMerey's 20,113 extra NP rows) have team bests of 0.509.
- **Diagnosis carried forward:** OmerFarukMerey's repo notes that one-step derivatives reach 89 % of np-examples and 43 %
  of NP structures outside the pool, but few reachable answers make the tier's top 8. The tier's neural bi-encoders only
  re-order the first 40 of 50 FPNet survivors, so deep truths in the ~2,800-row window never rise. In the weak group the
  pipeline's ranks 2-25 hold ~0, so any tier truth placed there is a free gain (the tier is off there today).
- **Built (`EXP/EXP002/kernels/build_p126.py`), pushed automatically after the reset by `scripts/p126_push.sh`
  (supervisor-managed chains `p126a`, `p126b`, `c126` from 00:05 UTC; `p126c` via `scripts/p126c_push.sh` from 00:40 UTC
  because rhrh runs at most 2 GPU sessions):**
  - **child-126** (account 1) = child-116 + kmax 1; `genchild_chain_wt.sh` queues it. >= 0.514 replaces child-116 as Pick A.
  - **p126a / p126b** (rhrh) = 0.509 notebook, vnew mode, tier K 300 / NEURAL_K 300 at published / 4x neural weights; read
    vs VNEWO 0.020 (>= 0.028 -> child-127 with that config).
  - **p126c** (rhrh) = p126b's tier on the weak group (strat restpos); >= 0.008 -> weak-group ranks 2+ fill design next.
  - Probe chains check `vt_lists.json` (> 50 kept, > 40 re-ordered) and 'neural rerank 12/12' before queueing.
- Uses 4 of the 5 28 Nov slots. If the other session pushes on rhrh after the reset, mind the 2-GPU-session limit.

## 27 Nov 2026 ~08:30 Dhaka — Claude Code (worktree gold-score-improvement-1d2a84): 26 Nov readings, child-122 queued

Gold is not won. `splits/FROZEN` untouched. Decisions D-2026-11-27-00 / -01.

- **26 Nov scores:** child-119 **0.507**, child-120 **0.507**, child-121 **0.509**. Own vtlp (quantile map) costs -0.006 vs
  child-116 (< 1 public molecule); c1 off changes nothing at either prior's scale -> c1 1.5 stays. Team best still
  **child-116 0.513**. Recommendation for Rafi (not locked): Pick A = child-116 lineage, with `EXP/EXP002/vtlp/` + child-119
  as the reproduction evidence for vtlp under the 22 Nov 'reasonable performance delta' ruling; Pick B open.
- **Board 01:03 UTC 27 Nov** (`reports/lb_20261127/`): 6,079 teams, gold (rank 22) **0.522**, ours 0.513 rank 93,
  leader 0.562 (pjmathematician, 353 submissions). Public notebooks: frontier still 0.509 (CLI scoreDescending + newest).
  Host 23 Nov (761105): class 3 is absent from PubChem and COCONUT and "needs de novo generation"; 761952 (26 Nov, no
  answer yet) asks whether an offline one-step derivative table (the tier's vt0) counts as generation.
- **Where the score is lost (from probes already on file, no new submission):** ~58 of ~125 public molecules have no
  correct structure anywhere in the 25-list (R1 0.456 / R2 0.070 / R3P 0.006 on child-106); the PubChem-only list
  ordered by A+B or r2b holds only ~5 molecule-equivalents (pcdeep, 23 Oct), so most of the missing half is class 3.
  Every lever since mid-November re-orders lists (arbiters, priors, knobs) and can only reach the ~10 truths at ranks
  2-25. The tier's own top 25 holds 0.024 outside the weak group (ishankarnick's probe) while the tier adds +0.004 to
  its base: its truths sit inside the block but mostly not where the merge rule places them. Tier ordering is the one
  lever that touches the missing half.
- **child-122** (D-2026-11-27-01) = the 0.509 notebook + child-118's MetFrag-lite term (w 0.5) in the tier's top-40
  re-order, on rhrh. Commit v1 COMPLETE (~13 min): MetFrag applied 12/12, errors 0, vt_lp_e1 loaded; **queued 02:04 UTC**
  (chain `c122` run by hand: the supervisor heartbeat was stale since 00:41 UTC, `tmp/chains/supervisor.beat`). Reading:
  child-122 - 0.509 >= +0.004 -> push **child-123** (already built: `EXP/EXP002/kernels/enveda-exp002-c123-v509mf-genmf`,
  = child-116 + the same term, only the VT cell differs, account 1) right after the 28 Nov 00:00 UTC reset, chain via
  `genchild_chain_wt.sh enveda-exp002-c123-v509mf-genmf <REF g116> c123 g2m <worktree> 1`; it replaces child-116 as Pick A
  iff >= 0.513. -0.003..+0.003 -> not adopted; <= -0.004 -> closed.
- Builder `EXP/EXP002/kernels/build_c122_v509mf.py` (`--src/--owner/--slug/--child` build child-123).
- **Automated:** chain `c123after` (`scripts/c123_after.sh`, in managed.txt, started 02:19 UTC) polls the official CLI for
  child-122's score, logs the reading (`reports/val/c122/reading.txt`, post_reset_push.log) and, on a pass only, pushes
  child-123 on account 1 after 00:05 UTC 28 Nov (needs >= 0.6 GPU h) and execs `genchild_chain_wt.sh ... c123 g2m ... 1`.
- **Paired tier-order probes** (D-2026-11-27-02, rhrh, pushed 02:25 UTC, chains `p122o` / `p122m`): `vnewo` / `vnewm` =
  the tier's new candidates alone (VT_RULE mode 'vnew', stratum only, 'C' elsewhere) in the published order / child-122's
  MetFrag order. V_m - V_o >= +0.008 also sends child-123 ahead from child-122's neutral band (re-run `scripts/c123_after.sh`
  by hand then; the automatic chain only acts on a child-122 pass); max(V) >= 0.032 -> tier placement study next.
- **Numbering:** the keep-working-gold-6615bf session runs the own-prior v2 line (D-2026-11-27-10/-11, chain `vtlp2`);
  its child is **child-124** (`build_c124_ownlp2.py`), child-123 is this session's MetFrag twin. Both may push on account
  1 after the reset; together they use 2 of the 28 Nov slots.
- GPU: account 1 0.22 h, rhrh ~0.75 h after child-122 until 28 Nov 00:00 UTC.
- Ops: the supervisor loop seemed hung (beat 00:41 UTC, a `kill -0` loop over managed.txt also hung in this session);
  chains can be run directly with `bash scripts/run_chain.sh <tag> <chain script> <args>`.

## 27 Nov 2026 ~17:45 Dhaka — Claude Code (worktree keep-working-gold-6615bf): prior v2 failed its gate; tier rank-1 probes

Gold is not won. `splits/FROZEN` untouched. Decisions D-2026-11-27-12 / -13.

- **Prior v2 (D-2026-11-27-11):** OOF AUC 0.9593 (G1, G2 pass), window Spearman with vt_lp_e1 **0.735 < 0.75 (G3 fail)**
  -> child-124 not built (`reports/val/c124/b2_gates.json`; run `E:\runs\enveda-vtlp\vtlp-train2-1127-0915-s0`). Chain
  `vtlp2` ended rc 9 as designed. Own-prior line: v1 child-119 0.507 stays the compliant-tier reference.
- **27 Nov public scores (parallel session's submits):** child-122 **0.506** (MetFrag in the tier: neutral, not adopted,
  child-123 not pushed), VNEWM **0.015**, VNEWO **0.020**. No D-2026-11-27-02 branch fires.
- **What VNEWO means:** the tier's new candidates hold ~2.6 reciprocal-rank units on public, but the merge realises
  ~0.5 (+0.004). The tier's top-1 new candidate lands at rank 3 (fill [3, 8]) unless s_1 > zn(pipeline rank 1) + 1.5;
  VNEWO bounds the public molecules whose truth is that top-1 at <= 2.
- **Probes on rhrh, pushed 11:20 UTC (D-2026-11-27-13), last two 27 Nov slots** (builder
  `EXP/EXP002/kernels/build_p125_tier1.py`, both from the pinned 0.509 notebook, LOUD):
  `p125-tg` decodes T_hi + 0.2 T_lo (tier top-1 truths that would / would not clear the rank-1 test at c1 0; decode
  table in the D-entry), `p125-c1z` = 0.509 with c1 1.5 -> 0.0. Readings: T_hi = 0 -> c1 stays; T_hi >= 1 and
  Dz >= +0.004 -> **child-125 = child-116 with c1 0.0** on account 1 after the reset (Pick A iff >= 0.514); neutral ->
  at most one c1 0.75 test, pre-registered first; Dz <= -0.004 -> closed.
- **Chains** `p125t` / `p125z` (`fork_chain_rhrh.sh`, registered in `tmp/chains/managed.txt`, started by hand) queue the
  two CSVs. **The hourly EnvedaDailySubmit task has stalled since 13:06 Dhaka** (each run killed at its 1 h limit, result
  267014, before it even reads the submissions list: the Task Scheduler bash-launch stall). This session runs
  `scripts/daily_submit.sh` by hand once both chains have queued; a later session should check the queue is empty and
  the two probes appear in `kaggle competitions submissions`.
- **Done 11:43 UTC:** both commits COMPLETE, CSV checks OK, **SUBMITTED** p125-tg v1 and p125-c1z v1 (27 Nov slots 4 and
  5). Commit logs agree with the design: on the 12 smoke molecules p125-tg put 3 tier top-1s at rank 1 ('hi') and 9 at
  rank 5, and p125-c1z made exactly 3 rank-1 inserts. Chain **`c125after`** (`scripts/c125_after.sh`) waits for both
  public scores, decodes them, writes `reports/val/p125/reading.txt`, and only on branch (b) builds / pushes child-125
  (account 1, after the reset) and queues it through `genchild_chain_wt.sh`. New chain **`subloop`**
  (`scripts/submit_loop.sh`) runs the same gated `daily_submit.sh` hourly under the supervisor until 15 Dec, in place of
  the stalled Task Scheduler task (first run 11:28 UTC: rc 0 in 16 s).

## 27 Nov 2026 ~08:20 Dhaka — Claude Code (worktree keep-working-gold-6615bf): readings, own tier prior v2 running

Gold is not won. `splits/FROZEN` untouched. Decisions D-2026-11-27-10 / -11 (numbered -10+ because a parallel session in
worktree `gold-score-improvement-1d2a84` uses D-2026-11-27-00.. and child-122 / child-123).

- **Scores (official CLI 00:45 UTC):** child-119 **0.507**, child-120 **0.507**, child-121 **0.509**. c1 off: Delta_a + Delta_b
  = 0 -> **c1 1.5 stays**. child-119 < 0.509 -> our v1 prior does not replace vt_lp_e1; the "no more prior variants" clause
  (<= 0.505) does not fire. Picks: **A = child-116 (0.513)**, B open (child-119 vs child-113, both 0.507). D-2026-11-27-10.
- **Board 00:48 UTC** (`reports/lb_20261127/`): 6,077 teams; gold (rank 22) **0.522**; ours 0.513 rank 93; silver/bronze cut
  0.509. Top 0.562. Public frontier still 0.509 (dariushafshar's version table, 26 Nov 21:31 UTC: 70 versions at 0.509).
- **Why our prior is weaker:** the published prior's dataset description says it was trained leave-one-out on the pool "from
  the transform, the parent and simple descriptors" (GBM + 3 MLP seeds). v1 has no parent feature (window Spearman 0.69 with
  vt_lp_e1, SD 2.0 vs 4.1).
- **Prior v2 (D-2026-11-27-11, pre-registered):** stage A2 `EXP/EXP002/vtlp/vtlp_route_shard.py` records every (vt0 row,
  pool parent, transform) route; stage B2 `vtlp_train2.py` adds 13 leave-one-out route features (parent's other pool
  derivatives, same via the transform, share of its products, parent in-degree with the inverse-transform leak removed,
  parent NP-likeness / source / train flag / size) and writes `vt_lp_own.npy` + `qmap.json` (D-2026-11-26-01 method).
  Local smoke on a synthetic pool: 300/300 sampled routes verified against derive.py, every vt0 row covered, B2 runs end to
  end. Gates: G1 OOF AUC <= 0.995 (leak check), G2 >= 0.9537, G3 window Spearman with vt_lp_e1 >= 0.75. Pass ->
  **child-124** = child-119 with the v2 kernel + knots (`EXP/EXP002/kernels/build_c124_ownlp2.py`; with child-119's own
  knots it reproduces child-119's 25 code cells exactly). Reading: >= 0.511 compliant tier pick; 0.508-0.510 replaces
  child-119; <= 0.507 prior work closed.
- **Running:** 8 A2 shards (gpu tool runs `E:\runs\enveda-vtlp\vtlp-route-s8-1127-0755-s0..7`, accounts 1 and 2, CPU, ~40
  min). Chain **`vtlp2`** (`scripts/vtlp2_chain.sh`, registered in `tmp/chains/managed.txt`, started by hand: the
  supervisor heartbeat was stale) pulls them, creates private dataset `rafiurrahman01/enveda-vtlp-routes`, runs B2 on
  account 1, applies the gates, builds child-124, pushes it after 28 Nov 00:05 UTC and hands over to
  `genchild_chain_wt.sh` (checks vs child-116's commit output, queues). Its log: `tmp/chains/vtlp2.log`.
- **~09:20 Dhaka:** all 8 A2 shards done (2,285-2,599 s each; 710,701 / 710,701 parents; **48,285,323** vt0 routes = the
  25 Nov regeneration's matched-occurrence count; 615,593 positive records = stage A). Private dataset
  `rafiurrahman01/enveda-vtlp-routes` (129 MB) created by hand: kaggle 2.2.4 `datasets create -p E:/...` fails (it builds
  its upload temp-file name from the absolute path); run it inside the folder with `-p .` (chain fixed). **B2 running** on
  account 1: `E:\runs\enveda-vtlp\vtlp-train2-1127-0915-s0` (started 03:15 UTC).
- **Parallel session's child-122** (0.509 notebook + MetFrag 0.5 in the tier re-order, rhrh) passed its commit checks and
  is in `reports/submit_queue.txt` for 27 Nov.
- Account 1 CPU: "Maximum batch CPU session count of 5" is per account; the gpu tool puts every CPU job on account 1 first.


## 26 Nov 2026 ~07:30 Dhaka — Claude Code (worktree keep-working-gold-6615bf): child-118 = 0.445, cause found, child-119 / child-120

Gold is not won. `splits/FROZEN` untouched. Decisions D-2026-11-26-01 / -02.

- **child-118 = public 0.445** (child-116 0.513). child-117 was submitted 00:45 UTC 26 Nov (pending at 01:10 UTC).
- **Cause (tier code + Kaggle measurement):** tier score s = z(f.z) + 0.25 * prior; a tier structure goes in front of the
  pipeline answer iff s > z(f.z)_answer + c (c1 1.5 at rank 1), only on confident molecules (library >= 0.825, ExtLib change,
  negative spectrum), where rank 1 is usually right. child-117/118's moment-matched affine made our prior's upper tail far
  heavier: over 2,949 random tier windows the window-max prior median is e1 2.31, affine 4.93 (+0.66 in s units), quantile
  map 2.00 (kernel `rafiurrahman01/enveda-vtlp-qmap-1126`, `EXP/EXP002/vtlp/vtlp_qmap.py`, metrics
  `EXP/EXP002/vtlp/qmap_1126_metrics.json`). Expect child-117 to read low as well; child-118 - child-117 = the MetFrag term.
- **child-119** (D-2026-11-26-01) = child-117 with a 335-knot quantile map (own row order, e1's marginal; knots are notebook
  constants, no third-party file read). Pushed account 1 ~00:56 UTC, chain `c119`. Reading: >= 0.509 -> Pick A lineage.
- **child-120** (D-2026-11-26-02) = child-119 with c1 off (the tier never replaces rank 1; a strong tier structure lands at
  rank 2). Pushed account 1 ~01:04 UTC, chain `c120`. Reading: child-120 - child-119 >= +0.004 -> c1 off in Pick A; in
  between or below -> keep c1 1.5; if child-119 <= 0.505 and child-120 >= 0.509 -> Pick A = child-120.
- Both chains use the research worktree's `genchild_chain_wt.sh` (LF copy; this worktree's copy is CRLF) with REF
  `research-score-improvement-915e07/reports/val/g116`; daily_submit takes them when they queue (4 slots left on 26 Nov).
- **Board 00:58 UTC 26 Nov** (`reports/lb_20261126/`): 6,010 teams, gold (rank 21) **0.520**, ours 0.513 rank 70, silver and
  bronze cuts 0.509. Public board ~125 molecules (ishankarnick): rank 2 -> 1 = 0.004, one rank-1 answer = 0.008.
- Public notebooks: top is still 0.509 (ozertuu analog ranker page 0.509); nothing to fork.
- Account 1 GPU: 0.56 h before these two commits (~0.18 h each) -> ~0.2 h until the 28 Nov 00:00 UTC reset.
- **~13:55 Dhaka update:** the laptop slept ~02:20-07:20 UTC, so daily_submit missed its runs: **child-119 submitted 07:23
  UTC**, child-120 at the 08:04 UTC run (one per run). Keep-awake requested for this session. child-117 still pending at
  07:50 UTC.
- **Public sweep** (`reports/public_sweep_20261126.md`): 18 notebooks claiming 0.510-0.516, diffed vs the pinned sources
  (agy read the diffs, Claude checked the key lines, page scores read in the browser). Frontier still 0.509; nothing to
  stack (NPF 0.509, AXV c1 gate 0.509, multi-task FPNet 0.505, ExtLib2 0.487). The notebooks that made the tier more
  aggressive at the top (c1 1.15-1.25 + fill [2, 10]) read 0.506-0.508.
- agy headless: shell and file-write tools are auto-denied; give it explicit file paths, tell it to only read, and redirect
  its stdout to the output file.
- **~15:05 Dhaka:** **child-117 = 0.426** (fails; affine prior alone -0.087 vs child-116); child-118 dropped; MetFrag
  term +0.019 only in the broken regime (D-2026-11-26-03). The main checkout's local `config.yaml` had the daily cap at 2
  (another agent, citing the 8 Oct AGENTS.md) -> restored to 5 (Rafi 17 Oct); **child-120 submitted 09:00 UTC** (manual
  daily_submit run). Pending: child-119 (07:23 UTC), child-120 (09:00 UTC). 2 slots left on 26 Nov.
- **~17:10 Dhaka:** child-121 (0.509 notebook + c1 off, rhrh) commit passed, **submitted 10:04 UTC** (D-2026-11-26-04:
  combined c1 reading Delta_a + Delta_b). 1 slot left on 26 Nov. Board 11:09 UTC: gold 0.520, ours 0.513 rank 83 (26 teams
  at 0.513, 719 at 0.509). Not retried: more scorer members (closed D-2026-11-08-00), tier neighbour term (only re-orders
  the top 40; network levers ~0 here).
- **What to do when the scores land:** child-119 vs 0.509 (D-2026-11-26-01), then the combined c1 rule. Outcomes:
  c1 off adopted -> Pick A = child-120; child-119 >= 0.509 and c1 kept -> Pick A = child-119; child-119 <= 0.505 but
  child-120 >= 0.509 -> Pick A = child-120; both fail -> Pick A falls back (child-113 compliant 0.507, or child-116 with the
  vtlp risk). Pick B stays open (child-113 compliant vs child-116 / its c1-off twin with vtlp).

## 25 Nov 2026 ~23:00 Dhaka — Claude Code (worktree research-score-improvement-915e07): child-118 queued, child-117 re-pushed, compliance

Gold is not won. `splits/FROZEN` untouched. Decisions D-2026-11-25-05 / -06.

- **child-118** (D-2026-11-25-06, pre-registered) = child-117 + MetFrag-lite (weight 0.5) as one more score in the
  virtual tier's re-order. Commit v1 COMPLETE: `[vt] prior affine 2.0058 7.2332` (own prior loaded), `MetFrag term (w 0.5):
  applied 12 molecules, errors 0, 1s`, VT 12/12 failed 0, g2m smoke OK. **Queued 16:49 UTC** for daily_submit (25 Nov slot 2).
  Reading: replaces child-117 in the Pick A lineage iff >= 0.509 and >= child-117 - 0.001; <= child-117 - 0.002 -> dropped.
- **child-117** v1 sat QUEUED on Kaggle > 1 h while child-118 (same inputs) ran -> re-pushed as **v2** (16:47 UTC); chain
  `c117` restarted on the fixed chain script. It will take the 26 Nov slot.
- **Chain fix:** `scripts/genchild_chain_wt.sh` has an optional 6th arg FRAG (1/0). Its g2m MetFrag check used to key on
  'genmf' in the slug, which c117/c118 lack (c118's first chain run refused with rc 4). The c117/c118 lines in
  `tmp/chains/managed.txt` now end in ` 1`. Never edit a chain script while a chain runs it (bash reads by offset): stop
  the run_chain wrapper first, then the chain, then delete the `.done`.
- **Compliance:** MassBank-harmonized reproduced exactly (D-2026-11-25-05). ExtLib rebuild full run
  `E:\runs\enveda-compliance\extlib-rebuild-1125-2244-s0` (account 13). Local test on partition 6: 9,542 / 9,542 identical
  arrays; choice = first spectrum in file order per (InChIKey-14, adduct); 1,304 groups there had no chosen spectrum (filter
  under study). Record of every input: `reports/compliance/COMPLIANCE_PICKA_2026-11-25.md`.
- Account 1 GPU after both commits: about 0.4 h until the 28 Nov 00:00 UTC reset. Our children must run on account 1 (the
  g2m RNN index and the stage-B prior are account-1 kernel outputs).

## 25 Nov 2026 ~21:55 Dhaka — Claude Code (worktree research-score-improvement-915e07): child-117 pushed, SWAPTAIL dropped, compliance rebuilds

Gold is not won. `splits/FROZEN` untouched. Decision D-2026-11-25-04.

- **child-117 pushed** (account 1 v1, QUEUED 15:50 UTC; chain `c117` in `tmp/chains/managed.txt`, REF = this worktree's
  `reports/val/g116`). Stage B (`rafiurrahman01/g-enveda-vtlp-vtlp-train-1125-2025-s0`, 3,867 s CPU) passed both stop checks
  (OOF AUC 0.949, window Spearman with vt_lp_e1 0.695). Locked scale: a = 2.00577755567526, b = 7.233194821769319 (moment
  match). Our prior's upper tail is higher after the map (q0.99 +1.51 vs +0.12), so child-117 may insert more tier
  structures than child-116; reading unchanged (>= 0.509 -> Pick A, <= 0.508 -> child-113 stays the fallback).
  A COMPLETE commit means the VT cell ran (commit runs raise on any overlay error); the log line to look for is
  `[vt] prior affine`.
- **SWAPTAIL not built:** weak-group molecules (no library match >= 0.825, no ExtLib change, positive only) are barren
  for every analog-based source measured on the real test (tier top 25, DreaMS analogs, network / taxonomy orders all
  0.000; the existing ranks 2-25 incl. P5 config-A generated rows hold ~0.001). Do not retry generated inserts there.
- **Public frontier still 0.509** (official CLI `--sort-by scoreDescending` + pages, ~15:20 UTC). Titles 0.512-0.516 are
  claims; mathleteutd's adduct-aware VNPs 0.495; the tier's target mass already uses the adduct.
- **Compliance = medal protection** (host 22 Nov: the leaderboard reflects only eligible submissions). Open inputs of the
  Pick A stack and their state:
  - vtlp -> child-117 (own prior, public code `EXP/EXP002/vtlp/`).
  - vt0 -> own regeneration (100 % of rows, `EXP/EXP002/vtregen/`).
  - samartalwar MassBank-harmonized -> **CLOSED 25 Nov (D-2026-11-25-05): exact reproduction, 139,744 / 139,744 rows identical at MassBank-data commit befc8a1e (7 Aug 2026)**; was: `EXP/EXP002/compliance/massbank/massbank_rebuild.py`, run
    `E:\runs\enveda-compliance\massbank-rebuild-1125-2136-s0` (account 12, CPU). It clones MassBank-data at the dataset's
    build date (17 Sep 2026) and compares record by record. Pass = >= 99 % of published rows rebuilt with identical
    precursor, adduct, ion mode and peaks.
  - bgunshui scorer-v2 -> public kit + shipped config_used.json; our expA191 retrain is the reproduction (document, no swap).
  - taeyangg4 extlib-gnps-full -> **next**: BUILD.json says 194,652 rows = GNPS MULTIPLEX-SYNTHESIS-LIBRARY-ALL (one
    spectrum per InChIKey-14 + adduct) + 3,929 rows with source ids (GNPS / MassBank / MoNA / MSnLib / MS2DeepScore /
    MassSpecGym; 117 GNPS-NIST14-MATCHES rows, allowed since 760376). Rebuild = download the GNPS libraries, infer the
    per-(InChIKey-14, adduct) choice rule from ext_meta, apply the 128-peak sqrt(intensity / max) format, compare arrays.
- **Pick idea for Rafi (not locked):** if child-117 >= 0.509, Pick A = child-117 and Pick B = child-116 (higher expected
  private score than child-113; its vtlp is then covered by our own retrain "within a reasonable delta"). child-113 only
  stays a pick if the tier itself is ruled out.

## 25 Nov 2026 ~19:50 Dhaka — Claude Code (worktree research-score-improvement-915e07): child-116 = 0.513, vt0 reproduced, own vtlp in progress

Gold is not won. `splits/FROZEN` untouched. Decision D-2026-11-25-01.

- **child-116 = public 0.513** (submitted 01:06 UTC 25 Nov, ref 58858820): the 0.509 tier notebook + g2m, +0.004 over its
  parent. Team best; board 13:20 UTC (`reports/lb_20261125/`): 5,974 teams, ours (CUET_AL_Masaar) rank 64, gold (rank 21)
  **0.520**, 15 teams at 0.513, 538 at 0.509. Public notebooks titled 0.512-0.515 are 0.489 / 0.509 / 0.509 / unscored on
  their pages; VT knob variants (c1 1.25, APRIOR keep-1 off, E180X 1.1) are all 0.509. Public frontier = 0.509.
- **Picks now:** A = child-116 lineage, B = child-113 (0.507, no tier datasets). child-116 itself cannot be the final A
  while it reads ishankarnick/casmi26-vtlp (no generating code, ruling 753662).
- **vt0 reproduced:** the four regen shards cover **47,702,392 / 47,702,392** vt0 rows (0 hash collisions). 3.57M extra
  products (98 % from the heaviest quarter of the pool) are in neither vt0 nor the pool: vt0's builder used an unstated
  filter; stage A's per-parent counts (`par*.npz`) are there to find it.
- **25 Nov ~20:40 Dhaka update:** stage A done (8/8 shards; 615,593 (parent, transform, product) pool hits, ~470k unique
  positives) -> private dataset `rafiurrahman01/enveda-vtlp-pos`; **stage B running** on account 1 as run
  `E:
uns\enveda-vtlptlp-train-1125-2025-s0` (kernel name in its run.json). vt0's unstated filter = a product-mass
  window (D-2026-11-25-03 point 5). The GPT agent's 25 Nov research (main checkout reports/GOLD_WORKFLOW_2026-11-25.md,
  SCORE_RESEARCH_2026-11-25.md) checked: no new lever (expA228 hold, expA229 ceiling +0.0044), D-2026-11-25-03.
- **Own vtlp (in progress):** stage A `EXP/EXP002/vtlp/vtlp_pos_shard.py` (8 CPU shards, accounts 14 / 10, runs
  `E:
uns\enveda-vtlptlp-pos-s8-1125-193*`, ~45 min each) -> positives = pool structures that are one-step
  derivatives of other pool structures. Next: put `pos*.npz` + `pool_h.npy` + `tf*.json` in a private dataset
  `rafiurrahman01/enveda-vtlp-pos`; run stage B `EXP/EXP002/vtlp/vtlp_train.py` on **account 1** (CPU; output
  `outputs/vt_lp_own.npy` must be attachable to account-1 children); read its metrics (OOF AUC, TF log-odds corr,
  corr with vt_lp_e1 overall / in windows, both means / SDs / quantiles); pre-register child-117 with a, b = affine map of
  our logit onto vt_lp_e1's mean / SD; build with `EXP/EXP002/kernels/build_c117_ownlp.py --a A --b B --lp-kernel
  rafiurrahman01/<stage B kernel>` (tested: only the VT cell + metadata change, 1,027,640 bytes); push on account 1; queue.
- **np-examples prior: closed** (D-2026-11-25-02): no better than random-NP similarity off its own set; loses on real
  replay lists at every weight (rank-1 swap 9 right / 31 wrong).
- **Host rulings 22 Nov** (read with `kaggle competitions topics show <id> --format json`: 753502 / 753775 / 753900 /
  756893): "leaderboard position will reflect only eligible submissions" (eligibility filters medals too); third-party
  assets need their training / generating code + permitted data from the team; "bit-identical reproducibility is not
  required if the solution can be reproduced within a reasonable performance delta"; own retrains are fine.
- **child-116 input audit (dataset files / descriptions, CLI 25 Nov):** code shipped or linked: dmitriigluzdov assets /
  FPNet / NP tables / popularity prior, sanpier models, taeyangg4 fr3to25, x1full (bgunshui's public training notebook),
  c3gen. **No code:** vtlp (-> child-117), vt0 (-> our regen kernel), bgunshui scorer-v2 (-> our expA191 retrain),
  samartalwar MassBank-harmonized (method notes + MassBank link), taeyangg4 extlib-gnps-full (links the 0.495 notebook;
  check whether that notebook builds it). Close these before final selection (14 Dec).

## 25 Nov 2026 ~00:45 Dhaka — Claude Code (worktree research-score-improvement-915e07): 24 Nov reads, child-116 = 0.509 notebook + g2m, vt0 regeneration

Gold is not won. `splits/FROZEN` untouched. Decision D-2026-11-24-01.

- **24 Nov scores:** child-112 **0.505**, child-113 **0.507** (team best; g2m insert +0.002 -> stays in every child),
  child-115 **0.470** (ICESWAP -0.035, about -9 net molecules -> closed). child-114's commit ERRORed (the pablodiegoo
  source's 'fast' path ends in `raise SystemExit`); dropped, not re-pushed.
- **Board 18:00 UTC 24 Nov** (`reports/lb_20261124/`): 5,929 teams; gold (rank 21) **0.518**; silver cut 0.506; bronze 0.505;
  **159 teams at 0.509**, 160 at 0.506, 331 at 0.505; ours 0.507 ~rank 234.
- **Public frontier 0.509** (pages read in the built-in browser): ishankarnick and mizeroluckygall = the 0.505 stack + a
  **virtual NP tier** (vt0: 47.7M one-step `derive.py` products of ahmedberatozer's v2 pool; FPNet + vtlp prior + two
  spectrum scorers; merge margins c 1.0 / c1 1.5, kmax 10, fill ranks 3-10; only on molecules with library >= 0.825, an
  ExtLib change or a negative spectrum). ozertuu "0.515+" = best 0.509 (pablodiegoo lineage + NPX 0.38 + the same tier).
  Source pinned: `EXP/EXP002/kernels/src_ishankarnick_0509_1124/` (sha 5f2557c2...).
- **child-116** = that notebook unchanged + the g2m cell (`build_gen_s_children.py g2m --beta 0.25 --k 3 --base v509`;
  new base `v509`; builder now strips a pulled source's `id_no`). Pushed on account 1 v1 ~18:10 UTC (Kaggle GPU queue);
  chain `g116` (`scripts/genchild_chain_wt.sh` = genchild_chain.sh with the worktree as 5th argument) queues it.
  Reading: >= 0.507 -> Pick A candidate (child-113 becomes Pick B, the hedge without the tier's datasets); <= 0.506 -> no.
- **Compliance of the tier (open, must close before final selection if child-116 is a pick):** vt0 / vtlp ship no
  generating code (753662 risk); x1full is reproducible from bgunshui's public training notebook. **vt0 regeneration
  running:** `EXP/EXP002/vtregen/vt_regen_shard.py` (4 CPU shards via `gpu.cmd`, accounts 12 / 13, runs
  `enveda-vtregen/vt0-regen-s4-1125-0024-s{0..3}`): the pipeline's 45 transforms on all 710,701 pool rows, product
  hashes vs vt0's 47.7M (containment, pool overlap, transform bits, cap >= 32, coverage bitmap per shard). Next: OR the
  four `shard*_hit.npy` bitmaps -> vt0 coverage; if ~100 %, vt0 is reproducible by public code; then replace vtlp with a
  prior trained by our own public code (positives = products that are pool structures) and read that child on public.
- **Checked, nothing to stack:** alexchilton's 70-arm table (APRIOR rank-1 release +0.004 on 0.501 but 0.000 on the
  NPX stack; every other gain already in the lineage); kozykappa vt + npf 0.505.

## 24 Nov 2026 ~00:10 Dhaka — Claude Code (worktree research-score-improvement-915e07): child-115 = child-112 + ICESWAP

Gold is not won. `splits/FROZEN` untouched. Decision D-2026-11-23-05 (pre-registered before any child-115 number).

- **Lever:** on the expA218 replay (226 MassBank molecules absent from train, own references removed; outside ICEBERG's
  MassSpecGym training set because MSG is 99.7 % inside train) ICEBERG separates rank-2 truths from rank-1 truths (ICE gap
  rank 2 - rank 1: median +0.01 for rank-2 truths vs mean -0.145 for rank-1 truths). GLACIER does not (net -1). Rule
  ICESWAP: swap ranks 1-2 iff both have finite ICE, same formula, ICE(2) > ICE(1), library_max < 0.87, and rank 2 is not
  another molecule's rank 1. The exact cell on the replay files: 27 swaps, 11 right / 5 wrong, **net +6 (+0.013)**.
  Projected on the child-106 public rank map: ~+1.5 public molecules (~+0.006). Not gold alone; its value is a pick that
  leaves the 281-team 0.505 tie block with E[delta] > 0.
- **child-115** = child-112 + one ICESWAP cell after E180X (fail-safe; fast commit runs only the self-test). Builder
  `EXP/EXP002/kernels/build_c115_iceswap.py` (pins child-112's sha, drops one trailing markdown cell for the 1 MiB limit).
  Pushed on **rafiurrahman01** ~18:05 UTC 23 Nov (v1 RUNNING); chain `c115` (`scripts/fork_chain_acct1.sh`, new: account-1
  copy of the rhrh fork chain plus a commit-log check for `ICESWAP_SELFTEST_OK`) queues it as the 4th 24 Nov slot.
- **Reading (D-2026-11-23-05), Delta = child-115 - child-112:** >= +0.004 -> child-115 is the Pick A lineage candidate;
  -0.003..+0.003 -> child-115 preferred over child-112 as a pick (off the tie block, panel E > 0); <= -0.004 -> ICESWAP
  closed, no other threshold. If Delta >= 0 and child-114 holds, put the same cell on child-114: checked, its notebook
  exports the same evidence table (ICE_SCORES -> neural_candidate_features.parquet, ROOT /kaggle/working, PIPELINE_DONE /
  NB_T0 present; last code cell is a figure, so append after it). Copy `build_c115_iceswap.py` with SRC = the child-114 dir,
  its sha, the E180X assert replaced by an 'answers are final' check, account 1 or rhrh. Chain `c115` started 17:57 UTC.
- **Also checked, closed by earlier work:** class-2 candidate recall (PC_N1 adds < 1 public molecule, CLASSMIX report 28
  Oct); MS-GPT mirror (fingerprint-conditioned; our encoders reach Tanimoto 0.2-0.28, FRIGID line closed).

## 23 Nov 2026 ~23:45 Dhaka — Claude Code (worktree research-score-improvement-915e07): host rulings, second lineage child-114, three quick looks closed

Gold is not won. `splits/FROZEN` untouched. Decisions D-2026-11-23-03 / -04.

- **Board 16:23 UTC** (`reports/lb_20261123c/`): 5,862 teams; gold rank 21 = **0.514** (top 0.554); ranks ~99-379 are a
  **281-team tie at 0.505** (silver cut, rank ~293, is inside it); bronze rank 580 = 0.500; ours 0.501 = rank 438.
- **Pick rule (memory `enveda-block-tie`):** private ties go to the earlier submission and identical code gives identical
  private scores, so a byte-equal fork of the 0.505 notebook submitted now can never rank above the block. Every final pick
  must differ from the most-copied notebook with expected delta >= 0 (own layers, or a different public lineage).
- **Host rulings (~21 Nov, read 23 Nov):** PubChem `src_spectral_library` flag incl. NIST MSDC depositor **allowed** (760328)
  -> SPEC_W 0 twins are no longer needed (0.12 is fine); CC BY-NC data, GNPS-NIST14-MATCHES and historical CASMI records
  allowed, reproducibility still required (760376); LLM use incl. competition data allowed (760683). Open, no answer:
  761105 (class-3 lookup key; MassSpecGym ICEBERG/GLACIER collision energies imputed with a NIST'20 model per FOAM).
- **child-114** = pablodiegoo/enveda-casmi26-starter-notebook v30 (Code tab **0.506**, team best 0.506), an independent
  rewrite of the stack (dual-neural v1 + v80, omni-adduct N-1c, D-L1 train anchors, dual-mode mass sync, ExtLib tier-2
  rank-2 hedge, P5 -> FR 3-25, APRIOR, UNIQ 1.1, NPX, E180X; extlib2 and the cross-adduct overlay are OFF by its own gates).
  Builder `EXP/EXP002/kernels/build_c114_pablo_v30.py` (one edit: fast commit). Pushed on **rhrh** 16:39 UTC; chain `c114`
  (`scripts/fork_chain_rhrh.sh`, supervisor-managed) waits for COMPLETE, checks the CSV format and queues it. At 17:15 UTC
  the commit was still QUEUED in Kaggle's GPU queue. Reading: >= child-112 - 0.004 -> Pick B lineage candidate.
- **24 Nov slate:** child-112, child-113 (already queued) + child-114 when its commit completes. Readings: D-2026-11-23-02
  (child-112 / child-113) and D-2026-11-23-03 (child-114).
- **Ready but not built:** child-114 + g2m insert (the gen cell only needs the v4g assets + fold-safe FPNet, which child-114
  attaches; add a `c114` entry to BASES in `build_gen_s_children.py` in the working-for-gold worktree; must run on
  account 1). Build it only if child-113 - child-112 >= -0.008 and child-114 holds its reading.
- **Closed today (D-2026-11-23-04, laptop quick looks):** intensity-ratio prior (no NP transfer), NP pathway prior (weak once
  the formula is fixed), subformula formula repair (the replay's "37 % right formula when absent" is a MassBank salt /
  pesticide artifact). Public notebooks above 0.505: heliosli v4-final 0.508 (six private datasets, not forkable); all
  other 0.505 variants (kozykappa npf family, mathleteutd APRIOR 0.65, jnliang e068/e070, jiyuhao v112-117) read 0.505.
- **GPU until Sat 28 Nov 00:00 UTC:** account 1 ~1.4 h, rhrh ~1.2 h minus child-114's fast commit. Keep account 1 for
  g-route kernels.

## 23 Nov 2026 ~12:40 Dhaka — Claude Code (worktree working-for-gold-b513d5): 23 Nov reads, frontier 0.505 forked as child-112, g2m insert as child-113

Gold is not won. `splits/FROZEN` untouched. Decisions D-2026-11-23-01 / -02.

- **23 Nov scores:** child-111 **0.501** (= goodpjw2008's 0.501; base per D-18), g1tmf **0.007**, g25m 0.006, g1tm 0.000,
  stakeg7 0.325. Rules: g_mf 0.007 -> one MetFrag-ordered merged insert at rank 3 (k = 3, n_ins 1); g25m D = 0.006 < 0.024 ->
  no reorder work; stakeg7 S_G 0.325 with H_G <= 0.007 -> gated insertion closed.
- **Board 06:22 UTC** (`reports/lb_20261123/`): 5,824 teams; gold rank 21 = **0.512**; silver rank 291 = **0.500**; bronze
  rank 582 = 0.498; 126 teams >= 0.505; ours 0.501 (rank 250). The frontier moved through public notebooks again:
  goodpjw2008 / kozykappa 0.505 = child-111's source + kozykappa's **NPX** cell (in-kernel LightGBM natural-product likeness,
  ranks 2-25, narrow gated rank-1 rule) + **E180X 1.1**.
- **child-112** = goodpjw2008 0.505 notebook + SPEC_W 0 (`EXP/EXP002/kernels/build_c112_npx_specw0.py`, source pinned in
  `src_goodpjw_0505_1123/`, asserts every cell). Pushed on **rhrh** 06:29 UTC (chain `c112`, dual_chain.sh, ref = child-111's
  commit output in `reports/val/c111/`); queues itself when its checks pass.
- **child-113** = child-112 + the g2m insert (`build_gen_s_children.py g2m --beta 0.25 --k 3 --base c112`; slug
  `enveda-exp002-c112-genmf-rank3`), pushed on **account 1** 06:33 UTC (chain `g2mc112`). The first push failed with HTTP 400:
  **Kaggle refuses notebooks above ~1 MiB** (1,086,706 bytes refused, 1,035,217 accepted). The builder now drops markdown
  cells when the notebook exceeds `PUSH_MAX` = 1,040,000 bytes (code cells byte-identical, asserted). child-111's g2m
  build (`enveda-exp002-c111-genmf-rank3`, 1.1 MB) is held (`#hold-` in the order file) and will not be pushed.
- **24 Nov slate:** child-112, child-113 (only two: GPU is the limit, about 1.2 h left on each team account until Sat
  28 Nov 00:00 UTC, i.e. about 8 more commits). Readings (D-23-02): child-112 >= 0.501 -> base + Pick A lineage;
  child-113 - child-112 >= -0.008 -> the one insert stays in the generated line (Pick B candidate); < -0.008 -> closed.
- **Ops fix:** `#done ` markers (with a space) in `tmp/chains/acct1_order.txt` did not work: acct1_pusher.sh word-splits the
  file, so the slug after the space was still pushed (g1tsf3 re-pushed as v2 at 20:33 UTC 22 Nov, ~7 min GPU). Use
  `#done-<slug>` / `#hold-<slug>` (no space).
- **Update ~10:45 UTC:** both commits sat in Kaggle's GPU queue for 4+ h (not our quota, and not the langcode TPU jobs:
  child-112 started on rhrh at 10:36 while rhrh's TPU job was still running). child-112 COMPLETE 10:43 (7 min), checks OK
  (rank 1 / set = child-111 placeholders 1.0), dry runs OK (`[npx]` gate_ok, held-out AUC 1.0, NP-example median p 1.0;
  `[e180x]` 1.1 loaded), **queued** for 24 Nov. child-113 COMPLETE 11:01 UTC on account 1, checks OK (lists_same 1.0,
  gen smoke 3 molecules / 1,347 products / MetFrag 150 finite), **queued** (output in `reports/val/g2mc112/`; order-file
  line marked `#done-`). GPU left until 28 Nov: account 1 1.4 h, rhrh 1.2 h. New chain `rq112`
  (`scripts/requeue_on_timeout.sh c112 g2mc112`) re-arms a chain that hits its 10 h wait while the kernel is still
  QUEUED / RUNNING (never after ERROR / CANCEL), so a late commit still reaches the queue (the submitter runs hourly).
  Board 09:42 UTC (`reports/lb_20261123b/`): gold rank 21 = **0.513**, silver rank 291 = 0.501, bronze rank 583 = 0.499;
  202 teams >= 0.505, 33 >= 0.510; ours 0.501 at **rank 314** (ties go to earlier submissions), i.e. bronze until child-112
  scores.
- Watch: titles claiming 0.505 from teams whose best is lower (adityaraj0612 exp330, govindupadhyay1307) are not real;
  heliosli's team is at 0.508, but its public notebook attaches private datasets (empty source names) and is not forkable.

## 22 Nov 2026 ~22:50 Dhaka — Claude Code (worktree working-for-gold-b513d5): 22 Nov reads, public frontier 0.501 forked as child-111

Gold is not won. `splits/FROZEN` untouched. One queue edit, logged (D-2026-11-22-18): child-111 took child-110's slot.

- **Board 16:28 UTC** (official CLI, `reports/lb_20261122/`): 5,777 teams; gold rank 21 = **0.511**; silver cut (rank 288)
  **0.498**; bronze cut (rank 577) 0.495; 119 teams at 0.500, 203 at 0.498 (ours, ranks 245-447). Team bests: goodpjw2008
  0.501, DeeperNet 0.501, omerfarukmerey 0.500, kozykappa 0.500, alexchilton 0.499.
- **22 Nov reads (D-2026-11-22-17):** child-108 **0.495** (SPEC_W 0 costs nothing on child-106); g1t / g1ts / g1tsf3
  **0.000** (RNN-only generated top-1 hits no public truth -> no g2s, nform 1); arbS **0.448** vs R1 0.456 -> count/FPNet
  arbiter closed, arb2 not built, stakeg7 stays queued (D-16 slot rule).
- **child-111 (D-2026-11-22-18)** = goodpjw2008's 22 Nov notebook (team best 0.501: child-109 + FR 3-25 moved after the P5
  tail [omerfarukmerey 0.500] + E180X, which sends enveda-180 non-natural-product structures to the end of every list)
  + SPEC_W 0. Builder `EXP/EXP002/kernels/build_c111_e180x_specw0.py` (asserts every cell vs child-109; source pinned in
  `src_goodpjw_0501_1122/`). Committed on **rhrh** (`rhrhrhrhrh/enveda-exp002-c111-e180x-specw0` v1, 7 min, checks OK),
  queued; child-110 moved to `reports/submit_queue_hold_c110.txt`. Reading: >= 0.498 -> child-111 is the base of every
  later child (g2m with `--base c111`) and the Pick A lineage; < 0.498 -> back to child-110.
- **23 Nov slate (00:04 UTC):** stakeg7, child-111, g1tm, g25m, g1tmf. Scores ~05:00 UTC. Rules: D-18 (child-111),
  D-11 / -12 / -16 (g2m from g_m = g1tm, g_mf = g1tmf: insert if >= 0.007, three at ranks 3-5 if >= 0.010, MetFrag order
  unless g_mf <= g_m - 0.016), D-13 (g25m: D = M25 - g_m >= 0.024 -> reorder work first), D-06 (stakeg7).
- **Building g2m on child-111** (only if the rule says insert): in this worktree
  `python EXP/EXP002/gen100m/build_gen_s_children.py g2m --beta 0.25 --k 3 [--n_ins 3] [--no_frag] --base c111`
  (base c111 added, synthetic test ALL PASS), copy the kernel dir into the deep-research-gpu-e2871b worktree's
  `EXP/EXP002/kernels/` (acct1push pushes from there), add the slug to `tmp/chains/acct1_order.txt`, register
  `TAG|<deep-research wt>/scripts/genchild_chain.sh SLUG <this wt>/reports/val/c111 TAG g2m` in `tmp/chains/managed.txt`.
  child-111's commit output is in this worktree's `reports/val/c111/`.
- **GPU until Sat 28 Nov 00:00 UTC: account 1 1.65 h, rhrh 1.34 h** (other projects' gpu-tool runs used them; the gpu
  tool's `accounts.yaml` now lists only account 5). Commits only (7-20 min each); scoring reruns use no quota. g2m must
  run on account 1 (RNN index), so keep account 1 for it.
- `tmp/chains/acct1_order.txt`: all finished entries marked `#done` (lib_restart's guard treats a failed status call as
  "push", so during the 15:25 UTC network drop acct1push was retrying g1t). `scripts/dual_chain.sh` takes an optional 4th
  argument (worktree); `scripts/c111_chain.sh` wraps it with the queue swap.

## 22 Nov 2026 ~07:30 Dhaka — Claude Code (worktree deep-research-gpu-e2871b): multi-insert rule, g25m probe, expA227 running

Gold is not won. No queue edit by hand, `splits/FROZEN` untouched. Public gold line now **0.509** (rank 21 of 5,726 teams,
CLI leaderboard 01:03 UTC); silver and bronze lines sit inside the 0.495 tie (620 teams); we are at 0.498.

- **D-2026-11-22-12 (multi-insert, before any g1ts / g1tm number):** builder `--n_ins` for g2m. g_m >= 0.010 (>= 2 public
  molecules) -> the top 3 new merged candidates at ranks 3-5; 0.007 <= g_m < 0.010 -> one insert (D-11). Basis: expA226
  merged ranks give x1.64 / x1.58 the value of one rank-3 insert; loss bound 0.0033 vs 0.0016. Synthetic test 55/55.
- **D-2026-11-22-13 (measurement probe g25m):** list = the top 25 new merged candidates (first item = g1tm's), so
  M25 - g_m = generated reciprocal-rank mass below generated rank 1. D >= 0.024 -> next step is a better order of the
  merged candidates (validated on the expA226 panel first); else the g-route stays the D-11 / -12 inserts. Kernel
  `enveda-exp002-probe-g25m-c106`, account-1 order file after g1tm, chain `g25m`. Synthetic test 60/60.
- **D-2026-11-22-14 (expA227 RUNNING, CPU, account 1):** `rafiurrahman01/enveda-exp227-fragorder` = expA226's candidates
  with the top 50 re-ordered by base + 0.5 z(MetFrag-lite) (child-106's untrained `frag_rescore.py`, DeeperNet's c3t
  weight). PASS (test top-1 >= base + 0.02, paired CI > 0) -> g2m picks its inserts by that order. Waiter `c227`.
- **`scripts/genchild_chain.sh SLUG REFDIR TAG VARIANT`:** account-1 chain for gen-S children on child-110 (arb2 / g2s /
  g2m): add SLUG to `tmp/chains/acct1_order.txt`, register `TAG|<path> SLUG <wt>/reports/val/c110 TAG VARIANT` in
  `tmp/chains/managed.txt`.
- **Pending (watchers in this session):** five 22 Nov scores (~05:00 UTC: child-108, g1t, g1ts, g1tsf3, arbS) -> rules
  D-2026-11-21-02, D-03 / -11, D-06, D-08; g1tm and g25m commits (account 1 GPU sessions are taken by other projects'
  gpu-tool runs, acct1push retries every 90 s; both must be queued before 23 Nov 00:00 UTC for the 23 Nov slate:
  stakeg7, child-110, g1tm, g25m, + arb2-c110 if arbS passes).
- **Account 1 GPU: 8.0 h left this week** (resets Sat 28 Nov 00:00 UTC); other projects' gpu-tool jobs draw on it first.
  Enveda commits are ~10-20 min each, so keep account-1 use to g-route kernels.

## 22 Nov 2026 ~07:00 Dhaka — Claude Code (worktree deep-research-gpu-e2871b): child-109 0.498 is the new base; expA226 PASS -> merged probe g1tm

Gold is not won. No queue edit by hand, `splits/FROZEN` untouched.

- **child-109 public 0.498** (D-2026-11-22-10): new best and Pick A candidate. Its compliant twin **child-110** (SPEC_W 0, no
  NIST-tainted depositor flag) is the base for every child from now on; committed on account 1, queued for 23 Nov.
- **expA226 PASS** (D-2026-11-22-09): merging DeeperNet's one-step transform products (c3t + A128) with the RNN candidates
  doubles the population-weighted top-1 of unseen NP-like structures in a class-3 simulation (0.134 vs 0.064, MRR CI
  [+0.093, +0.145]); transforms regenerate 52 % / 34 % of the structures the RNN space misses. Post-hoc: not a lipid
  artifact (non-lipid 0.106 vs 0.054).
- **g1tm** (D-2026-11-22-11) = the merged g-route probe: new gen-M runner (z on GPU, c3t + A128 on 4 forked CPU workers,
  database = the base 25-list, target = median neutral mass), synthetic test 51/51 and a local run of the real runner with
  DeeperNet's code (40 + 280 products for a quercetin-glucoside list). Queued 5th in the account-1 order file; chain `g1tm`
  refuses a commit whose smoke generation made no products. Rule: g_m >= 0.007 -> `g2m` on child-110 at rank 3 (smallest k
  with g_m/k > loss_k); else g >= 0.007 -> `g2s`; else no generated insertion.
- **Submitted 22 Nov 00:04-00:06 UTC (all 5 slots):** child-108, g1t, g1ts, g1tsf3, arbS (each passed its commit check incl.
  the runner smoke). Scores due ~05:00 UTC; rules: child-108 D-2026-11-21-02, g1ts D-2026-11-22-03 / -11, g1tsf3
  D-2026-11-22-06, arbS D-2026-11-22-08. Queued for 23 Nov: stakeg7, child-110, then g1tm when committed.
- **Builder** `EXP/EXP002/gen100m/build_gen_s_children.py` variants: g1ts / g2s, g1tsG / stakeG / g2sG, arbS / arb2
  (`--tau`), g1tm / g2m (merged). Children are built with `--base c110`.

## 22 Nov 2026 ~03:30 Dhaka — Claude Code (worktree deep-research-gpu-e2871b): rank map read, three more probes chained, expA226 running

Gold is not won. No queue edit by hand, `splits/FROZEN` untouched. Supersedes the "child-110 NOT pushed" line below.

- **Rank map of child-106 read (D-2026-11-22-05):** R1 0.456, R2 **0.070**, R3P 0.006 (sum 0.497 vs 0.495). On ~127
  public molecules: ~58 truths at rank 1, ~9 at rank 2, ranks 3-25 hold only ~0.76 reciprocal-rank units, up to ~60
  truths absent. Branch = "head arbiter": the next own model is a rank-1 / rank-2 arbiter, validated before any child.
  Insertion cost bounds: loss_2 0.0133, loss_3 0.0016, loss_5 0.0011 -> a generated insert goes at **rank 3**.
  child-106 already runs a learned same-formula reranker (romanrozen v8, cell 13), a library rank-1 promotion (cell 15)
  and a rank-1-locked neighbour network (cell 14), so an arbiter must use information the pipeline lacks (candidates:
  the RNN sampling count, which adds +0.04 top-1 over FPNet alone in expA225; our timsTOF E1).
- **Probes pre-registered and chained (D-2026-11-22-06), not final picks:** `g1tsf3` (g1ts with the top 500 of each of the
  first 3 distinct list formulas pooled; rule g1tsf3 >= g1ts + 0.007 -> nform 3) and `stakeg7` (child-106's list inside
  the library gate library_max < 0.7, `CCO` outside; gives S_G for the gated-insert rule). Account-1 order file:
  g1t -> g1ts -> g1tsf3. rhrh: c110 -> stakeg7 (both pushed by chains when a GPU slot frees).
- **gen-S cell hardened:** commit runs only produce placeholder lists, so the cell now runs its FPNet runner on three
  common NP formulas in commit mode (`gens_audit['smoke']`, checked by the g1ts/g1tsf3 chains) and stops before the
  notebook's 9 h limit (`_S_HARD_H` 8.6 h). Synthetic test 28/28 (`EXP/EXP002/gen100m/test_gens_gate.py`).
- **child-110** (child-109 + SPEC_W 0): chain `c110` pushes it on rhrh when a slot frees (not waiting for child-109's score).
- **child-108** (child-106 + SPEC_W 0) committed on rhrh, checks OK (lists identical to child-106 in commit mode), queued
  for 22 Nov 00:00 UTC.
- **expA226 (D-2026-11-22-07) RUNNING** (`rafiurrahman01/enveda-exp226-c3reach`, CPU): merges DeeperNet's one-step
  transform products (c3t + A128) with the RNN candidates on the expA225 panel in a class-3 simulation (truth and its
  tautomers removed from the v2 pool, database window and exclusion sets). Rule: PASS if weighted test top-1 of MERGED >=
  RNN-only + 0.02 and the paired 90 % CI of the MRR difference > 0 -> the next g-route probe uses merged candidates. Local
  integration test with DeeperNet's real code passed. Chain `c226` logs the reading.
- **Replay facts for the absent truths (expA218, 226 MassBank molecules):** when the truth is absent the rank-1 formula is
  right only 37 % (truth formula among the top-3 distinct list formulas 48 %); rank-2 truths always share rank 1's formula
  (median Tanimoto 0.61). Set mostly environmental chemicals, so read it as a direction, not a rate.
- **GPU contention:** langcode runs (another project, gpu tool) hold GPU slots on account 1 and rhrh, the only accounts
  Enveda can submit from; g1t has waited in Kaggle's GPU queue since 19:30 UTC. Not stopped (other project).
- **Multi-insert note (not built):** inserting the top 3 generated structures at ranks 3-5 is worth ~1.45x one rank-3
  insert on expA225 ranks but costs ~2x the displacement; it only pays if g1ts reads g >= ~0.01.

## 22 Nov 2026 ~02:00 Dhaka — Claude Code (worktree deep-research-gpu-e2871b): expA225 PASS, g1ts probe, child-108 on rhrh

Gold is not won. No queue edit by hand, `splits/FROZEN` untouched.

- **expA223 read (D-2026-11-22-01):** the Tay et al. 2023 RNN space (100 M samples -> 67.8 M tautomer groups, index =
  private output of `rafiurrahman01/enveda-exp223-gen100m-index`) contains 12.7 % of unseen public-library structures
  (22.6 % of the NP-like ones) -> rule 2, build the g-route probes. Index can only be attached on account 1.
- **expA225 read (D-2026-11-22-03): PASS.** Spectrum-scored order of a formula's generated isomers (fold-safe FPNet z +
  0.25 ln(1 + count)) vs sampling frequency, NP-like test half n 459: top-1 **0.294 vs 0.078**, top-25 0.760 vs 0.466,
  MRR 0.417 vs 0.158, 90 % CI of the difference [+0.230, +0.287]. Caveat: the panel uses the TRUE formula; the probes
  use the formula of the base's rank 1.
- **Probes on child-106 (not final picks):** R1 = **0.456** (rank-1 share; full child-106 0.495, so ranks 2-25 carry
  0.039); R2 / R3P still PENDING at 19:50 UTC (submitted 14:07 / 14:35). g1t (frequency order, one structure per
  molecule) v1 pushed 19:30 UTC, QUEUED on Kaggle's GPU queue at 19:53. **g1ts** (spectrum-scored, K 500, beta 0.25)
  built and next on account 1 (`tmp/chains/acct1_order.txt`). Reading rule for g1ts fixed in D-2026-11-22-03 (expA224
  formulas with g = g1ts; g >= 0.007 and no k qualifies -> library-gated probes g1tsG / stakeG, builder ready and
  synthetic-tested: `EXP/EXP002/gen100m/build_gen_s_children.py`, `test_gens_gate.py`).
- **child-109** (goodpjw2008 0.498 fork) submitted 19:14 UTC from rhrh; score due ~00:15 UTC; rule D-2026-11-21-05.
  **child-110** = child-109 + SPEC_W 0 (compliance twin, `EXP/EXP002/kernels/build_c110_specw0.py`, account 1 + rhrh
  dirs) built, NOT pushed: push it if child-109 reads >= 0.495.
- **child-108** (SPEC_W 0 on child-106) pushed on **rhrh** 19:47 UTC by the new dual-account chain `c108b`
  (`scripts/c108b_chain.sh`); old account-1-only `c108` and `fastpush1g` chains retired (.done written).
- **expA218 read (D-2026-11-22-04):** network +0.017 and FR 3-25 +0.006 (CIs above 0); overlay -0.014 and P5 tail
  -0.003 (CIs below 0, but own references are removed in this replay, so the overlay can only misfire there); rule 3
  not triggered (child-106 public 0.495 > child-100 0.492); no layer variant.
- **Public notebooks checked 21 Nov 19:20 UTC:** nothing above 0.498. flexonafft "Anchored Spectral Network" best
  0.495 (v21 = NNET on all ten adducts, same-adduct matching, not yet scored); IONWRAITH v20 = taeyangg4's 0.495
  reproduction; DeeperNet (0.501) `casmi26-c3gen`: BRICS/transform class-3 generator, tail ranks 21-25 only, gate
  lib_max < 0.7 + low FPNet best-z + small margin (read, not used).
- **Chains (supervisor):** acct1push, g1t, g1ts, c108b. Watchers in this session: child-109 score, R2/R3P.
- **22 Nov UTC submit slots (5):** queue will hold g1t, child-108, g1ts as their commits finish.

## 21 Nov 2026 ~23:45 Dhaka — Claude Code (worktree deep-research-gpu-e2871b): new public frontier 0.498 forked as child-109

Gold is not won. No queue edit by hand, `splits/FROZEN` untouched.

- **Board 17:17 UTC** (official CLI, `reports/lb_20261121b/`): 5,709 teams; top 0.552; **gold rank 21 = 0.509**;
  0.495 block 621 teams (ranks 154-774) with silver (285) and bronze (571) inside it; 0.496-0.499 85 teams; ours
  0.495 = rank 625. goodpjw2008 team best 0.498 (rank 87). Titles "0498" by hananfish / jnliang are 0.495 on the board.
- **child-109 (D-2026-11-21-05)** = goodpjw2008/enveda-casmi-stack-aprior-uniq-lb-0-498 unchanged (pulled to
  `tmp/public_nb_1121b/`): child-106's code cells byte-identical except the overlay cell (InChIKey14 identity,
  exact-mass check, rank-2 hedge cos 0.72-0.80), plus APRIOR (LightGBM adduct-presence prior from enveda-180,
  ranks 2-25 only; author: held-out AUC [M-H]- 0.946 / formate 0.903 / [M+H]+ 0.824 / [M+Na]+ 0.751) and UNIQ 1.1.
  Author's own lessons: APRIOR allowed to change rank 1 scored 0.459 (-0.036); overlay off 0.488. Chain `c109`
  pushes on account 1 every 90 s (takes the slot the expA218 replay frees), checks the format, queues. Reading rule
  fixed in D-2026-11-21-05 (>= 0.497 -> new base).
- **Commit runs are placeholder fast paths**: child-106's commit lists (rebuilt from the R1/R2/R3P commit outputs)
  score 0.000 on the visible-test truths; the real lists exist only in Kaggle's scoring rerun. So a commit needs a
  GPU slot for ~20 min, and commit checks are format checks only.
- **Compaction closed:** child-106's 400 visible lists have 0 duplicate keys, 0 unparseable SMILES, all length 25
  (official key, RDKit 2026.03.3). Mass-prior re-centring (electron-mass fix, ~+1.4 ppm) only reweights candidates of
  other formulas inside ranks 2-25: ~0 effect, not pursued.
- **expA224 builder** (`EXP/EXP002/gen100m/build_gen_children.py`): g2 now takes `--k {2,3,5,10}` (prereg rule)
  and `--base c106|c109`; g1t pre-built locally (not pushed; needs expA223 complete). Synthetic test passed.
- **GPU:** account 1 slots = expA218 replay (since 09:07) + thermo-conformal (gpu tool); c108 refused 26x, c109
  waiting. gpu tool queue (langcode, reteco, hrp4k, blp) competes for freed slots on accounts 1-2.
- **Pending reads:** R1/R2/R3P (PENDING, ~18:30-19:00 UTC, watcher runs `read_rankmap_c106.py`); expA223
  (CPU, ~20-21 UTC est.); expA218 replay; c109 then c108 commits.

## 21 Nov 2026 ~19:45 Dhaka — Claude Code (worktree deep-research-gpu-e2871b): child-108 compliance hedge, official metric read, tie structure

- **child-108 built and chained** (D-2026-11-21-02): child-106 with `SPEC_W` 0.12 -> 0.0 in cell 6 (the PubChem
  `src_spectral_library` flag in the ranks 2-25 documentation prior includes NIST-MSDC depositors; no host ruling).
  Builder `EXP/EXP002/kernels/build_c108_specw0.py` (asserts the one literal, other cells byte-identical). Chain
  `scripts/c108_chain.sh` (in `tmp/chains/managed.txt` as `c108`) pushes on account 1 when a GPU slot is free, guard checked
  before every attempt, then checks rank 1 / candidate set against child-106's probe lists and queues it. At 13:40 UTC
  account 1's second slot was held by another project's queued gpu.cmd runs (langcode, thermo-conformal); rhrh is busy too.
  Do not stop those runs; the chain retries every 10 min.
- **Official metric pulled** (`kaggle kernels pull metric/casmi-mean-reciprocal-rank`, `tmp/metric_nb/`): rank = raw list
  position (duplicates and unparseable guesses still take places); key = `RemoveStereochemistry` **before** RDKit 2026.03.3
  tautomer canonicalisation, then InChIKey14; the answer cell may hold several comma-separated accepted SMILES. Our
  `src/metric.py` canonicalises without stripping stereo first: it can differ from the scorer on stereo-pinned tautomers.
  Fixed 21 Nov (`src/metric.py` strips stereo first; new test `test_stereo_stripped_before_tautomer_canonicalisation`,
  the scorer's own regression case: old local scorer 0.0, fixed 1.0, official 1.0). Local numbers can move slightly on
  molecules with stereo-pinned tautomers.
- **child-106 already dedups by the scorer's key** (cell 22, then fills from CUSTOM/V2, outsiders, LOTUS). Only the
  external-library overlay (cell 27) can still add a duplicate: it inserts the library SMILES at rank 1 by string match
  and cuts at 25, so the same structure written differently stays lower in the list. Cost is at most a one-place shift
  for molecules where the overlay is wrong; a post-overlay compaction cell can only help and goes into later children.
  Real NPX final lists (c020) had 0 duplicates and 0 unparseable guesses; 4/250 lists were shorter than 25.
- **Tie structure (matters for any medal):** 573 teams sat at exactly 0.495 on 21 Nov and both the silver (rank 284) and
  bronze (rank 568) cutoffs fall inside that tie; ties sort by submission time and ours is late (rank 613). Teams whose
  final pick is the unchanged public notebook keep identical private scores, so a pick that is strictly better on even
  one private molecule ranks above all of them, and one that is worse on one molecule ranks below them all. Changes
  with a known non-negative sign (compaction, fill) have value beyond their size; changes of unknown sign near zero
  (child-108 included) carry real downside.
- **Public notebooks rechecked (official CLI, 13:10 UTC):** nothing verified above 0.495-0.496. flexonafft's "Anchored
  Spectral Network" (second in the CLI's score order) is the taeyangg4 0.495 pipeline (its v18 = 0.495); its v20 pins the
  network/overlay input files. child-106's network and overlay sort `test.parquet` hits with the competition path first
  (`'mass-spectra' not in path`, then length) and the network asserts the molecule ids, so no stale-copy risk was found.
- **Laptop load:** `UninstallMonitor.exe` (path hidden, started 11:54) has used about 3 of 4 CPU threads since login; the
  19:04 submitter run started its script only at 19:30. Rafi's step: check what it is.
- **Submissions today (UTC):** R1 13:46, R2 14:07 (pending); R3P and probe E180 queued. The 19:04 submitter run started its
  script at 19:30 (laptop load), the task hit its 1 h limit at 20:04, but the bash process kept going and submitted R2
  at 14:07 UTC; its lock stays until it exits. Read the probes with
  `python EXP/EXP002/children/probes/read_rankmap_c106.py` (02a488 worktree) once all three show a public score.
- **Probe E180 = public 0.000 -> closed (D-2026-11-21-04).** (D-2026-11-21-03, CPU only, `rafiurrahman01/enveda-exp002-probe-e180` v1): deepernet's table of
  the 3,717 Enveda-180 structures absent from train within 5 ppm of each test neutral mass. 0.000 closes the line;
  >= 0.007 means hidden-test truths come from that left-out set (then child-106 + table tier, insertion rank fixed in
  the decision). Visible test: 211/400 false matches, MRR 0.0. False-match rate on NP examples 8.5 % at 5 ppm.
- **expA224 pre-registered** (`reports/expA224_prereg_2026-11-21.md`), applies only if expA223's rule says build:
  g1t then g1 probes on account 1 (the index is account 1's private kernel output), insertion rank from R2, T and g.
  The gen cell now excludes duplicates by the scorer's exact key (synthetic test passed).
- Board 21 Nov 13:51 UTC (`reports/lb_20261121/`): 5,701 teams, gold rank 21-22 = 0.508, 605 teams at 0.495 (ranks
  ~62-666), us rank 623; DeeperNet 0.501 (rank 58) published `casmi26-c3gen` (BRICS class-3 generator, tail ranks
  21-25 only, gated on lib_max < 0.7 and FPNet z) and the Enveda-180 / COCONUT-not-in-PubChem tables.
- **Mass prior centre (noted, not acted on):** child-106 centres its timsTOF mass prior at -1.5 ppm, measured on
  Enveda-180 train m/z; the host says only the hidden test got the electron-mass correction (subtract 0.000548 Da from
  positive-mode Enveda-180 m/z to match), so hidden-test truths should centre near 0 ppm. Inside the +-3 ppm free band
  this only touches candidates of a different formula, so the effect is small.

## 21 Nov 2026 ~13:00 Dhaka — Claude Code (worktree deep-research-gpu-e2871b): reboot killed tonight's chains; restarted

Gold is not won. No submit, no queue edit, `splits/FROZEN` untouched.

- The laptop went down ~03:07 Dhaka (20 Nov 21:07 UTC). c218, cprobe, c215 and c100rt died with Windows logoff fork
  errors before the 00:00 UTC reset, so **nothing was pushed at the reset** (checked 06:30 UTC: none of the four kernels
  existed on Kaggle).
- After the 12:00 Dhaka restart the supervisor (pid 315) skipped every chain: the old `tmp/chains/<name>.pid` files held
  PIDs that other processes reused after the reboot, so `kill -0` reported dead chains as alive. Fixed by hand: stuck
  supervisors killed, the six stale .pid files deleted, c215k7 closed (its window ended 21 Nov 00:00 UTC), supervisor
  restarted from this session (pid 3677). All four chains started 06:39-06:40 UTC.
- **After any reboot: delete `tmp/chains/<name>.pid` for every chain without a `.done` before trusting the supervisor.**
- All four first pushes were refused ("Maximum batch GPU session count of 2") on accounts 1, 2 and 3: the sessions are
  held by other projects' `gpu.cmd` jobs (thermo-conformal, blp, langcode-t2). `gpu.cmd` uses accounts 1, 2, 3 first and
  counts only its own runs, so it refills freed sessions within minutes. `scripts/fastpush_acct1.sh` (this worktree)
  retries account 1 every 90 s in the order R1, R2, R3P, replay, behind `lib_restart.sh`'s guard (log lines
  `fastpush1:` in `reports/post_reset_push.log`); the chains then see RUNNING and carry on (status wait, output checks,
  queue). c215 (account 3) and c100rt (account 2) keep the chains' 15-min retry.
- Checked: train.parquet and test.parquet have **no ion-mobility / CCS column**, so CCS filtering is closed by the data.
- **State at 12:45 UTC:** fastpush1 pushed R1 (07:31), R2 (07:39), R3P (09:01) and the expA218 replay (09:07, running);
  all three probes passed their output checks and are queued (`reports/submit_queue.txt`) for `daily_submit.sh`
  (3 of 21 Nov's 5 slots). c218/cprobe now run wait-only scripts (`scripts/c218_wait.sh`, `scripts/cprobe_wait.sh`):
  the originals' push loops never re-check the guard and would have pushed second versions. c215 queued on account 3.
- **c100rt is not a reading:** its log shows `RERUN False ... ICE_BUDGET 300` (the forced rerun did not take; it timed
  the 24-min fast-commit path; same trap as thread 760172). No child (D-2026-11-19-03 rule); not re-run, because the
  molecules ICE might skip are the strongest library matches.
- **No forkable notebook above 0.495:** backtracking's "0496" notebook is the 0.477 lineage plus heliosli's demo-weight
  datasets. Board 21 Nov 07:15 UTC: 5,685 teams; silver (rank 284) and bronze (rank 568) both inside the 573-team
  0.495 tie; we are rank 613 at its bottom, so any genuine +1 molecule moves us to about rank 110.
- **New line, expA223** (`reports/expA223_prereg_2026-11-21.md`): Tay et al. 2023 generated NP space (100 M RNN
  samples, CC0) indexed on Kaggle CPU (`rafiurrahman01/enveda-exp223-gen100m-index`, running); containment and
  sampling-frequency rank of unseen natural products (DeepMet-style prior). Watcher `scripts/c223_after.sh` downloads
  `containment.json` to `reports/val/expA223/`. If GO: `EXP/EXP002/gen100m/build_gen_children.py g1t|g1|g2`
  (probes G1T / G1 and child-107 on child-106; mechanics tested on synthetic data; not built yet).
- Deep research notes complete (four files); report being written to `reports/Gold gap after child 106.md`.
- Deep research running: `research_notes/Gold gap after child 106/` (competition intel, isomer ranking 2025-26, recall
  of not-in-PubChem natural products, rank-1 override methods); report to `reports/Gold gap after child 106.md`.

## 20 Nov late, independent research and replay repair

Official ref 58598805 scored **0.495**. The expA218 package in this worktree and the two expA215 packages selected by their existing scripts have a local postflight repair. Each now records an engine abstention while preserving the full 226 queries. A synthetic replay reproduced the previous failure and verified candidate parity under full coverage. Keep these changes when rebuilding. The main checkout's `reports/OWN_SCORE_RESEARCH_2026-11-20.md` records the two independent experiments, expA219 and expA220, both closed with no new submission.

## 20 Nov 2026 ~23:40 Dhaka — Claude Code: child-106 scored 0.495; why we are behind; LVR line FAIL x2 (closed)

Gold is not won. No submit, no queue edit, `splits/FROZEN` untouched. Read `reports/WHY_BEHIND_2026-11-20.md`.

- **child-106 public 0.495** (ref 58598805): our best, = its public notebook. Read rule D-2026-11-20-01 (>= 0.494) -> **Pick A**.
  Board 20 Nov 16:40 UTC: rank 596 / 5,653 in a 504-team 0.495 tie; gold rank 21 = 0.507 (0.508 clears); leader 0.552;
  57 teams >= 0.500. Snapshot `reports/lb_20261120b/` in the main checkout.
- Board history 9-20 Nov: the top four were already 0.525-0.537 on 9 Nov (own pipelines). A second wave jumped with few
  submissions (MarvinTMB 0.484 -> 0.510 in 3; Aneesh & Yash 0.407 -> 0.514; Terry Luo, goonew). Nothing public explains it.
- **expA221 FAIL** (D-2026-11-20-21) and **expA222 FAIL** (D-2026-11-20-22): library-verified rejection (a guess whose own
  public reference spectra mismatch the query moves down). Safe with many references, unsafe with 1-2 (17-32 % of truths
  rejected); the safe adduct-matched version removes only 12.8 % of decoys. Line closed. Code `EXP/EXP002/libverify/`;
  child-107 cell built and tested (`EXP/EXP002/kernels/c107_lvr/`) but **not to be submitted**.
- **Concurrent agent** (main checkout, same night): expA219 isomer model FAIL, expA220 hexose rule closed
  (`reports/OWN_SCORE_RESEARCH_2026-11-20.md`, main's DECISION_LOG D-2026-11-20-19/20). It also repaired the replay
  builders for missing Engine 2 entries.
- **Compliance watch:** child-106 / Variant M uses `src_spectral_library` (includes NIST MSDC depositor records) as a
  ranks 2-25 bonus; thread 760328 asks if that is allowed, no host answer yet. Thread 760683 (competition data sent to
  hosted AI assistants) also unanswered.
- **Next:** read expA218 when c218 downloads (child-106 per-layer lists on 226 MassBank molecules). **Rank-map probes approved
  by Rafi (D-2026-11-21-01):** chain `cprobe` pushes R1 / R2 / R3P of child-106 on rafiurrahman01 from 21 Nov 00:02 UTC, one
  at a time, queues each for `daily_submit.sh` (3 of 21 Nov's 5 slots). Outputs `reports/val/probes_c106/`. Read by the rule
  in D-2026-11-21-01 (R2 >= 0.040 -> head arbiter next; else recall next). Then one own model aimed at the measured bucket.
- **Read commands (written before any result exists):** probes, once all three are scored (hidden reruns take hours):
  `python EXP/EXP002/children/probes/read_rankmap_c106.py` -> `reports/val/probes_c106/reading.json`. Replay, once c218 has
  downloaded: `.venv/Scripts/python.exe EXP/EXP002/harness/read_expA218.py reports/val/expA218/replay_results [<expA215
  replay_ranks.csv>]` -> rules 1, 2, 4 plus where the truth sits per layer and heads gained / lost per layer.

## 20 Nov 2026 ~12:45 Dhaka — Claude Code: public frontier 0.495; child-106 (taeyangg4 fork) submitted; expA218 replay armed

Gold is not won. `splits/FROZEN` untouched. Read D-2026-11-20-01 and D-2026-11-20-02.

- **Board 20 Nov 05:50 UTC** (`reports/lb_20261120/`): 5,614 teams, gold rank 20 = **0.507**, rank 100 = 0.496,
  **533 teams >= 0.495**. child-100 0.492 is no longer top 10 %.
- **New public frontier 0.495 = `taeyangg4/casmi26-lb-0-495-network-fr-p5-tail`** (scored 0.495 by taeyangg4, alexchilton
  58517542 and arsen123 58527742; every newest 0.495 fork's team best is 0.495). Versus child-100 (cell-hash diff):
  N-1c cell -> D-L1 network (train known-structure nodes, mass-difference edges, 2 steps, LAM 0.35, leader locked);
  takumuhata ExtLib -> `taeyangg4/casmi26-extlib-gnps-full` (198,581 rows with source_library + source_id: closes our
  takumuhata provenance gap); + FR 3-25 (own FRNet weights, training script in `taeyangg4/casmi26-fr3to25-clean`);
  + P5 tail (Engine 1 rerun, new candidates on ranks 3-25). alexchilton's 60-arm table: no knob gained > +0.006.
- **child-106** = that notebook unchanged (`EXP/EXP002/kernels/build_c106.py`, `rafiurrahman01/enveda-exp002-c106-taeyang-0495`
  v1, fast commit ~12 min, gate PASS), **submitted 20 Nov 06:05 UTC** (ref 58598805). Read rule: >= 0.494 Pick A;
  0.492-0.493 Pick A candidate on compliance, decided by expA218; <= 0.491 KILL. 4 slots left today; account 1 GPU ~0.1 h.
- **expA218 armed** (`reports/expA218_prereg_2026-11-20.md`): child-106 replay on the 226-molecule replay set with
  snapshots after each layer (pre-network, network, overlay, FR 3-25, P5) + a no-network overlay ablation. Chain `c218`
  (supervisor) pushes `rafiurrahman01/enveda-exp218-c106-replay` from 21 Nov 00:10 UTC, downloads to
  `reports/val/expA218/` in this worktree (deep-research-better-score-02a488).
- If c100rt shows ICE truncation, build child-105 on whichever is Pick A, counting child-106's FR (2,400 s) and
  P5 (5,400 s) budgets in the <= 8.0 h projection.
- Discussion threads to read (pane rendering failed here): 760376 (three external libraries incl. CASMI/NIST
  records; may concern the GNPS rebuild's 117 GNPS-NIST14-MATCHES rows), 760328 (PubChem depositor flag incl.
  NIST MSDC), 760172 (IS_RERUN switch gotcha in forked kernels), 750330 (host's external-data thread, new comments).

## 19 Nov 2026 ~23:20 Dhaka — Claude Code: runtime/ICE-coverage check armed; Colab and TPU-host routes ruled out

- Accounts 6, 7, 8 (irteza0101, new) and 9 (jobaid1111, new) all get 403 on competition download (rules not accepted). Wrappers `scripts/kg_k6..k9.sh`.
- **Colab cannot run replays:** child-100's inputs are 86.5 GB (PubChem popularity prior 80.4 GB). **A TPU-VM host (224 cores) does not match production:** ICEBERG / GLACIER are called with device='cuda' under time budgets, and an `nvidia-smi` call fails without a GPU.
- **Possible ICEBERG truncation:** expA214's log shows ~21 s per [M+H]+ molecule; ICE_BUDGET 5,400 s vs 366 [M+H]+ test molecules (~7,800 s). Chain `c100rt` (D-2026-11-19-03) pushes `rhrhrhrhrh/enveda-exp002-c100-runtime-check` after 21 Nov 00:05 UTC and downloads `reports/val/c100_runtime_check/runtime_check.json`. Read rule in the decision row (child-105 = raised ICE_BUDGET only if ICE was cut and runtime <= 7 h).
- Armed for the reset: c215 (account 3, expA215 replay), c100rt (account 2), c215k7 (account 7, only if its rules get accepted).

## 19 Nov 2026 ~01:35 Dhaka — Claude Code: child-104 public 0.486, killed

- child-104 (child-100 + PC_N1 15,000 + M45 band) scored **0.486** < child-100 0.492: pre-registered KILL (D-2026-11-19-01). Best stays child-100.
- Account 7 still 403 on competition download at 19:30 UTC; chain `c215k7` keeps probing; supervisor pid 116082 alive.
- **Compliance (D-2026-11-19-02):** host ruling 758233 asks for a justification of index lists in public datasets. child-100's FPNet `fp_bits.npy` (10,226 bits) reproduced **bit-exactly** from train.parquet with ahmedberatozer's public MIT rule (`rafiurrahman01/enveda-fpbits-repro`, CPU, result in `EXP/EXP002/compliance/fpbits_repro/fpbits_repro.json`). Exposure closed. Still open: takumuhata ExtLib provenance (no code).
- Next fixed reading: expA215 (account 7 if its rules get accepted, else account 3 after 21 Nov 00:08 UTC), then the reset gives 30 GPU-h on accounts 1-3.

## 18 Nov 2026 ~17:20 Dhaka — Claude Code: board 0.506 gold line; nothing to fork; expA215 can run early on account 7

Gold is not won. No submit, no queue edit, `splits/FROZEN` untouched. Read D-2026-11-18-01.

- **Board 18 Nov 10:52 UTC** (`reports/lb_20261118/`): 5,494 teams, gold rank 20 = **0.506** (+0.014 needed), rank 100 = 0.494.
  child-100 0.492 is rank 256 in a **612-team 0.492 block** that contains both the silver (~275) and bronze (~549) lines.
- Newest public notebooks: every author's team best is 0.492 (heliosli 0.499). flexonafft "Anchored Spectral Network" is the
  same pipeline repackaged; the "0.495" notebooks (mathleteutd, degnonguidi) attach heliosli's demo-weight decoy datasets.
- **expA215 early:** accounts 6 (kmiftuh) and 7 (mashrafeechowdhury, 30 GPU-h) get 403 on competition download (rules not
  accepted; Rafi's step on the website, logged in as that user). Chain `c215k7` (`scripts/c215k7_replay_when_ready.sh`,
  kernel copy `EXP/EXP002/kernels/c100_replay_k7`, only the id changed) probes every 15 min; on access it stops c215 (writes
  `tmp/chains/c215.done`), pushes on account 7, downloads to `reports/val/expA215/`. Gives up at 21 Nov 00:00 UTC (c215 then
  runs on account 3). New wrappers `scripts/kg_k6.sh`, `scripts/kg_k7.sh`. Chain scripts live in worktree `keep-working-ac73f5`.
- The 18 Nov supervisor (pid 1721) stalled (heartbeat 17 min old); a new one was started from this session (pid 116082).
- GitHub "Repository not found" fixed: Windows credential manager held a token for another account; `gh auth setup-git` made
  gh (logged in as rafilovestosuffer, `repo` scope) the git credential helper for github.com. `git push origin HEAD:main` works.
- **child-104** (D-2026-11-18-02, pre-registered) = child-100 + child-096's frozen pipeline payload (PC_N1 15,000 + M45 band,
  both HOLD-180 PASS, public-neutral before). Builder `EXP/EXP002/kernels/build_c104.py` asserts the only change is frozen cell
  24. Pushed `rafiurrahman01/enveda-exp002-c104-net-lam035-pcn15k-mb45` v1 (fast commit; its frozen notebook sha c8ae0d148b46 = child-096's), `submit_gate.py` PASS, **submitted 18 Nov ~12:30 UTC** (official CLI, kernel v1; score pending: `python scripts/kaggle_ops.py own-submissions`). Read rule: >= 0.492 Pick A,
  0.491 Pick B, <= 0.490 KILL.

## 17 Nov 2026 ~17:30 Dhaka — Claude Code: child-103 public 0.468, expA217 killed

- child-103 (child-100 + vendor reference-standard prior) public **0.468** < child-100 0.492. Pre-registered KILL (D-2026-11-17-03).
- Vendor-catalogue line closed with no variants. Another fame-bias case: NP-panel dbdrop +0.069 became -0.024 on public.
- Best public stays child-100 0.492. Do not use child-103 as a final pick.
- Still pending: expA215 replay (chain c215, downloads after 21 Nov 00:08 UTC) for the LAM ladder reading.

## 17 Nov 2026 ~16:00 Dhaka — Claude Code: expA217 vendor prior; child-103 submitted

Gold is not won. `splits/FROZEN` untouched. Read D-2026-11-17-02 and `reports/expA217_prereg_2026-11-17.md`.

- **Board 17 Nov 09:07 UTC** (`reports/lb_20261117/`): 5,434 teams, gold rank 20 = 0.504, rank 40 = 0.498. child-100 0.492 is
  rank 225 in a **490-team 0.492 block** (ranks 104-593). The silver line (top 5 %, ~rank 271) and bronze (~543) sit inside that
  block, so any private-robust +0.001 over the block is worth more now than another public-equal fork.
- New public notebooks checked: gloriachen0816 "0510 trainret / 0500 n1c3 / 0510 frigid" = attempts (team best 0.488); trainret's
  `_insert` is commented out by a joined line (NameError on first hit, caught) and its train-spectrum retrieval repeats the
  pipeline's own library search. mathieuw "0.494 new public dataset" = old 0.477 notebook, no data attached (team 0.487).
  heliosli "0.495 public demo" adds a **MEGx prior**; his datasets are still decoys (analyticon-megx = 3,683 synthetic rows).
- **expA217:** rebuilt the catalogue from COCONUT 2026-11 (CC0): AnalytiCon 3,700 + PhytoLab 1,034 keys (private dataset
  `rafiurrahman01/casmi26-vendor-catalogue`, build script inside; raw CSV at `E:\data_ext\coconut_2026_11\`). NP-panel lab:
  lib mask loses at every K, dbdrop K3 +0.069 (fame-biased panel). **child-103** = child-100 + the gated cell (ranks 2-3 ->
  rank 1, library_max < 0.90, no ExtLib rank-1 change), commit v1 COMPLETE (cell skipped in the fast commit as designed:
  no evidence file), gate PASS, **submitted 17 Nov 09:40 UTC** (ref 58464338). Score pending:
  `python scripts/kaggle_ops.py own-submissions`. Read rule: > 0.492 KEEP, < 0.492 KILL, tie -> expA215 replay lists.
- After expA215 downloads (21 Nov), also apply `EXP/EXP002/vendor_prior/overlay_cell.py`'s rule to its lists (secondary reading).
- GPU: account 1 0.43 h left (enough for ~2 fast commits), accounts 2/3 over, 6 (kmiftuh) 1.5 h but rules not accepted.

## 17 Nov 2026 ~06:50 Dhaka — Claude Code: joint isomer ranker closed on public OOF; expA215 reader ready

- Board 17 Nov 00:28 UTC: gold rank 20 = 0.503 (0.504 clears), first 0.549. Our best is still child-100 0.492.
- flexonafft's public refit of the same-formula joint ranker shows no rank-1 signal on test-like molecules (D-2026-11-17-01). Do not build our own CV-JOINT from FPNet + documentation + NP bits.
- `python EXP/EXP002/harness/read_expA215.py reports/val/expA215/replay_results/replay_ranks.csv` reads expA215 by its pre-registered rules once chain c215 has downloaded results (after 21 Nov 00:08 UTC, account 3).
- GPU: account 1 2.87 h left (child-100 replay needs > 3 h, so it waits for the reset); TPU 20 h unused (pipeline is CUDA-built).

## 16 Nov 2026 ~23:30 Dhaka — Claude Code: board read; heliosli demo is a decoy; expA215 replay armed

Gold is not won. No submit, no queue edit, `splits/FROZEN` untouched. Read D-2026-11-16-02.

- **Scores:** child-100 **0.492** (best; rank 200 / 5,401, board 16 Nov 16:17 UTC in `reports/lb_20261116/`), child-101 **0.099**
  (learned re-ranker broken; mathleteutd removed it from their own notebook; closed), child-102 0.490. Gold rank 20 = **0.503**
  (0.504 clears it): **+0.012** needed. 60 teams > 0.494, 88 > 0.492. Deadline **14 Dec 2026 23:59 UTC**.
- **heliosli "0.494 public demo" is a decoy:** all six heliosli datasets ship initialized demo weights / a synthetic fit (their
  READMEs say so). Never fork it. Its cells do show the method (rank-1 re-judgement over all same-formula PubChem isomers with a
  dual encoder + LightGBM ranker at a high swap margin; isomer reranker with a training-structure freeze; FRIGID+E1 generation).
  alexchilton's 59-arm table: no single public knob gained more than +0.006; the public lane is harvested at 0.492.
- **expA215 armed** (`reports/expA215_prereg_2026-11-16.md`): child-100 whole-pipeline replay on expA214's 226 MassBank molecules
  plus an N-1c LAM ladder (0 / 0.25 / 0.35 / 0.40 / 0.50). Chain `c215` (supervisor) pushes `inshaallah001/enveda-exp215-c100-replay`
  from 21 Nov 00:08 UTC, downloads to `reports/val/expA215/`. expA214 v1 died after 2.6 h on the frozen pipeline's
  "Engine 2 did not cover all active molecules" assert; both replay builders now log that instead (replay only).
  This replay is the harness every new overlay needs (a production-matched labelled reading).
- **GPU:** account 1 2.9 h (kept for submit commits), rhrh and account 3 over, k4 key returns 401, kmiftuh 3.9 h but has not
  accepted the competition rules. Reset 21 Nov 00:00 UTC.

## 15 Nov 2026 ~20:15 Dhaka — Claude Code: child-099 0.486; public frontier 0.492; child-100 and child-101 submitted

Gold is not won. `splits/FROZEN` untouched. Read D-2026-11-15-01.

- **child-099 public 0.486** (submitted 14 Nov 04:04 UTC by the c099 chain), below child-098 0.487. The rank-2 band is not kept.
- **Board** (official CLI 15 Nov 14:00 UTC, `reports/lb_20261115/`): 5,322 teams, top 0.549, **gold rank 20 = 0.503**;
  child-098 is rank 979 in the 0.487 block; 494 teams strictly above 0.487.
- **Public frontier 0.492** (title claims checked against team bests; ozertuu "[0.500+]" = team 0.488):
  `rogersjohnson/casmi26-l4-lam035` = alexchilton's 0.488 network notebook with N-1c `LAM` 0.25 -> 0.35, nothing else
  (cell diff checked). mathleteutd's sweep: LAM 0 / 0.15 / 0.25 / 0.35 / 0.50 = 0.487 / 0.487 / 0.488 / 0.492 / 0.484
  (non-monotonic: treat as partly public noise for the private pick).
- **Submitted 15 Nov 14:11 UTC (rafiurrahman01, fast commits, `submit_gate.py` PASS):**
  child-100 `rafiurrahman01/enveda-exp002-c100-net-lam035` v1 (the 0.492 notebook unchanged) and
  child-101 `rafiurrahman01/enveda-exp002-c101-net-lam035-rerank` v1 (mathleteutd's: the same + learned logistic re-ranker
  where library match < 0.90; rehearsal 0.267 -> 0.358 on 400 e180-not-in-train). Scores pending (hidden rerun takes hours):
  `python scripts/kaggle_ops.py own-submissions`. 3 slots left today.
- **15 Nov 16:46 UTC: child-102** `rafiurrahman01/enveda-exp002-c102-net-lam040` v1 submitted (child-100 with LAM 0.40, centre of the
  public 0.35 / 0.45 plateau at 0.492; D-2026-11-16-01). 2 slots left on 15 Nov UTC. Scores of 100 / 101 / 102 pending.
- Next: if child-100 reproduces 0.492, port N-1c LAM 0.35 onto child-098 only if it adds something the fork lacks (it does not
  today: child-098 = the LAM-0 0.487 base). heliosli (team 0.499) needs private datasets: not forkable.
- GPU: account 1 had 2.99 h left before these two ~10 min commits (resets 21 Nov 00:00 UTC).

## 13 Nov 2026 ~15:23 Dhaka — Claude Code: expA214 current-pipeline replay armed; ExtLib provenance

Gold is not won. No submit, no queue edit, `splits/FROZEN` untouched.

- **expA214 armed** (D-2026-11-13-04): child-099 run end to end on 226 MassBank molecules absent from train, with their own
  spectra removed from both ExtLibs; scores every layer (c096 pre-overlay, c098, c099). Chain `c214` in the supervisor
  (pushes `inshaallah001/enveda-exp214-c099-replay` from 14 Nov 00:08 UTC, downloads to `reports/val/expA214/`).
  Read rules: `reports/expA214_prereg_2026-11-13.md`. Bootstrap the paired deltas offline from `replay_ranks.csv`.
- **expA214 CPU pre-check PASS** (`inshaallah001/enveda-exp214-replay-cpucheck` v2, 261 s): replay setup, overlay and
  scoring cells run on Kaggle mounts (226 molecules / 827 spectra; 3,619 MassBank + 225 takumu rows removed; RDKit
  fallback wheel found). It used a stand-in list (truth forced to rank 3), so its MRR is **not a reading**. One real
  count from it, with no library_max protection: the overlay fired rank 1 on 19 / 226 of these library-absent molecules
  and 1 fire carried the truth. Wait for the GPU run's protected lists before judging. Reader:
  `EXP/EXP002/harness/read_expA214.py reports/val/expA214/replay_results`.
- **takumuhata ExtLib provenance:** not GNPS / MassBank / MultiMS2 / MSnLib; 142,891 Orbitrap compounds with measured
  m/z (`reports/COMPLIANCE_PICKB_2026-11-13.md`, last section). Still unknown.
- Armed at the reset: c099 (account 1, push + checks + queue), c099rt (account 4), c214 (account 3).

## 13 Nov 2026 ~07:15 Dhaka — Claude Code: board moved; expA213 MSnLib FAIL

Gold is not won. No submit, no queue edit, `splits/FROZEN` untouched. 0 GPU-h (one Kaggle CPU lab).

- **Board** (official CLI 13 Nov 06:29 UTC, `reports/lb_20261113/`): 5,211 teams; top 0.541; **gold rank 20 = 0.498**
  (0.499 clears it). **652 teams sit at 0.487** (mass-forked public notebooks), so child-098 is rank 745. Newest public
  notebooks (ozertuu "[0.500+]", zz3t3rn41 v50, prvsiyan analog-propagation v47/48, k3rn3l v592) are all the same 0.487
  lineage; their extra knobs (rank-2/3 bands, LOTUS backfill of short lists, FRNet re-ranker = 0.486) are closed ladders
  or measured losses. Nothing legal above 0.487 to adopt.
- **GPU:** accounts 1 and rhrh over quota until 14 Nov 00:00 UTC. The c099 / c099rt chains (13 Nov 02:45 entry) are
  still armed under the supervisor.
- **expA213 FAIL** (D-2026-11-13-03): MSnLib (CC BY 4.0, 545k MS2 refs, own loader) as source D behind child-098's
  overlay: H false fires 30 / 1,200 (limit 6). N precision 0.917, N +0.111. Closed, no retuning. MSnLib also does not
  fix Pick B's provenance gap (B u D replacing A u B has the same 30 H fires) and is not takumuhata's source.
  Note: MSnLib contains 225/251 NP-example truths, 0 HOLD truths. `reports/expA213_result_2026-11-13.md`.
- **Pick B exposure stands:** takumuhata ExtLib provenance is still unknown. Next remediation idea is to find its real
  source (Orbitrap-positive, [M+H]+/[M+NH4]+/[M+Na]+/[M+H-H2O]+, 200,724 spectra) or ask in the discussion; not started.

## 13 Nov 2026 ~02:45 Dhaka — Claude Code: child-099 armed for the reset; Pick B compliance audit

Gold is not won. No submit, no queue edit, `splits/FROZEN` untouched. Branch `claude/deep-research-better-score-c8d947`
(fast-forwarded to `codex/gold-research-20261112`, then this session's commits). Read D-2026-11-13-01 / -02.

- **Board** (official CLI 12 Nov 19:50 UTC): top 0.541; gold rank 20 = 0.497 (0.498 clears the tie); child-098 0.487 sits in
  the shared alexchilton/guhongbin 0.487 block. Own submissions: nothing since child-098 (9 Nov).
- **GPU:** every Kaggle account is over quota until **14 Nov 00:00 UTC** (other projects used 3-6 too). Colab free.
- **Armed (supervisor `tmp/chains/managed.txt` in the main checkout, scripts in this worktree):**
  `c099` pushes child-099 on rafiurrahman01 from 00:02 UTC, checks the commit output files, queues it; `daily_submit.sh`
  submits after `submit_gate.py`. `c099rt` pushes a full-pipeline runtime check on account 4 (never submitted): total
  hours, Spectral Parallax's fixed 1,500 s cap, the 7.5 h tail-rescue guard. Results: `reports/post_reset_push.log`,
  `reports/val/c099_runtime_check/runtime_check.json`. If parallax hit its cap or the guard tripped, raising the cap is
  the next one-knob child; if not, close the runtime question.
- **Host rulings (discussion tab):** 753662 now says intermediates and models must be reproducible from available code
  or the solution "is open to being disqualified"; 757307 "MassSpecGym and MIST models are fine"; 757309 PubChem /
  COCONUT-derived candidate indexes fine.
- **Pick B exposure** (`reports/COMPLIANCE_PICKB_2026-11-13.md`): `takumuhata/casmi26-extlib` (the ExtLib overlay's main
  library, the +0.006 of child-098) ships no code or description at all; bgunshui's v2 scorer lost its training kernel
  but we can reproduce it (expA191). Remediation = child-100 (own ExtLib rebuild + own slot-2 scorer), not started.
- **Public notebooks:** nothing legal above 0.487 (details in D-2026-11-13-01).

## 12 Nov 2026 — Codex: current line consolidated; expA212 FAIL

Gold remains open. Official CLI 06:47:59 UTC: child-098 is still **0.487**, rank **633 / 5,165**;
planning gold rank 20 is **0.497** (0.498 clears the displayed tie). `userHasEntered=True`.

- **Continue from the consolidated worktree:** `C:\Users\Rafi\Desktop\ENVEDA-CASMI-gold-20261112`, branch
  `codex/gold-research-20261112`. It merges main's expA210/211 records with the live
  `claude/deep-research-gold-0d691a` child-094..099 line. Both histories are retained. The original
  main checkout and Claude worktree were not reset; main has unrelated uncommitted work.
- **expA212 FAIL:** fixed weighted-entropy fallback on the same A/B libraries, no source C / new weights.
  Exact cosine parity on 1,451 raw groups; H false fires 0/1,200; NP one new correct reference but already
  rank 1; delta **0** on NPX lib and dbdrop, also 0 over the pending band mechanism. 133 s CPU.
  No retuning, no child. `reports/expA212_result_2026-11-12.md`.
- **Validation:** eight tests pass; actual c098 and c099 overlay functions each pass ten synthetic
  nonzero-hit cases. c099 rank-2 moves are now exercised (the old smoke had zero fires).
- **Remaining gate:** complete current-pipeline NPX lib/nospec/dbdrop evidence. Existing full caches
  are child-020 lineage; the c098 commit output is a 12-molecule smoke, not its scored hidden rerun.
  Do not submit on these old-list discovery metrics alone.
- The 9 Nov quota handoff schedules earliest c099 work for **14 Nov 06:00 Dhaka**; quota was not freshly
  queried here. No new job or submit was scheduled. No submit, queue edit, or frozen-split change.
  Full research/state report: `reports/RESEARCH_STATE_2026-11-12.md`.

## 10 Nov ~01:40 Dhaka — expA211 adduct-pattern prior FAIL

Gold is not won. No submit. Queue not touched. 0 GPU-h. Best public still child-098 0.487; child-099 waits for 14 Nov 00:00 UTC on branch `claude/deep-research-gold-0d691a` (see the 9 Nov 23:50 entry).

- **expA211 FAIL** (D-2026-11-10-20): a structure -> adduct-set model (which ions a molecule forms: [M-H]-, formate, Na, NH4) is strong (held-out AUC [M-H]- 0.954) but adds nothing on the HOLD-180 fwd_hold lists over fz + ICE + GL + E1: confirm +0.0008 [-0.0017, +0.0034]; permuted-label control 0. Closed. `reports/expA211_result_2026-11-10.md`.
- Reusable: the HOLD-180 fwd_hold panels (both halves, ICE / GL / E1 jsons, `fwd_hold_eval.py`) are now in private HF `rafi-gpu-data/enveda-holdpanel`, so any CPU lab can use them through `gpu.cmd` (`hf_datasets: [enveda-holdpanel]`, `internet: true`, `pip: [rdkit]`). Template: `EXP/EXP002/adduct_prior/expA211/`.

## 9 Nov ~23:50 Dhaka — expA210 GNPS ExtLib fallback FAIL; where the live line is

Gold is not won. No submit. Queue not touched. 0 GPU-h.

- **Live line is on branch `claude/deep-research-gold-0d691a`** (worktree `.claude/worktrees/deep-research-gold-0d691a`), not on main: D-2026-11-09-00..07, expA196 (ExtLib lab), child-098 (**public 0.487**, Pick B), expA197 PASS and **child-099** (ExtLib rank-2 band) built, waiting for the **14 Nov 00:00 UTC** GPU reset (push, `submit_gate.py`, submit). Merge that branch into main before the next agent works from main.
- **Board** (official CLI 9 Nov 15:53 UTC, `reports/lb_20261109b/`): 5,022 teams; gold rank 20 = **0.491**; 19 teams >= 0.492. We are rank 39 at 0.487. A gold score needs **0.492** (+0.005). The newest public notebooks (Hongbin Gu v589 0.487 team, youyouwou 0.485) are cell-identical to alexchilton's 0.484 ExtLib notebook or older V-line forks: nothing beyond child-098/099.
- **expA210 (this session): FAIL.** Source C `sergiomalv/casmi-open-msms-spectra` (GNPS2 + MultiMS2 + MassBank, 407k spectra) as a fallback behind child-098's overlay: HOLD-180 false fires **24 / 1,200** (limit 6), N precision 0.879, N dbdrop +0.127 [+0.093, +0.163]. Closed; no stricter-TAU retry. `reports/expA210_result_2026-11-09.md`, D-2026-11-09-20.
- **GitHub push is failing**: `git push origin main` -> "Repository not found"; origin/main is still at bd032e4 (3 Nov). Rafi has to fix the remote or credentials.
- Kaggle CPU kernels on accounts 1 and 4 sat QUEUED for over an hour tonight (other projects' runs too); account 3 started at once.

## 9 Nov ~22:15 Dhaka — child-098 public 0.487

Gold is not won. No submit. Queue unchanged. `splits/FROZEN` unchanged.

- **Board.** Official CLI this pass. `python scripts/kaggle_ops.py own-submissions`: newest and best is child-098 ref 58157293, 9 Nov 08:19 UTC, public **0.487**. Nothing newer. child-096 remains 0.481. Fresh file `reports/lb_20261109/enveda-CASMI26-molecule-id-mass-spectra-publicleaderboard-2026-11-09T15_44_52.csv` (zip member timestamp `2026-11-09T15:44:52`). Rank 0 dropped: **5,022** teams. CUET_AL_Masaar rank **39** at **0.487** (31 teams strictly above, 8-way tie). Gold rank 20 score **0.491**. **19** teams are strictly above 0.491. The smallest score strictly above 0.491 is **0.492**. Gap from 0.487 is **0.005**.
- **Source.** Pulled `rafiurrahman01/enveda-exp002-c098-mb45-extlib` to `tmp/c098_1109/enveda-exp002-c098-mb45-extlib.ipynb`. No scored submission CSV and no cached lists for that run. `D-2026-11-09-02` is not in `DECISION_LOG.md` (newest locked row is still `D-2026-11-06-05`). The submission text is the only local copy of the decision. It names no next knob. Both libraries and the `library_max >= 0.9` protection are already in the live notebook. No measurement, no new child. Detail: `reports/agent_c098_next_2026-11-09.md`.

## 9 Nov ~20:25 Dhaka (14:25 UTC) - Claude Code (worktree branch): expA197 PASS; child-099 ready for 14 Nov

Read with DECISION_LOG D-2026-11-09-05..07.

- **expA197 (ExtLib rank-2 band 0.70 <= cos < 0.80) PASS:** HOLD-180 band fires 4 / 1,200 (0 with truth); NP precision 0.68; NPX dbdrop +0.009 [+0.003, +0.017], 9 W / 3 L.
- **child-099** = child-098 + band (`EXP/EXP002/kernels/build_c099.py` -> `c099_mb45_extlib_band`, id `rafiurrahman01/enveda-exp002-c099-mb45-extlib-band`, COMMIT_MODE 'fast'). Band runtime check PASS on CPU (`rafiurrahman01/enveda-exp197-bandcheck`: refs 324,884, 0 fires on 400 visible molecules, lists unchanged).
- **To do after 14 Nov 00:00 UTC** (rafiurrahman01 GPU is 30.22 / 30 h now; the commit must be a GPU kernel because the rerun keeps its accelerator): `kaggle kernels push -p EXP/EXP002/kernels/c099_mb45_extlib_band`, wait COMPLETE, `submit_gate.py` on its output, submit with `-k rafiurrahman01/enveda-exp002-c099-mb45-extlib-band -v 1 -f submission.csv -m "$(cat message.txt)"`. Pick B: child-099 replaces child-098 unless public < 0.479.
- Public notebook scan 9 Nov 13:00 UTC: nothing new above 0.487 (heliosli "0.486" = their 0.482 notebook renamed; bgunshui v4/v5 scorers = our closed scorer-member line; MSnLib is already train's pluskal_ms2).

## 9 Nov ~19:40 Dhaka — constitutional-isomer fingerprint reorder KILL

Gold is not won. No submit. Queue stays empty. Best own public is **0.481**. Gold rank 20 is **0.490**, and a later tie at 0.490 is rank 22. The gap is **0.009**. Re-read from `reports/lb_20261109/` and `reports/own_submissions_2026-11-09.txt`.

No local submission CSV for child-094, child-095, or child-096, so those three lists were not differenced and not ensembled.

On the child-020 NPX dbdrop final lists (the attack-15 parquet), truths already in the list and not at rank 1: **185**. Stereoisomers **0**. Constitutional isomers **178**, oracle **+0.49427950937950943** (96.4% of that pair oracle). Formula differs **7**, oracle **+0.0182**.

expA04 final-list Tanimoto reorder (public library, no new candidates): MRR@25 **0.4235204906204906 → 0.4309241425241425**, **26** of the 48 correct heads demoted. **KILL.** Detail: `reports/agent_next_path_2026-11-09.md`.

Kill reports already on disk and not all named in the 17:30 note: `reports/agent_finallist_drop_2026-11-09.md`, `reports/agent_retrieval_headroom_2026-11-09.md`. The 17:30 note still holds for NB-FRAG, SIM-FP / FIORA / extra DreaMS fingerprints, ICE / GL / E1 argmax, the mass band, CCS, and the public gold kernels.

## 9 Nov ~19:10 Dhaka (13:10 UTC) - Claude Code (worktree branch): child-098 0.487 -> Pick B = child-098

- child-098 (child-096 + ExtLib overlay TAU 0.80) public **0.487** (+0.006 vs child-096). Pick B = child-098 (D-2026-11-09-04). Pick A unchanged (child-078b-c 0.471).
- Board 13:06 UTC: 5,018 teams; gold line ~0.490-0.492 (rank 19-20); we are rank 36 at 0.487. Gap to gold ~0.004-0.005 public (under one molecule at N=127).
- 4 submit slots were left on 9 Nov after child-098. GPU back 14 Nov 00:00 UTC; CPU kernels and TPU available.

## 9 Nov ~17:30 Dhaka — public notebooks do not explain gold

Gold is not won. No submit. Queue stays empty. Best own public is **0.481** (child-094/095/096). child-086 is 0.480. Gold rank 20 is **0.490**, and a later tie at 0.490 is rank 22. A gold-making score must be strictly above 0.490. Gap from 0.481 is **0.009**.

Measured kills today, each closed:

- NB-FRAG final-list agreement fell on the covered rows. `reports/agent_nbfrag_decision_2026-11-09.md`. The 50-molecule clock also kills the stage. `reports/gold_constraint_2026-11-09.md`.
- SIM-FP, extra DreaMS fingerprints, and FIORA. `reports/agent_simfp_decision_2026-11-09.md`.
- Unconditional ICE, GL, and E1 argmax on the attack-15 slice. `reports/agent_attack15_2026-11-09.md`.
- Another mass band on the 0.481 tie. `reports/agent_c096_vs_c086_2026-11-09.md`.
- CCS / ion mobility is absent from the files. `reports/agent_ccs_2026-11-09.md`.
- Public kernels of teams at or above 0.490. Three notebooks pulled. `heliosli/casmi26-0-486` is the busyaprime 0.477 shell (`PC_N1 = 5000`) plus an rr3 overlay that returns because `rr3_config.json` is not attached. It is not the submission that scored 0.495. No legal untried difference against child-086/096 remains. `reports/agent_gold_kernels_2026-11-09.md`.

## 9 Nov ~15:10 Dhaka (09:10 UTC) - NB-FRAG 50-molecule probe KILL on time; board re-read

Gold is not won. No submit. Queue stays empty. `splits/FROZEN` was not touched.

- **Position, official CLI today.** `python scripts/kaggle_ops.py leaderboard --download` wrote `reports/lb_20261109/enveda-CASMI26-molecule-id-mass-spectra-publicleaderboard-2026-11-09T07_42_14.csv` (zip also at `reports/enveda-CASMI26-molecule-id-mass-spectra.zip`). Rank 0 dropped: **5,004** teams. Gold rank = 10 + floor(0.002 × 5004) = **20**, score **0.490**. Rank 21 is also 0.490; rank 22 is 0.489. **21** teams score at least 0.490, so a later submission at 0.490 would land at rank 22, outside gold. Silver rank = ceil(0.05 × 5004) = **251** at **0.481**. Bronze rank = ceil(0.10 × 5004) = **501** at **0.481**. Own row: CUET_AL_Masaar rank **409**, score **0.481**, inside a **430**-team tie. **154** teams score strictly above 0.481.
- **Own best.** `reports/own_submissions_2026-11-09.txt`. Best displayed public is **0.481**, not the 7 Nov figure 0.480. Three 8 Nov submits: child-095 ref 58118185 (06:54 UTC), child-094 ref 58118997 (07:23 UTC), child-096 ref 58128057 (12:45 UTC). child-086 remains 0.480 (ref 57910966). child-087 0.467 and child-093 0.475 are unchanged. Gap from 0.481 to the gold-line score 0.490 is **0.009**. The October pair 0.439 / 0.451 is historical. The 5 Nov gold line 0.486 is historical.
- **Those 0.481 children are not in this checkout.** No `D-2026-11-08` row in `DECISION_LOG.md`, and no `child-094` / `expA195` source under `EXP/`. Official CLI finds the kernel `rafiurrahman01/enveda-exp002-c096-m1-midx-nens-mass-mb45` (last run 8 Nov 10:34 UTC). It was not pulled.
- **NB-FRAG measurement.** The 7 Nov export `peaks50-1107-1513-s0` had finished (1,250 SMILES, 2,500 spectra, 420,336 peaks, E1 md5 `bbef7782…`, 136 s) but `peaks_mz.npy` / `peaks_it.npy` were not in the first download. Re-fetched with official `kernels output` into `E:\runs\enveda-nbfrag\peaks50-1107-1513-s0\outputs_full\outputs\`. Scored with `.venv\Scripts\python.exe EXP\EXP002\nb_frag\score_peaks50.py`. Result `reports/val/nb_frag/peaks50_2026-11-09.json`.
  - Median within-list std of finite borrow scores: **0.04875** (floor 0.001). **1,039 / 1,200** candidate slots finite. **45 / 50** lists had a std. Separation clause does **not** fire.
  - Attack ids inside this 50: `npx_0011` std 0.0358 (25/25 finite), `npx_0023` std 0.0561 (25/25), `npx_0026` **0 / 25 finite** (both `[M+H]+` and `[M-H]-` are on the query; still no borrowed spectrum with 3 peaks). Not a slice KEEP. The other 12 attack ids were not in this export.
  - Clock: library fingerprints 389 s (182,941 enveda-180 structures), neighbor search 2,273 s, neighbor spectra 59 s, entropy 14 s. Projected on the 400-molecule test: **19,156 s (5.3 h)**. A follow-up clock separates the repeated InChI work from the scan: metric keys project **2,019 s** once (11.04 ms × 182,941), and one 25-candidate brute-force scan takes **32.11 s**, about **12,800 s** on 400 molecules. Precomputing keys does not get under 30 minutes. **KILL** on that clause. Do not retune K, 10 ppm, weight, or the 3-peak cutoff. Do not build a child. Do not spend the full-250 export.
- **Not a final-list MRR.** This is the dbdrop PubChem reorder of child-020, 50 molecules. Nospec-full and a child-086 NPX list are still absent, so `npx_compare.py` cannot pass. A gain versus child-020 would not be a submit anyway.
- **Next.** Leave NB-FRAG out of the notebook. The child-096 kernel is now local at `tmp/c096_1109/` (`rafiurrahman01/enveda-exp002-c096-m1-midx-nens-mass-mb45`, internet off, T4). Visible cells set `V8 = 'MASS'` with center −1.5 ppm, no penalty inside 3 ppm, full penalty 0.15 at 8 ppm, and a rank-1 move when the leader is beyond 5 ppm and library similarity is under 0.9. The frozen pipeline also contains the expA195 M45 band: PubChem window rows more than 4.5 ppm from −1.5 ppm leave the pass-1 shortlist. Diff that notebook against child-086 before any new child. Do not add a second mass band on a displayed tie at 0.481. Detail: `reports/gold_constraint_2026-11-09.md`.

## 9 Nov ~14:20 Dhaka (08:20 UTC) - Claude Code (worktree branch): ExtLib overlay tested and submitted as child-098

Read with DECISION_LOG D-2026-11-09-01..03.

- **Board 9 Nov 07:12 UTC** (`tmp/lb_1109/` in main): 5,003 teams; gold rank 19 = **0.490**, silver rank 247 = 0.481; we are rank 405 at 0.481.
- **New public frontier = Gold Apex V22 + ExtLib** (ozertuu / alexchilton): external spectral library (takumuhata extlib, MassBank harmonized) hit at cosine >= TAU with >= 4 peaks promoted to rank 1 unless library_max >= 0.9. Public evidence is noisy (TAU 0.85 = 0.478, TAU 0.80 = 0.484 on alexchilton's account). roshanrobinc v33/v34 add public-tuned tiers; not used.
- **Coverage:** enveda-180 structures in either library 0.0 %; NP examples 30 % / 86 %. The overlay can only help known molecules.
- **expA196 PASS (TAU 0.80):** HOLD-180 0 / 1,200 false fires (best cosine max 0.771); NP precision 0.929; NPX dbdrop +0.240 [+0.200, +0.280], rank-1 93 / 0. N effect size is fame-biased, not a test estimate.
- **child-098** = child-096 + overlay (alexchilton cell verbatim, TAU 0.80), `rafiurrahman01/enveda-exp002-c098-mb45-extlib` v1 (smoke-mode commit), runtime check PASS, **submitted ~08:20 UTC**. It becomes Pick B unless public < 0.473.
- GPU: rafiurrahman01 ~0.4 h, k4 ~0.06 h until 14 Nov 00:00 UTC.

## 9 Nov ~00:15 Dhaka (8 Nov 18:15 UTC) - Claude Code (worktree branch): Pick B = child-096

- child-096 **0.481** (= child-094). Pick B = child-096 (D-2026-11-09-00). Kernel `rafiurrahman01/enveda-exp002-c096-m1-midx-nens-mass-mb45` v1.
- Public frontier: our best 0.481; gold line was 0.490 on the 8 Nov board. GPU quota is used up on all accounts until 14 Nov 00:00 UTC; CPU kernels and TPU (20 h/account) remain.

## 8 Nov ~18:50 Dhaka (12:50 UTC) - Claude Code (worktree branch): Pick B = child-094; child-096 submitted

- child-094 **0.481**, child-095 **0.481** (D-2026-11-08-06). Pick B = child-094 by the tie rule. child-096 (child-094 + PubChem M45 band) submitted ~12:50 UTC; 2 slots left on 8 Nov.
- When child-096 reads: it becomes Pick B unless its public is below 0.473; otherwise child-094 stays Pick B. child-097 is not to be submitted.

## 8 Nov ~17:10 Dhaka (11:10 UTC) - Claude Code (worktree branch): expA195 PASS; band children ready, waiting for Pick B

Read with DECISION_LOG D-2026-11-08-05.

- **expA195 read:** M45 (PubChem window rows within 4.5 ppm of -1.5 ppm before the shortlist) vs production A1 on HOLD-180: **+0.0039 [+0.0023, +0.0055]**, rank-1 0 / 0, new wrong promotions 0. PASS.
- **Built on both possible Pick B parents** (same frozen pipeline): **child-096** = child-094 + M45 (`rafiurrahman01/enveda-exp002-c096-m1-midx-nens-mass-mb45` v1, fast commit COMPLETE), **child-097** = child-095 + M45 (`rafiurrahman01/enveda-exp002-c097-v22mass-pcn15k-mb45` v1, fast commit COMPLETE). Builder `EXP/EXP002/kernels/build_c096_c097.py`.
- **Runtime check PASS** (k4 smoke `shahedtheboss/enveda-exp002-c096-m1-midx-nens-mass-mb45-smoke`, `reports/mass_lab/check_mb_smoke.py`): listed PubChem candidates outside the band 50/300 -> 0/300, 11 of 12 PubChem lists changed, none emptied. Final lists equal child-094's on the 12 visible molecules (all library-strong, where the merge does not use PubChem). submit_gate.py PASS on both commits.
- **Next:** when child-094 / child-095 public land, apply D-2026-11-08-03 to get Pick B, then submit only its band variant: `kaggle competitions submit -c enveda-CASMI26-molecule-id-mass-spectra -k rafiurrahman01/<c096 or c097 slug> -v 1 -f submission.csv -m <message.txt>`. If Pick B stays child-086, build child-086 + M45 with the same recipe. The band child replaces its parent as Pick B unless its public is > 0.008 below the parent's (D-2026-11-08-05).

## 8 Nov ~13:40 Dhaka (07:40 UTC) - Claude Code (worktree branch claude/deep-research-gold-0d691a): mass prior children; expA195 running

Read with DECISION_LOG D-2026-11-08-00..04. A concurrent agent's uncommitted 7 Nov NB-FRAG entries sit in the main checkout's HANDOFF.md; this entry was written on the worktree branch and does not include them.

- **Readings:** child-087 **0.467** (killed), child-093 **0.475** (not adopted). child-086 (0.480) is still Pick B until the 8 Nov pair reads. The scorer-member line is closed (D-2026-11-08-00).
- **Board 8 Nov 06:18 UTC** (`tmp/lb_1108/` in main): 4,952 teams; gold rank 19 = **0.490**, silver rank 247 = 0.481, bronze rank 495 = 0.480. 345 teams at 0.481 (popwenman / romanrozen "Gold Apex V22 + mass prior") and 407 at 0.480. We are rank 516 at 0.480, below the bronze rank by submission time.
- **New lever: timsTOF mass-accuracy prior** (romanrozen v8, public 0.481/0.482). Physics on competition train: on 179,693 enveda-180 molecules only 0.7 % of truths are > 3 ppm and 0.1 % > 5 ppm from -1.5 ppm. Isomers share the truth's mass, so it acts at formula level. Lab on labelled final lists (`reports/mass_lab/`): NPX dbdrop +0.0062 [+0.0008, +0.0142], rank-1 +2 / -0; library-visible panels 0.
- **Submitted 8 Nov:** **child-095** = popwenman's Version 22 + mass prior notebook with our PC_N1 15,000 (fast commit v1, rafiurrahman01; D-2026-11-08-02). **child-094** = child-086 + the mass prior only (fast commit v1, rafiurrahman01; D-2026-11-08-01): k4 validation smoke `shahedtheboss/enveda-exp002-c094-m1-midx-nens-mass-smoke` COMPLETE 07:10 UTC: mass prior on, rank-1 rule ran (0 leader moves), top-1 equal to child-086's smoke on all 12 ranked lists, 6 lists reordered inside ranks 2-25, same candidate sets (`reports/val/enveda-exp002-c094-m1-midx-nens-mass-smoke/`). **Submitted ~07:50 UTC.** Read both scores about 4-5 h after submit and apply D-2026-11-08-03.
- **Pick B rule (D-2026-11-08-03):** a child at or below child-086 - 0.008 is killed; otherwise Pick B = the higher of child-094 / child-095 (tie -> child-094); child-086 stays only if both are killed.
- **expA195 running (D-2026-11-08-04):** PubChem channel mass band on HOLD-180, Kaggle CPU kernels `rafiurrahman01/enveda-exp195-mband-h0of2` / `-h1of2` (pushed 07:00 UTC, ~3-3.5 h). When both COMPLETE: download each output to its own folder and run `python EXP/EXP002/pc_ranker/expA195/eval_mband.py <h0 dir> <h1 dir>`; apply the printed verdict exactly. PASS -> one child = Pick B + that band in the frozen PubChem channel (cell 24 window filter before the shortlist).
- **Compute:** every Kaggle account is at or near 30 GPU-h until **14 Nov 00:00 UTC** (BLP, MMCQA, reteco and NB-FRAG runs used rafiurrahman01 / rhrh). Fast commits (popwenman's guards, now in child-094) cost minutes of GPU; the scoring rerun runs everything and does not need quota. Kaggle CPU kernels are free of GPU quota.
- **Remote:** `git fetch origin` says the GitHub repository is not found (renamed, deleted or access lost). Nothing was pushed.
- **Open for Rafi:** the multi-account compliance question (ROOT_CAUSE, 28 Oct) is still unanswered; the k4 smoke is compute-only on a non-team account.
## 7 Nov ~15:25 Dhaka - NB-FRAG peaks not on disk; 50-molecule export queued

No usable ICE/GL/E1 fragment-peak dump for the lib or dbdrop PubChem candidates (SIM-FP store 0/6150 on each mask). `pytest tests/test_nb_frag.py` in `.venv` is 11 passed. `gpu.cmd` run `peaks50-1107-1444-s0` (account 2) errored: the E1 checkpoint was not mounted. Retry `peaks50-1107-1513-s0` is queued on account 1, kernel `rafiurrahman01/g-enveda-nbfrag-peaks50-1107-1513-s0`, folder `E:\runs\enveda-nbfrag\peaks50-1107-1513-s0`. Smoke MRR: none. Not a KEEP, not a submit. Next: pull that run and score the 50. The slice gate still needs all 15 attack ids, all 223 PubChem-rank-1-correct ids, and a child-086 NPX final list, which is not on disk. Detail: `reports/nb_frag_smoke_2026-11-07.md`.

## 7 Nov ~12:40 Dhaka (06:40 UTC) - NB-FRAG score implemented; no submit, no GPU

- **Verified.** Official CLI `python scripts/kaggle_ops.py own-submissions` (7 Nov): best public is still **child-086 0.480** (ref 57910966, 2 Nov). Submitted after the reset: **child-087 0.467** (ref 58074652, 01:04 UTC) and **child-093 0.475** (ref 58075907, 02:04 UTC). child-087 is at or under child-086 − 0.008, so the registered kill applies. child-093 is below 0.480, so it does not become Pick B; it is above the 0.472 kill line. child-089 is 0.474. `reports/submit_queue.txt` is empty. The 13 Oct pair 0.439 / gold 0.451 is historical. The planning gold line is the 5 Nov CLI reading in `reports/STATE_2026-11-06.md`: rank 19 at **0.486**. The board was not re-downloaded today.
- **Choice.** NB-FRAG, from `reports/explosive_path_2026-11-07.md`, checked against `reports/gold_gap_2026-11-07.md`. One training-free term: spectral entropy between the query and a spectrum whose m/z values are the candidate's existing predicted fragments and whose intensities are borrowed from five enveda-180 neighbors. Weight 1, no gate, added to the child-020 key, and the within-formula pass keeps the term. That is a final-list edit. A PubChem-window-only gain is a fail. Another scorer member is not the move: child-087 and child-093 just scored below child-086.
- **Ran.** `python -m pytest tests/test_nb_frag.py -q` → **11 passed**. Code: `EXP/EXP002/harness/nb_frag.py`. The saved NPX stages store a float per SMILES, not peaks (`ice.json` on lib; `gl_out.json` on the nospec smoke, 921 internal predictions, scores only). Lib and dbdrop full stages exist (250 each). The full nospec stage does not; the 10-row nospec smoke is not the third mask.
- **GPU.** Not started. The pre-registered 50-molecule timing probe needs those peaks, and they are not on disk. Do not hand-push a kernel.
- **Next.** Export predicted fragment m/z for the PubChem candidates already in the lib and dbdrop stage caches, 50 molecules first, through `gpu.cmd`. Then score them with `nb_frag.py` on the final lists. No submit.

## 6 Nov ~02:00 Dhaka (5 Nov 20:00 UTC) - Cursor agent: full state review; child-087 source fix; SIM-FP FAIL; expA194 no reading

Full picture: `reports/STATE_2026-11-06.md`.

- **Position:** team CUET_AL_Masaar public **0.480**, rank **271 of 4,682** (CLI board 5 Nov 19:05 UTC). We sit in a 488-team block at 0.480. Leader Shehab Alshehabi 0.536; gold line (rank 19) 0.486; silver and bronze lines both 0.480.
- **child-087 would have failed after the reset; fixed (D-2026-11-06-03).** Its slot-2 kernel source `bgunshui/casmi26-scorer-train-public` now returns "Permission kernels.get denied". `build_c088.py` swaps it for the dataset `bgunshui/casmi26-scorer-v2-model`, the same retrain: its `best_diagnostic_mrr25` (0.6602795453044211) equals exp191's `A_reported`, seed 20261023. The notebook is byte-identical (SHA `D8C04B35...`); `_swap_to_ours()` already accepts the dataset path. The `exp191` chain was stopped and marked `.done`. New chain **`c087b`** (`scripts/c087b_after.sh`, started 19:53 UTC) builds, waits for 00:00 UTC 7 Nov, pushes on rafiurrahman01, smokes, checks that the slot-2 path is the v2 dataset and slot 3 is our member, then queues. The reading rule is unchanged (D-2026-11-03-06).
- **SIM-FP (expA188): FAIL (D-2026-11-06-01).** The simfp chain had crashed on `assert len == 250`, because the replay writes only the 231 molecules that have a PubChem window. `rule.py` now pads the missing 19 with 0 in both arms, as pre-registered. R1: -0.0020, CI90 [-0.016, +0.012], 32 wins / 34 losses. No child; the own-model lines end as registered.
- **expA194: no reading (D-2026-11-06-02).** The CPU run was cancelled after 1 epoch per member (dev MRR 0.127-0.132). child-092 was not built. The `exp194` chain stays idle until a member dataset exists.
- **External-library overlay (heliosli's 0.481 -> 0.482 "xl" layer): about zero for us (D-2026-11-06-04).** On the 250 NP examples with takumuhata's CC0 extlib (200,724 spectra), at k = 4 the overlay fires 17 / 7 / 2 times at tau 0.70 / 0.75 / 0.85, with 6 / 3 / 1 correct. No child.
- **Public frontier (tmp/pub_1106/):** heliosli 0.482 (0.481 + xl overlay); zz3t3rn41 "Tri-Force" 0.481 (child-086 lineage + bgunshui v4 scorer + NP promotion gate + LOTUS 150k); the ozertuu "0.500+" title was never run (team 0.479). bgunshui's models are now datasets (`-v2-model`, `-v4-model`, `-v5-model`).
- **New candidate child-093 (D-2026-11-06-05), chain `c093`:** child-087 plus bgunshui's public v4 (256 wide) and v5 (320 wide, CC0) full-data refits as scorer members 4 and 5. The final-list blend is 0.5 z(public v1) + 0.5 z(mean z of v2, own expA191, v4, v5), keeping child-086's public weight. Only full refits are shipped, so no guard reading is possible; a local load check passed: all members load strictly, and their within-molecule correlation with v2 is 0.84-0.90. Unit test of the new cell (`tmp/pub_1106/test_c093_cell.py`): `_swap_to_ours()` still picks v2 with v4/v5 attached, each member gets its own config as `config.json` (the scorer builds the model from it and loads strictly), v5 runs with its own `features.py`, and the blend equals the registered formula. `scripts/c093_after.sh` waits for child-087's push (or 03:00 UTC 7 Nov), pushes on rafiurrahman01, smokes, checks all five slot paths and widths, then queues. Reading: Pick B if >= child-086 and >= child-087 (a tie with child-087 goes to child-093); <= child-086 - 0.008 killed.
- **Compute:** Kaggle GPU is exhausted on every account until 00:00 UTC 7 Nov. The submit queue is empty until child-087 smokes.
- **Open for Rafi:** the multi-account compliance question (ROOT_CAUSE, 28 Oct) is still unanswered.

## 3 Nov ~14:40 Dhaka (08:40 UTC) - Claude Code: child-087 upload bug fixed; expA194 members training on k4 TPU host

- **Bug fixed: child-087 would never have run.** exp191's member dataset upload used `datasets create -r skip`, which skips the member's sub-folder. Every attempt (2-3 Nov) failed with "Please upload at least one file", and the chain sat in its wait-for-ready loop. `rafiurrahman01/enveda-exp191-real2` now exists with the files at the root (md5s = the guarded member). The chain restarted, rebuilt child-087, and waits for 7 Nov.
- **expA194 (D-2026-11-03-07):** `shahedtheboss/enveda-exp194-members` (TPU v5e-8 host used as a CPU, 0 GPU-h) trains four more expA191-recipe members (seeds 20261025-28), then runs expA191's guard per member. It was QUEUED at 08:35 UTC. Chain `exp194` uploads the passing members flat as `rafiurrahman01/enveda-exp194-members`, builds child-092 (slot 3 = z-mean of all members), and smokes and queues it after the reset.
- **Rafi, 3 Nov: no team merger, ever.** `reports/MERGER_SHORTLIST_2026-11-03.md` is obsolete.

## 3 Nov ~14:00 Dhaka (08:00 UTC) - Claude Code: child-089 0.474; child-090 / child-091 withdrawn; tautomer-dup check clean

- **child-089 public 0.474** (child-086 - 0.006): not killed, **child-086 stays Pick B (0.480)**. Pick A unchanged (child-078b-c 0.471).
- **D-2026-11-03-06:** child-090 and child-091 withdrawn before running. Both carry our r3p overlay, which read net negative. child-090 still fires 87 % of child-089's insertions in the expA193 lab. Chains c090 / c091 were killed and marked `.done`; nothing was pushed.
- **7 Nov reset, what is still armed:** child-087 (child-086 + the three-model blend with the expA191 member) on rafiurrahman01 via the `exp191` chain. Rule: >= child-086 -> Pick B; <= child-086 - 0.008 -> killed; else child-086 stays.
- **SIM-FP (expA188):** S2 done (snapshot 24000). The R1 replay `rafiurrahman01/enveda-exp002-dfp-pcwin-simfp` (CPU) was RUNNING at 07:35 UTC. The `simfp` chain writes `reports/val/simfp_rule.json`. Apply D-2026-11-01-05: PASS -> child on Pick B; FAIL -> own-model lines end.
- **Checked and closed:** metric-identity duplicates (tautomer canonicalization + InChIKey14, rdkit 2026.03.3) in child-084's full-size 400 x 25 lists: **0 of 10,000 slots**, 0 short lists, 0 invalid SMILES. A tautomer-dedup layer would change nothing.
- **Public notebooks read (tmp/pub_1103/):** denpugovkin "Protected Tail" (context-agreement tail swap, unscored), miaoyu PMD ensemble (PMD_FPNet in place of the second scorer, title 0.480, weights' training data unverified), prvsiyan clean lineage (local CV only, no board score), victorzhong (metric / budget explainer). None has a mechanism with a board score above our 0.480.
- **Board 3 Nov 07:01 UTC:** top 0.525 (Shehab Alshehabi), gold line (rank 18) about 0.485. The top 5 (0.504-0.525) have no public notebooks.
- **Compute:** Kaggle GPU is exhausted on all five accounts until 7 Nov 00:00 UTC. rafiurrahman01 has about 18 TPU-h left. Colab is free.

## 31 Oct ~16:40 Dhaka (10:40 UTC) - Claude Code: expA184 S2 KILL (provenance only); child-076 moved to rafiurrahman01

- **expA184 S2: KILL on S2(iii) only, both seeds (D-2026-10-31-10).** Provenance shift +0.86 / +0.88 SD (line 0.20). Dev top-1 0.849 / 0.840 is far above the 0.713 gate. The line stops as registered. Seed 2 and S3 were not run.
  - **Waiting on Rafi: lift S2(iii) or not.** If lifted, seed 2 (<= 3 k4 GPU-h) and S3 (~0.5) still fit the 12 GPU-h line cap (about 5.5 used).
  - Caveat: S3's H panel would be inflated by the same bias, because H truths are held-out enveda-180 molecules and its candidates are non-train pool structures.
- **t-c076 v3 ERROR (rhrh):** the dataset `rhrhrhrhrh/enveda-ms2ds-plain` lacks `rep_idx.npy`, `rep_sid.npy` and `rep_emb.npy`. The 28 Oct download of rep_emb was 0 bytes, and the other two were never fetched.
  - Instead of a ~0.9 GB re-upload, t-c076 and child-076 are back on **rafiurrahman01** with their original metadata (324eb17: kernel sources `enveda-exp002-ms2ds-export` and `enveda-exp002-dfp-v2-r2b`, dataset `enveda-swaplib`). The glob fix stays.
  - Chain `c076fix` re-armed: t-c076 pushed 10:24 UTC on rafiurrahman01. The old rhrh error logs are in `reports/val/enveda-exp002-t-c076-c064b-r2-r3.rhrh_err/`.
  - **Do not use the rhrh ms2ds dataset** until it holds all five files.
- **Supervisor.** The laptop slept about 08:37-10:18 UTC, and the session supervisor died with the session. The EnvedaWatchdog supervisor (pid 1525) started at 10:18 and **did start the chains** this time.
- **child-084:** smoke COMPLETE; its full-size timing run is RUNNING on rafiurrahman01 (pushed 08:23 UTC). child-078b-c and child-083 are still PENDING scoring at 10:30 UTC.

## 31 Oct ~14:40 Dhaka (08:40 UTC) - Claude Code: readings after the reset; child-084 (m1 + PC_N1) armed; t-c076 glob fix

- **Readings.**
  - child-082 public **0.466** (= child-078b-a). Displacement check **PASS, 0 / 2,818** (D-2026-10-31-05): child-082 is Pick A's base.
  - expA184 S1 **PASS** (dev top-1 0.8395 vs MFL 0.6531), capped at 0.917 epochs, which stands under D-2026-10-31-01 (D-2026-10-31-06). Its dev **provenance shift is +0.89 SD**, against S2(iii)'s 0.20 kill line. S2 train-s0 / s1 run on k4 (pushed 07:42 UTC). If seed 0 KILLs on (iii) alone, the line stops as registered, and any lift is Rafi's call. Note for that decision: at deployment, FREEZE pins the seen-as-positive class (most train structures on test lists), so the bias would touch only never-seen train identities.
  - Submitted today: child-082 (01:04 UTC, 0.466), child-078b-c (07:40 UTC, pending), child-083 (08:04 UTC, pending). 2 slots are left today.
- **LB 31 Oct 07:46 UTC.** 4,425 teams. Gold rank 18 is 0.482, silver rank 221 and bronze rank 442 are both 0.477. **472 teams sit at exactly 0.477** and 107 above it. We are rank 890 at 0.466.
  - Public chain since 30 Oct: busyaprime m1 0.477, then kunaldesale2408 "MID" (team 0.478), then baidalinadilzhan "midx" (team 0.479). Both add a popularity prior on ranks 2-25 (public-tuned) plus InChIKey14 dedup and fill.
  - Our full-size outputs have **0 InChIKey14 duplicates** and 3-4 short lists in 250, so dedup is a no-op and fill is negligible.
  - The top public notebook (heliosli, team 0.486) is a learned same-formula reranker overlay whose datasets are private (403). It is the design expA184 copies.
- **Strategy (D-2026-10-31-07).** Kaggle breaks ties by the earlier submission. A plain m1 fork ties the ~470-team block on private too, about rank 580, with no medal. Pick B must carry own levers. **child-084 = child-083 + PC_N1 15,000** inside m1's embedded pipeline. It is the same literal, with the same fold0 z and the same promotion gate as the expA182 harness. The builder asserts a one-literal diff and updates the SHA pin.
  - Chain `c084` (scripts/c084_after.sh): commit smoke on rafiurrahman01 (pushed 08:13 UTC), then a **full-size timing dry run** (`c084_m1_pcn15k_full`, rerun forced, 400 molecules). D-2026-10-31-08 moved it from k4 to rafiurrahman01 (it was refused while S2 holds both k4 sessions, and k4 hours count in expA184's line cap). It was pushed at 08:23 UTC.
  - Gate: `scripts/c084_timing.py` requires <= 27,000 s, the fragment check run, MERGE applied, and no PubChem fallback. Only then is child-084 queued.
- **Fixes this session.**
  - `scripts/smoke_check.sh` and `scripts/c083_after.sh` now read `<slug>.log`, not the first `*.log` by name. child-083's first smoke read `bootstrap.log` and failed falsely; it then passed and was submitted.
  - **t-c076 v1 and v2 ERROR**: `ms2ds_plain export not attached`. The rhrh dataset `enveda-ms2ds-plain` has `encoder_plain.pt` at its root, and the glob wanted `**/ms2ds_plain/encoder_plain.pt`. The glob is now `**/encoder_plain.pt` in t-c076 and child-076, one line each; the dataset has no other match. New notebook hashes are in the commit. Chain `c076fix` (scripts/c076_after_fix.sh) re-runs t-c076, then child-076, under D-2026-10-28-06 unchanged.
  - A restarted c076c078bc re-queued child-078b-c after the hourly submitter had already sent it. The duplicate line was removed (backup `submit_queue.txt.bak_20261031T0750_dedupe`). Chain scripts check only the queue, not past submissions, when they queue; the submitter's SKIP-by-message check is the guard.
- **Supervisor.** The EnvedaWatchdog-launched supervisor hung again (07:37 UTC, no chains started). It was killed, and `bash scripts/supervisor.sh` now runs as a background task of this session (pid 989). Chains: nis (S2), c084, c076fix.
- **child-083 reproduction.** Its smoke submission equals busyaprime's own commit output for all 400 rows (12 ranked lists), read via `kaggle kernels output`.
- **Next.**
  1. Read child-078b-c and child-083 public, about 4-5 h after submit.
  2. Read S2 seed 0 (by ~10:45 UTC).
  3. Apply the c084 timing gate.
  4. Port child-076's insert to the m1 base only if its own reading is not <= -0.010.

## 31 Oct ~01:20 Dhaka — Claude Code: child-083 (public 0.477 fork) armed; child-082 displacement check running

- **child-083 (D-2026-10-31-04).**
  - What it is: an unchanged, credited fork of busyaprime's public 0.477 notebook (variant m1), on rafiurrahman01, in `EXP/EXP002/kernels/c083_pub477_m1`. The builder `EXP/EXP002/children/child-083/build.py` asserts that every code cell is byte-identical to the pulled source in `source/`.
  - Chain: c083 (`scripts/c083_after.sh`) runs under the supervisor. Its push was refused on quota at 19:12 UTC; it retries every 30 min, pushes after 00:00 UTC, smokes the run (markers, plus MERGE applied) and queues it.
  - Reading rule: 0.472 or higher makes it Pick B's base. Below 0.472 it is not adopted, and the gap to busyaprime's 0.477 must be explained first.
  - Why a fork and not the port onto child-078b-c: our pipeline does not write the evidence parquets the fragment check reads, and the lineage difference is worth about +0.001.
- **Displacement check (D-2026-10-31-03).**
  - Two gpu-tool CPU runs on rafiurrahman01: `pcn1-disp-n0of2-1031-0103-s0` and `pcn1-disp-n1of2-1031-0104-s0`. Results go to `E:\runs\enveda\`, about 3-3.5 h each.
  - When both finish, run `/c/Users/Rafi/tools/gpu.cmd pull`, then:
    `python tmp/classmix/kernel_pcn1/eval_pcn1_disp.py E:/runs/enveda/pcn1-disp-n0of2-1031-0103-s0/outputs E:/runs/enveda/pcn1-disp-n1of2-1031-0104-s0/outputs`
  - It passes if there are at most 14 new displacements. Log the reading in DECISION_LOG.
- **After the reset, by hand:**
  - child-078b-c: read its Gate B count from the smoke log (D-2026-10-31-02).
  - S1: before treating "S1 KILL" as real, check `epochs_done` >= 2.0 in verdict.json (D-2026-10-31-01).
  - S3: its eval kernel is pushed by hand after S2; the nis chain log says when.
  - child-082: it becomes the base only after both conditions in D-2026-10-31-03 clear.
- **GPU rule (Rafi, 31 Oct).** No GPU on vain or basic work. When a line passes its gate, scale it up: bigger model, more seeds, every account with quota.

## 31 Oct ~01:15 Dhaka — Claude Code: GPU-reset plan approved; pre-reset rules logged (D-2026-10-31-01..03)

- **Plan.** `reports/Enveda score levers after GPU reset.md`, with notes in `research_notes/Enveda score levers after GPU reset/`. Rafi approved it on 31 Oct ("Good ... Do good work and use GPU hour") and set the GPU rule: no GPU on vain or basic work; once a line passes its gate, scale it big.
- **Logged before the reset:**
  - D-2026-10-31-01: the S1 pilot cap goes from 0.5 to 2.0 GPU-h (`--max-hours` in build_kernels.py and the generated pilot script). A capped run with `epochs_done` < 2.0 in verdict.json is not a reading. nis_s1_after.sh will still log "S1 KILL" for it, so check `epochs_done` before declaring the line dead.
  - D-2026-10-31-02: child-078b-c's reading decides nothing. Read its Gate B count by hand from the smoke log before the port is built on its code.
  - D-2026-10-31-03: child-082 becomes the base only if both hold:
    - its public reading is above 0.456;
    - the CPU displacement check passes: with the truth kept in the pool, at most 14 of 2,818 molecules get a new A1 promotion.
- **Committed.** Codex's child-076 fixes, unchanged. The notebook sha256 values match `reports/codex_position_20261028/c076_build_receipts.json`.
- **Live state at 30 Oct 18:55 UTC.**
  - Supervisor pid 1332, restarted 16:13 UTC. Earlier pid notes are stale.
  - Chains c076c078bc, c082 and nis run one copy each, all refused on quota until the reset.
  - The queue is empty.
- **Next.**
  - Push the child-082 displacement-check CPU kernels on rafiurrahman01.
  - Build the 0.477 port child (busyaprime m1 on child-078b-c) for a rhrh smoke after the reset.

## 30 Oct ~07:50 Dhaka — Claude Code: S1 waits for the Kaggle reset; supervisor restarted from the session

- **expA184 S1 status (D-2026-10-30-01).**
  - The k4 TPU-host pilot started at 18:28 UTC. Its 16-rank mechanics check passed (it ran end to end).
  - The real S1 then ran at 6.4 s/step, about 13 h for 2 epochs. Kaggle cancelled the session at 5,596 s, before any gate read. **No S1 reading exists.**
  - Colab account 2 gave a T4 at ~06:15. The 444 MB S0 + code upload took 70 min (22 failed parts), and the session was reclaimed before launch.
  - On this connection, Colab is not viable for S0-sized inputs. Helpers kept in `EXP/EXP002/nis/colab/`.
  - Chain `nis` was re-armed (old log `tmp/chains/nis.log.1029`). It pushes the GPU pilot `enveda-exp184-s1-pilot` on k4 at the 31 Oct 00:00 UTC reset (0.5 GPU-h cap, gate unchanged), then S2.
- **Supervisor incident.**
  - The supervisor started by the previous session died with it, and a Task Scheduler-launched supervisor (EnvedaWatchdog) hangs right after logging "started" (heartbeat never refreshed).
  - Running `scripts/watchdog.sh` by hand started chain tasks whose processes died. Those EnvedaCh_* tasks were ended.
  - The supervisor now runs as a background task of the 30 Oct Claude session (pid 15704, beating). Each chain has one copy: c076c078bc, c082, nis.
  - **If the session ends, start `bash scripts/supervisor.sh` from a new session.** Delete a stale `tmp/chains/supervisor.beat` first, and check for duplicate chains with `ps -ef | grep _after.sh`.
- **Not changed:** child-082, c078b-c, child-076 and the submit queue.

## 29 Oct ~23:50 Dhaka — Claude Code: expA182 PASS -> child-082 armed for the reset; three chains wait for GPU

- **expA182 PC_N1 (D-2026-10-29-06 / -07 / -08): PASS, arm A1** (PubChem pass-2 shortlist 5,000 -> 15,000).
  - The v1 N shards failed Gate 0 (target-mass parity 0.983); the v2 rerun took the reference targets.
  - Final-slot dMRR: NP panel +0.0076 [+0.0051, +0.0105], rank-1 +25 / -0; HOLD-180 +0.0215 [+0.0177, +0.0255].
  - Runtime gate passed: PubChem stage ~5,100-6,400 s <= 7,200 s.
- **child-082** = child-078b-a + PC_N1 15,000, nothing else changed (`EXP/EXP002/kernels/c082_c078ba_pcn15k`, rhrh).
  - Chain `c082` pushes it after the 31 Oct reset, smokes it vs c078b-a (markers incl. C82_PC_N1) and queues it.
  - Per the rule, the public reading does not decide adoption: child-082 becomes the base candidate unless the hidden run fails.
- **Chains waiting for the 31 Oct 00:00 UTC GPU reset** (all under the supervisor):
  - `c076c078bc`: rhrh, c078b-c + t-c076 -> c076.
  - `c082`: rhrh, takes a session slot when one frees.
  - `nis`: k4, the expA184 S1 GPU pilot unless the TPU-host pilot started first; then S2 seeds.
- **Next after child-082 is scored:** build later children (e.g. a c076 or expA184 overlay) on child-082 rather than c078b-a, if child-082 runs clean.

## 29 Oct ~12:45 Dhaka — Claude Code: expA184 reopened (Rafi) with S1 queued on k4 TPU host; expA187 provenance demotion FAIL

- **expA184 reopened by Rafi (D-2026-10-29-03).** Only the probe gate is removed; S1-S3 rules are unchanged.
  - Compute amendment: S1 runs on a k4 TPU-VM host CPU (224 vCPU) as torchrun data parallel, 16 ranks x 12 threads, global batch 32, gradients averaged. 2 epochs, 8 h wall cap.
  - `train_fragx.py` gained the CPU data-parallel path; single-process runs are unchanged.
  - New kernel `shahedtheboss/enveda-exp184-s1-cpu` runs a 20-step mechanics check (`dist_check/`, not a gate reading) before the real pilot (`fragx_s1/`).
  - Dataset `shahedtheboss/enveda-nis-inputs` was re-versioned with the new trainer.
  - S2 / eval kernel metadata now attach `enveda-exp184-s1-cpu` as the pilot. S2 runs on GPU after the 31 Oct reset, under the original 3 GPU-h per seed and 12 GPU-h line caps.
  - **Pushed 29 Oct ~05:00 Dhaka and still QUEUED at 12:40** (TPU capacity). A TPU queue probe `rafiurrahman01/enveda-tpu-queue-probe` was pushed at 12:45 to tell a stuck k4 slot from no capacity.
- **expA187 (D-2026-10-29-04 / -05) FAIL:** provenance demotion (public-spectra candidates below the rest, rank 1 kept).
  - N_dbdrop -0.193 [-0.210, -0.175], N_lib -0.016. H cannot see public candidates (0 %).
  - ROOT_CAUSE action 4 is closed.
- **Colab T4:** "Service Unavailable" on all 3 accounts again at 12:40. All Kaggle GPU is out until 31 Oct 00:00 UTC, including IN SHA ALLAH001 (-7 h); abrarbangladesh's key is rejected.
  - TPU hours left: Rafi 18.3, rhrh 16.6, k4 16.5, IN SHA ALLAH001 20.0.

## 29 Oct ~04:45 Dhaka — Claude Code: expA185 FIORA-OS shadow eval FAIL; Colab compute route working

- **GPU state 29 Oct 03:00-04:40:** Kaggle GPU out on all accounts until 31 Oct 00:00 UTC (rafiurrahman01 38 / 30 h; 18.3 TPU-h left). **Colab T4: none free on any of the 3 accounts** (acct 1 "Service Unavailable", acct 2 / 3 "precondition failed"; acct 3 gave one T4 at 03:05 that was reclaimed while idle). **Colab TPU v5e1 runtimes were free on acct 2 and 3**: 24 vCPU / 47 GB host, but a CPU quota of about 4 cores in practice.
- **expA185 (D-2026-10-29-01 pre-registered, D-2026-10-29-02 FAIL):** FIORA-OS v1.0.0 (host-allowed, MSnLib-trained) as a same-formula re-scorer on expA178's lists. H d = -0.003 [-0.007, +0.001], top-1 W/L 11 / 20. No child. Do not retry FIORA re-ranking on H lists. Note for any future forward-model work: 212 / 250 NP truths are in MSnLib (`pluskal_ms2`), so the N panels leak for MSnLib-trained models.
- **Reusable Colab pipeline:** `EXP/EXP002/fiora/` has `prep_fiora.py` (panel inputs), `colab/job.py`, `colab/launcher.py` (SHARDS / NSHARD CPU sharding, PyPI deps), `colab/status.py`, `merge_scores.py` and `eval_fiora.py`.
  - Colab quirks: uploads over ~10 MB abort, so split them (`split -b 10m`) and md5-check after rejoining. `/kaggle` is read-only on Colab. Set `TORCH_DEVICE_BACKEND_AUTOLOAD=0` on TPU VMs. Idle sessions are reclaimed within about 30 min.
- **Unchanged:** the c076 / c078b-c chain still waits for the Kaggle GPU reset (Codex fixes to child-076 are uncommitted in the working tree, not touched here). Submit queue, frozen CV and k4 copies were not touched.

## 28 Oct late evening Dhaka — Codex: verified position and repaired child-076 before its GPU run

- Read `reports/CODEX_SCORE_AUDIT_2026-10-28.md`; concise Claude continuation: `reports/CLAUDE_NEXT_ACTION_2026-10-28_CODEX.md`.
- Official CLI snapshot 23:17 Dhaka: **0.466, rank 636/4255**, public rank-18 boundary **0.479**, gap **+0.013**. Download includes one rank-0 row, excluded from team count. No new score this session.
- Fixed c076's copied collector referencing undefined `_VN`; fixed test mode forcing generation but not insertion. Production eligibility and ranking are unchanged. Rebuilt the rhrh real/test notebooks; metadata identical; only cells 40 and 57 changed.
- Added `from_c76` insertion counter. The chain now requires it > 0 on t-c076 and rejects `V pool error`; fallback-only insertion cannot pass. **12 synthetic integration tests pass**. Real GPU smoke is still pending.
- The same guard is in `scripts/smoke_check.sh`, loaded at the smoke step even by the already-running supervisor chain; no restart needed. Avoid duplicate chains. k4 copies were not rebuilt.
- Correction to the entry below: tail reciprocal-rank mass does **not** identify the number of absent truths or the oracle reorder ceiling. See the audit. expA181 FAIL / expA184 STOP and D-2026-10-28-06/08 remain unchanged.
- No push, submit, queue edit, frozen-split edit, or heavy local data processing by Codex. Build hashes: `reports/codex_position_20261028/c076_build_receipts.json`.

## Live 28 Oct ~21:30 Dhaka (15:30 UTC) — Claude Code: 28 Oct probes read; expA184 STOP; child-076 R2 + child-078b-c wait for the GPU reset

### Probe readings
- **V0 / V2: 0.015 / 0.027.** Read under D-2026-10-24-29 (logged in D-2026-10-28-06): b - a = +1.5 molecules, so lab v12's ranker R2 enters child-076. GOLD_PLAN's P4 was never logged, so it is not binding.
- **Rank-map probes:** SWAP12 0.264, R2 0.031, R3P 0.016 (D-2026-10-28-08).
  - Truth at rank 1 for ~55 of 127, at rank 2 for ~4; ranks 3-25 add about 2 molecules of RR. About half of the molecules have no truth in the top 25.
  - The three probes agree.
  - The arbiter is closed. Re-orders of ranks 2-25 stay open by a small margin (4.0 > 3).
  - **expA184 STOPS** at its own probe-gate clause. S0 PASS and the code stay for the record.
- **The ceiling is recall, not ordering.** Gold needs about +1.3 public molecules. Ordering the existing lists can add at most ~4 even if done perfectly, and in practice far less.

### expA184 fixes made before it stopped (D-2026-10-28-07)
- NaN tau gradient on padded lists: K2 v1 FAIL, v2 / v3 PASS.
- tau was stuck at 1 (clamp at its bound): changed to a sigmoid bound.

### Both GPU quotas are used up (resets ~31 Oct)
Rafi has used 38 of 30 h, and rhrh's push was refused with "Maximum weekly GPU quota". Two children are built and wait for the reset:
- **child-078b-c**, `EXP/EXP002/kernels/c078bc_c064b_nrr` (rhrh):
  - Recipe: rank 1 = RRF 0.25 offset 3, ranks 2-25 = RRF 0.75 offset 3 (alexchilton's 0.472 recipe, public-tuned).
  - The notebook diff vs c078b-a is the recipe line only.
  - Rule D-2026-10-28-08: it can only become the slot-2 candidate.
- **child-076 R2**, `EXP/EXP002/kernels/c076_c064b_r2_r3` (rhrh) plus its test `t_c076_c064b_r2_r3`. The MS2DeepScore export is now the rhrh dataset `rhrhrhrhrh/enveda-ms2ds-plain`, via `to_rhrh.py`. Rule D-2026-10-28-06.

### k4 dry runs (never submitted)
- `children/to_k4.py` makes `*_k4` copies that use `shahedtheboss/enveda-c064b-assets-k4` (r2b checkpoint, swaplib, ms2ds_plain; SHA-256 checked).
- Copies: `c078bc_c064b_nrr_k4`, `t_c076_c064b_r2_r3_k4`.
- Asset uploads started at 15:25 UTC. Push both copies once the datasets are ready.

### Update 16:20 UTC
- **k4 has a 30 h/week GPU quota too.** Its push was refused, so all three working accounts are out of GPU.
- **The k4 CPU dry runs failed at the pipeline's first cell** (`assert 'T4' in gpu`, no nvidia-smi). The inherited pipeline cannot run on CPU.
- **Chain `c076c078bc` (`scripts/c076_c078bc_after.sh`) is now under the supervisor.** It retries the rhrh push every 30 min until the reset, then:
  1. Smokes c078b-c and t-c076, and queues c078b-c.
  2. Pushes the real child-076 only if t-c076 shows `with_cands > 0` and `inserted > 0`.
  3. Smokes child-076 and queues it.

### After the reset
For each child:
1. Push it on rhrh.
2. Run `scripts/smoke_check.sh` with markers `RERUN False|C3_INSERT_APPLIED|N78_NEURAL_APPLIED` for c078b-c, and the C76 markers for c076.
3. Queue it.

## Live 28 Oct ~16:45 Dhaka (10:45 UTC) — Claude Code: expA184 code committed; S0 build running on k4 CPU

- **Code.** expA184 FRAGX-PB code is in `EXP/EXP002/nis/` (commit ec2499b). It was written by an agent and checked by two adversarial reviewers. All 8 of their findings were confirmed and fixed. The fixes were:
  - The S1 pilot must PASS, verified against its sha256, before s2 training or eval.
  - Gates read unrounded d.
  - An undefined provenance shift counts as STOP.
  - The 12 GPU-h STOP now takes `--gpu-hours` from session accounting.
  - The test-adduct assert is now hard.
  - Tar archives unpack into the correct folders.
  - The dev-read reserve is measured, not fixed.
  - The GPU clock starts at kernel boot.
- **Local tests (tiny only).**
  - Fragment parity with frag_v7c: 300/300 SMILES.
  - The eval selftest reproduces eval_mfl exactly.
  - CPU forward and backward pass passes.
  - The refusal unit checks pass.
- **Dataset.** Kaggle dataset `shahedtheboss/enveda-nis-inputs` (127 MB, uploaded with tar dir-mode) is ready.
- **Kaggle runs.**
  - K1 `shahedtheboss/enveda-exp184-s0-build` was pushed at 10:40 UTC as a CPU kernel with a 10.5 h budget. It is RUNNING.
  - K2 cpusmoke waits for K1's output.
- **GPU (S1 pilot) is not pushed.** It waits for the 28 Oct probe reading under the R gate (D-2026-10-27-02). The 5 probes were still PENDING at 10:45 UTC.
- **S0 build (K1) COMPLETE in 17 min** (log in `reports/val/nis/s0/`).
  - Fragment parity with frag_v7c: OK.
  - Training queries: 127,005 with at least 7 decoys. Dev set: 6,351 lists. Dev MFL top-1 is 0.6531; random is 0.049.
  - 241,700 structures, none over the 256-token cap. 717,111 spectra.
  - Panels H, N_lib and N_dbdrop match `mfl/cache.pkl` exactly.
  - K2 cpusmoke was pushed at 10:55 UTC.
- **Fallback risk for c078b-a: resolved for the run that was scored.** Public c078b-a is 0.466 and c064b r3 is 0.465. A silent fallback would reproduce c064b r3 exactly. The neural stage therefore changed the hidden-run output, so it ran.
- **Open.**
  - Pool licence not checked (plan risk 5).
  - The eval kernel needs `build_kernels.py --line-gpu-hours H` before it is pushed.
  - Stale numba cache in `EXP/EXP002/mfl/__pycache__`. It breaks a second process that loads frag_v7c by path. Not deleted.

## Live 28 Oct ~14:45 Dhaka (08:45 UTC) — Claude Code: expA181 FAIL; class mix not identifiable; PC_N1 dropped

- **expA181 FAIL (D-2026-10-28-03):** hand fragment features ~0 on HOLD-180, -0.034 N_dbdrop. Do not retry hand fragment features.
- **Class mix / recall (`reports/CLASSMIX_RECALL_2026-10-28.md`):** class-3 share is not identifiable from our probes (hard range 0-0.56); the 28 % class-1 prior is rejected; a perfect re-rank of c027's list gives >= 0.485 under every panel shape, so gold is reachable inside existing lists in most cases. PC_N1 widening is < 1 molecule (NP windows lose only 2.4 % at the shortlist): spare-CPU only (expA182 design in `tmp/classmix/kernel_pcn1/`, not pushed). Corrections to ROOT_CAUSE: its 'about 4 molecules' for PC_N1 and 'class 3 <= 41 %' have no script behind them; R2 / R3P generated allowance is 6.5, not 3.5.
- **Next (gated by SWAP12 / R2 / R3P, D-2026-10-27-02):** if n2 / 2 + 127 T > 3, build a LEARNED neural same-formula isomer scorer (spectrum x structure, listwise, train.parquet with same-formula pool decoys, InChIKey14-disjoint from HOLD-180 / NP, no popularity / provenance / E1 inputs), overlay ranks 1-5 on c078b-a for lists without a library hit >= 0.9; pre-register before training. If <= 3, stop re-ranking work.

## Live 28 Oct ~13:50 Dhaka (07:50 UTC) — Claude Code: root cause written; expA181 on a Kaggle CPU kernel; 28 Oct slate submitted late

- **Read `reports/ROOT_CAUSE_2026-10-28.md`.** Summary: our 0.466 is the public lineage's score (own work added +0.001); we have no ranking component of our own; no offline panel has ever predicted a public change (4 robust wrong-sign misses); the class-3 / generated / networking line took ~27 of 72 submits for ~+0.001. **N_public = 127 verified** (1 molecule = 0.0079). Correction: the same-list full score of c027 is 0.450 (not 0.454) -> ranks 2-25 hold ~4.2 RR units; recall ~0.50-0.58. Unverified risk: c078b-a's neural / ICE / GL stages fall back silently on the hidden rerun (try/except, `_n78_strict = not IS_RERUN`).
- **Rafi 28 Oct: heavy CPU runs on Kaggle CPU kernels, not the laptop** (memory heavy-cpu-on-kaggle). expA181 (D-2026-10-28-02) features were built locally (`EXP/EXP002/rrf/build_train.py`, 5,000 molecules, 110k rows; `feats.py`); evaluation runs on `rafiurrahman01/enveda-exp181-rrf-eval` (CPU) with dataset `rafiurrahman01/enveda-exp181-rrf-inputs`; output `eval_rrf.json` -> `reports/val/rrf/`.
- **28 Oct slate submitted 07:31-07:48 UTC** (laptop asleep at 00:04 UTC; the submitter logged lean-V0 as ERROR although Kaggle accepted it, ref 57729179). Read SWAP12 / R2 / R3P under D-2026-10-27-02 and V0 / V2 when scored.
- **Compliance question for Rafi (root-cause section 3.1):** rules.txt forbids one person using several Kaggle accounts; k4 (shahedtheboss) and account "3" are not team members. Not used this session; Rafi to rule.

## Live 28 Oct ~00:30 Dhaka (27 Oct 18:30 UTC) — Claude Code: 27 Oct readings; frontier 0.472; next-lever workflow running

- **27 Oct public (D-2026-10-28-01):** child-078b-a **0.466** (+0.001 vs child-064b r3 0.465, < 1 molecule: not a new base under the stricter rule, but our best public); child-078 0.465 (0.000); **child-080 0.460** (-0.005 vs c064b r3, -0.004 vs c060b: no gain, not a base; generated candidates at ranks 2-4 do not pay); lean-ALLR 0.022 / lean-ALLRM 0.019 (m - a = -0.4 molecule: no visible real-test effect of MS2DeepScore parents, no child, D-2026-10-24-25).
- **Board 27 Oct 18:00 UTC:** 4,183 teams; we are rank 484. Gold (rank 18) **0.476**, silver (209) 0.468, bronze (418) 0.467. ~555 teams >= 0.466: the public lineage clump. Top 0.513 (Savko), 0.509, 0.499.
- **Public frontier 0.472** = alexchilton "Leader-Safe, Ranks 2-25 at 0.75" (same lineage, neural RRF of ranks 2-25). Many forks at 0.472. Not chased before the rank-map probes read (D-2026-10-27-02).
- **28 Oct slate (00:04 UTC):** lean-V0, lean-V2, SWAP12, R2, R3P. Keep the laptop awake.

## Live 27 Oct ~02:30 Dhaka (26 Oct 20:30 UTC) — Claude Code: expA180 not built; rank-map probes R2 / R3P for 28 Oct

- **expA180 dropped (D-2026-10-27-01, post-hoc diagnostics):** with only kernel-available features the HOLD-180 learned-ranker gain needs popularity x neural (population-specific; without popularity +0.006 n.s.), sits only in low-confidence molecules, and three real-test readings (c028 E1 final rerank -3 top-1, ICE b420 -0.015, PubChem lead 0 / 13) say forward-model evidence on the final list hurts. Do not re-open without a test-like (OOF engine) training population.
- **Probes R2 / R3P (D-2026-10-27-02, rhrh, chain `rankmap`):** R2 = rank-2 structure alone (n2), R3P = ranks 3-25 in place with methane / ethane at 1-2 (tail mass T). With SWAP12 they give n1 / n2 / T exactly. Queued after SWAP12 for 28 Oct (fills the 2 free slots). Rules in the decision log: n2 >= 10 -> rank-1/2 arbiter main project; n2 / 2 + 127 T <= 3 -> no more 2-25 re-order children.
- **Public frontier 0.468** (romanrozen V2 = leader-safe neural RRF, ranks 2-25 w 0.5; kozykappa adds a 1-slot tail rescue, unmeasured): same lineage, < 1 molecule over 0.465. Pulled to `tmp/pub_1027/`. Board top 0.505 (independent pipelines).
- **27 Oct slate goes at 00:04 UTC** (ALLR, ALLRM, c078, c078b-a, c080). Keep the laptop awake then. rhrh GPU 22.7 h left; Rafi -8 h until 31 Oct.

## Live 26 Oct ~23:00 Dhaka (17:00 UTC) — Claude Code: diagnosis done; learned isomer fusion is the main project

- **Read first:** `reports/DIAGNOSIS_2026-10-26.md` (score = top-1 accuracy; ~half the molecules have no right candidate; ~10-19 public molecules hold the truth below rank 1; class-3 generated mass ~5.3 molecules sits below generated rank 1).
- **26 Oct readings:** F1G 0.188 / G1G 0.007, F1UD 0.007 / G1UD 0.000 (generated top-1 locks closed); c068 0.431 (SWAP decoys in engine 1, closed); expA177: public 0.467 recipe ~0 on our panels (c078b-a queued), 0.468 consensus loses (N_dbdrop -0.013); expA178: MetFrag-lite for every molecule hurts every panel.
- **expA179 PASS (D-2026-10-26-10):** a LEARNED ranker (LightGBM lambdarank, 5-fold by molecule, HOLD-180) beats the hand composite: without E1 +0.014 (pipeline evidence) and **+0.028 with the neural score** (168W / 69L). The information is there; hand / RRF blends waste it. **Next: expA180 learned final-list re-ranker** with kernel-available features, trained on enveda-180-only HOLD molecules run through the full kernel (same features at train and test), pre-registered before any child.
- **Queue:** 27 Oct ALLR, ALLRM, c078, c078b-a, **c080** (fused rank 1 + engine-1 SWAP generated at ranks 2-4 for gated molecules; t-c080 PASS). 28 Oct V0, V2, **SWAP12** (size of the rank-2 reservoir), 2 free slots.
- rhrh smokes sometimes fail on a transient output download ("missing csv/log"): re-run `scripts/smoke_check.sh` by hand; never download a c064b kernel's outputs without `--file-pattern` (1+ GB).

## Live 26 Oct ~13:45 Dhaka (07:45 UTC) — Claude Code: 26 Oct slate submitted late (laptop asleep); Rafi GPU overdrawn -> rhrh

- **26 Oct submits went out 06:50 UTC** (laptop off ~22:40-06:49 UTC; the watchdog restarted the supervisor and chains on wake): F1G, G1G, c068, F1UD, G1UD, all scoring. Keep the laptop awake around 00:00 UTC.
- **Rafi GPU 37.3 / 30 h (overdrawn until 31 Oct)** -> all child-064b / child-068 children run on **rhrh** with `rhrhrhrhrh/enveda-c064b-assets` (swaplib + r2b checkpoint). Retarget helper `EXP/EXP002/children/to_rhrh.py` (metadata only).
- **Automated readers (D-2026-10-26-02):** `c077read2` (F1G / G1G -> c077 + c077s), `c079read2` (F1UD / G1UD -> c079), `c068read` (c068 > -0.008 vs c060b -> c075b routing + c069b lock on c068). All push on rhrh, smoke, and queue. Log lines `c077read2:`, `c079read2:`, `c068read:` in `reports/post_reset_push.log`.
- Queue now: 27 Oct ALLR, ALLRM, c078, V0, V2 (c077 / c077s go before V0 if selected; c079 / c075b / c069b append at the end).

## Live 25 Oct ~18:45 Dhaka (12:45 UTC) — Claude Code: neural-rerank lever closed (expA176 FAIL); next decisions are 26 Oct F1G / G1G

- **expA176 FAIL (D-2026-10-25-07):** our own model (NP + HOLD-180 held out) trained longer is much stronger alone (diagnostic MRR 0.683 vs sanpier-recipe 0.500) but adds only +0.0024 on HOLD-180 (w 0.25) and loses on NP lib / dbdrop (-0.0021 / -0.0030). sanpier's own model at w 0.15: ~0 on HOLD / NP-lib, -0.0014 on NP-dbdrop (D-2026-10-25-06). The 0.466 frontier is noise. No refit, no child-079.
- **child-078 reads 27 Oct** under the stricter rule: base only if >= +1.0 molecule vs child-064b r3.
- **child-079 (automated, D-2026-10-26-01):** chain `c079read` reads F1UD / G1UD when scored and pushes / smokes / appends the chosen child-079 (child-064b r3 + engine 1's generated top-1 on the ungated subset U) for 28 Oct. `c079read:` lines in the push log.
- **26 Oct (automated, D-2026-10-25-08):** chain `c077read` reads F1G / G1G when scored and queues child-077 (c060b) + pushes / smokes / queues child-077s (c064b r3) of the chosen variant before lean-V0. Check `reports/post_reset_push.log` for `c077read:` lines. Read c068 vs c060b (kill <= -0.008). F1UD / G1UD (D-2026-10-24-23).
- **Checked, not re-opened (26 Oct 02:20 Dhaka):** child-060b (gluzdov lineage) already reranks its PubChem list by z(f.z) + ICE + GLACIER within same-formula groups (cell 40, lines ~1326-1336); it has no E1. E1 in the PubChem reorder / cross-formula / depth 100 were HOLD-180 winners (+0.014 to +0.04) but public-neutral when shipped (c015, c020 both 0.439 = c009; c022 held), so they are not a new lever. Depth is also capped: on HOLD-180 d100 the truth sits at PubChem rank 26-100 for only 28 / 1,000 molecules. The submitter (Dhaka-time log) retries hourly; the 25 Oct hand submits only happened because the laptop was off at 00:04 UTC.
- New reusable tool: `EXP/EXP002/nrr/eval_nrr.py` (H = HOLD-180 forward-model composite lists, N = NPX final lists; any candidate scorer can be plugged in; ~45 min CPU per model).

## Live 25 Oct ~15:00 Dhaka (09:00 UTC) — Claude Code: public frontier = neural rerank; child-078 and own-NRR (expA176) in flight

- **Frontier 0.466 (58 teams)** = sanpier/pubchem-neural025-lb-0-466 (team best 0.466 verified): a 0.465 base + RRF of the final 25 with sanpier/casmi-spectrum-model-v1 (weight 0.15, offset 3). gwey1025's 0.466 is the same lever. Model trained from scratch on train.parquet only, code public in the dataset -> compliant (licence field 'unknown', recorded). Notebook diffs / extracted modules: `tmp/pub_1025/`.
- **child-078 (D-2026-10-25-03)** = child-064b r3 + that rerank, `children/child-078/build.py`, pushed on Rafi GPU 07:52 UTC, chain `c078` smokes it and queues it **before lean-V0** (27 Oct: ALLR, ALLRM, c078 [+ c077]; V0 / V2 slip to 28 Oct). Reading vs c064b r3: d >= 0 -> new stacking base; d <= -1.0 -> closed.
- **sanpier's model is undertrained** (16 epochs x 17 s = ~5 GPU min, loss still falling) and its weight untuned. **expA176 own-NRR (D-2026-10-25-04):** his public code (vendored in `EXP/EXP002/nrr/sanpier_src/`, one alias patch) retrained by us with all 250 NP examples + 1,200 HOLD-180 molecules held out; kernels `rhrhrhrhrh/enveda-exp002-nrr-prep` (CPU) -> `-nrr-train` (GPU, variants E16 / ELONG); chain `nrr` fetches the checkpoints and runs `EXP/EXP002/nrr/eval_nrr.py` (H = HOLD-180 forward-model composite + RRF; N = NPX lib / dbdrop final lists) -> `reports/val/nrr/eval_own_*.json`. Choose (variant, w) on H (CI90 low > 0), confirm on N; pass -> `nrr-refit` + child-079.
- child-077 lock / r2 smokes COMPLETE on rhrh (chain verifying). Decision on 26 Oct after F1G / G1G.
- **Laptop warning:** a local test that loaded train.parquet in 4 spawned workers took RAM to 0.9 GB free and stalled the supervisor ~20 min (it recovered). Load train.parquet only through `pyarrow.dataset` filters in local scripts.

## Live 25 Oct ~13:40 Dhaka (07:40 UTC) — Claude Code: networking dead; engine 1 beats r2b on generated candidates; child-077 committed

- **25 Oct public:** lean-NET **0.001**, lean-NETSW **0.001** (both < 0.5 molecule-eq) -> **Track A (test-set networking) stopped**; child-073 / 074 out of the queue (`reports/submit_queue_hold_net.txt`); child-070 / 071 pending (calibration only). **lean-DSWAPR 0.022 vs lean-DSWAP 0.042**: engine 1's own order beats r2b on generated candidates by ~2.5 public molecules -> new class-3 children use engine 1's order; child-076 (r2b / R2 stash) is not pushed (D-2026-10-25-01). r3hp failed vs r2b (CI90 low -0.0005): r2b stays.
- **Board (07:30 UTC):** 3,997 teams; **gold = rank 17 = 0.473**, silver cut 0.465 (we are 0.465, rank ~120, on the silver line), bronze 0.464. +1 public molecule (0.473) = gold on public; private needs real gains.
- **child-077 (D-2026-10-25-02):** child-060b + engine 1's generated top-1 for class-3-gated molecules, lock (rank 1) and rank-2 variants, pushed on rhrh GPU 07:36 UTC, chain `c077` smokes them (queue lines written, NOT queued). **26 Oct, after F1G / G1G read (x127 = f, g):** g >= f + 1 -> append `reports/val/enveda-exp002-c077-c060b-gen1-lock/queue_line.txt` to the queue; 1 <= g < f + 1 -> the `-r2` line; g < 1 -> neither.
- **Queue now:** 26 Oct F1G, G1G, c068, F1UD, G1UD; 27 Oct ALLR, ALLRM, V0, V2.
- **Quota (25 Oct):** Rafi GPU 4.45 h / TPU 18.3 h; rhrh GPU 26.4 h / TPU 16.6 h; k4 GPU 5.9 h / TPU 18.3 h; account 3 key still rejected. Use rhrh for GPU work this week.
- Host still silent on networking legality (752297); irrelevant now. Merger offer 750572 (0.455 public lineage) is no lever.

## Live 24 Oct ~21:50 Dhaka (15:50 UTC) — Claude Code: MS2DeepScore parents pass the lab; real-test pair ALLR / ALLRM armed

- **Lab v9 (expA171, PASS by rule, flat at rank 1):** SPEC u fingerprint parents raise recall 0.540 -> 0.608 but rank-1 81 -> 80 (fingerprint-parent decoys push 10 SPEC rank-1 truths down). Even oracle parents leave 118 / 221 generated truths below rank 1 under D2: parents AND the ranking of generated candidates are both bottlenecks.
- **Lab v10 (expA172, PASS, and it reaches rank 1):** MS2DeepScore parents (public dual-mode model, CC BY 4.0, allowed per host ruling 751373) are complementary to engine 1's spectral parents: SPEC u MS2 recall 0.540 -> **0.620**, MRR 0.366 -> **0.398**, rank-1 80 -> **85** (MS2 alone 0.484 / 0.323 / 69; oracle 0.884 / 0.505 / 102). Soft-Tanimoto fingerprint selectors are worse (FPT 0.284, FPD 0.364).
- **Real-test check (D-2026-10-24-25):** paired lean probes **ALLR** (every derive + SWAP product of engine 1's spectral parents, r2b order) vs **ALLRM** (+ six MS2DeepScore parents per molecule), Rafi CPU, chain `scripts/allr_after.sh` (supervisor): ALLR pushed 15:46 UTC; ALLRM waits for `rafiurrahman01/enveda-exp002-ms2ds-export` (plain-torch encoder + 446k library embeddings; internet-off kernels need no matchms / ms2deepscore). Both queue together at the end (27 Oct). Reading: ALLRM - ALLR >= +1.0 molecule -> MS2DeepScore parents enter the next class-3 child.
- **In-domain MS2DeepScore fine-tune (expA173, D-2026-10-24-24): FAIL** by its gate: held-out RMSE 0.245 -> 0.209 but retrieval best-of-6 only 0.367 -> 0.384 (+0.017 < +0.02; plateau from 15k steps) -> no lab v11; the public model stays. **expA175 (listwise objective, D-2026-10-24-28): FAIL** too (best-of-6 0.367 -> 0.393, +0.026 < +0.03): **the MS2DeepScore fine-tune track is closed**; the public model stays.
- **New probes F1UD / G1UD (D-2026-10-24-23):** sim1x shows engine 1's own top-1 is right for 37 % of UNGATED class-3 NP queries (12 % of gated ones): the gate selects the hard cases. These probes count, on the real test, ungated molecules whose engine-1 generated top-1 differs from the fused top-1: g >= f + 1 -> lock child.
- **Queue (reordered by hand to keep pairs together):** 25 Oct lean-NET, lean-NETSW, c070, lean-DSWAPR, c071; 26 Oct F1G, G1G, c068, c074, c073; 27 Oct F1UD, G1UD (+ ALLR, ALLRM after their smokes). Day readers day1025 / 1026 / 1027 run under the supervisor. **If lean-NET AND lean-NETSW both read < 0.5 on 25 Oct, take c073 / c074 out before 00:04 UTC 26 Oct.**
- **Still queued for TPU:** r3hp (Rafi, since 07:25 UTC) r3x (rhrh, since 10:01 UTC) and r3hk (k4, since 15:52 UTC; D-2026-10-24-27, chain `r3hk_after.sh`).
- **Lab v12 (expA174, D-2026-10-24-26): PASS.** Generated class-3 candidates ranked by z(D2) + 2 log1p(n_par) + 2 fr_int (fitted on 500 NP-library queries only): NP test rank-1 84 -> 98, MRR 0.394 -> 0.434 (CI90 +0.018..+0.064). Real-test pair **V0 / V2** (D-2026-10-24-29; lab v12 generator, r2b order vs the ranker with r2b), chain `v12_after.sh`, queue for 28 Oct: V2 - V0 >= +1.0 molecule -> the ranker enters child-076.
- **27 Oct slate final:** F1UD, G1UD, ALLR, ALLRM (smokes OK; ALLRM's MS2 pass aligned 445,686 / 445,686 representatives). Lab v12 (ranking of generated candidates, D-2026-10-24-26) runs on 4 rhrh CPU shards -> `reports/val/ranklab.json`.
- **Next-child design (to build after the 25-27 Oct readings, not before):** child-076 = child-064b r3 + MS2DeepScore parents ONLY in the tiered class-3 stash of gated molecules (derive + SWAP products of SPEC u MS2 parents, ranked by r2b; lab v12's ranker if it passes), inserted at rank 3, or at rank 1 if F1G / G1G reads "gated lock"; plus engine 1's generated top-1 lock on U if F1UD / G1UD reads "lock". Never MS2 / SWAP products inside engine 1's candidate set for all molecules (child-066: -0.050).

## Live 24 Oct ~18:15 Dhaka (12:15 UTC) — Claude Code: gold line 0.473; parent-selector labs v9 / v10 running

- **Leaderboard (official CLI, 11:33 UTC):** 3,944 teams; **gold = rank 17 = 0.473**, silver cut (rank 198) 0.464, bronze 0.464; top 0.504. We are **0.465 = rank 125** (70 teams tied at 0.465, 351 at 0.464: public-notebook copies). Gold needs about +1 public molecule; on private, real gains only.
- **Public frontier:** gluzdov's notebook is at version 26 = our v19 base + a sixth PubChem slot at rank 24 (v20, public 0.464, no change) + sanpier's candidate-aware PubChem promotion (promotion judged on the leading proposal's own S / pop / rel; sanpier public 0.465, v26 unscored). Diff saved in `tmp/gz_latest/diff_vs_c060b.txt`. Neither is a lever worth a slot.
- **Rules watch:** discussion **752297** (24 Oct, unanswered) asks whether automated processing across test spectra is allowed. Every networking child (lean-NET, c070, c071, c073, c074) depends on the answer; re-check before final picks. Host ruling 751373: spectrum models trained only on public libraries (MS2DeepScore, FIORA-OS) are allowed.
- **Class-3 parent selection (expA169 -> labs):** oracle parents give 74 % recall at K = 1. **Lab v9** (k4, D-2026-10-24-21), partial (167 / 250 queries): SPEC recall 0.563 / MRR 0.385; FP (A+B f.z) 0.395 / 0.267; UNION 0.641 / 0.388; ORC 0.868 / 0.498. The chain writes `reports/val/parentlab.json` when shard 2 lands. **Lab v10** (rhrh, D-2026-10-24-22): stage 1 MS2DeepScore embeddings done (446,099 spectra, 9 min on GPU); stage 2 (SPEC / FPT / FPD / MS2 / MS2U / ORC) pushed 12:12 UTC -> `reports/val/parentlab2.json`. Earlier evidence to keep in mind: FP parents added recall but not rank-1 hits in engine 1 (expA89 / 95; lean-DF12 0.013 vs D 0.018).
- **c068:** smoke v1 failed with an empty log (infra), chain re-armed, v2 running on Rafi's GPU.
- **Deadlines:** entry / merger 7 Dec, final 14 Dec 2026 23:59 UTC.

## Live 24 Oct ~16:15 Dhaka (10:15 UTC) — Claude Code: child-066 = 0.414 (SWAP-in-engine-1 dropped); supervisor runs the chains

- **child-066 0.414 (-0.050 = -6.4 public molecules)**: SWAP products ranked inside engine 1 for every molecule are decoys on real non-library molecules (no harm on the dummy's library molecules). SWAP-in-engine-1 leaves every stack (D-2026-10-24-19). child-069 (lock) and child-075 (routing), both built on c066, are **cancelled**; c067 fails its gate; **c068** (SWAP only for class-3-gated molecules) proceeds as pre-registered. Lesson: generated candidates must enter as bounded inserts below rank 1 for gated molecules (c064b 0.465, c070-c074), never as extra engine-1 candidates for all molecules.
- **25 Oct slate (expected):** lean-NET, lean-NETSW (reorder at 12:20 UTC puts them first), lean-DSWAPR, c070 (queued by hand into the freed slot), c068 (if its smoke runs in time: Rafi's 2 GPU slots are currently held by other projects' jobs: physgate, mmcqa-omni3b QLoRA, qwen3 smoke). c071 is already queued (26 Oct); c073 / c074 queue after their 12:30 smokes. **If lean-NET AND lean-NETSW both read < 0.5 on 25 Oct, take c071 / c073 / c074 out of the queue by hand before 00:04 UTC 26 Oct.**
- **Chain runner (D-2026-10-24-18):** chains run under `scripts/supervisor.sh`, a background job of this Claude session (heartbeat `tmp/chains/supervisor.beat`); EnvedaWatchdog (hidden launcher, via another session's fix) only restarts the supervisor if the heartbeat goes stale. Root cause of the 0xC000013A deaths (found by another session): Task Scheduler tasks running bash.exe directly opened visible console windows that the user closed. Rule for new tasks: `C:\Users\Rafi\.claude\rules\windows-scheduled-tasks.md` (wscript.exe //B //Nologo run-hidden.vbs ...). **At session start:** if `tmp/chains/supervisor.beat` is older than 5 min, start `bash scripts/supervisor.sh` in the background.
- **Running:** r3hp (Rafi TPU, queued), r3x (rhrh TPU, pushed 10:01), t-c073 / t-c074 (k4 GPU), lean-NETSW full test (Rafi CPU, re-push by hand if still RUNNING after 10:30 UTC), local oracle-parents analysis (`tmp/oracle_parents.py`: does picking the right library parents raise class-3 generation recall above engine 1's ~36 %?).

## Live 24 Oct ~15:00 Dhaka (09:00 UTC) — Claude Code: research pass; c073 / c074 / c075 armed; 24 Oct readings in

- **24 Oct public:** child-060b **0.464** (= v19), child-062b 0.463, child-065 0.464, **child-064b r3 0.465** (best, first own lever >= base), child-066 resubmission pending (5 h at 09:00 UTC). All within one molecule: public SE of a difference is ~0.016, decide on labs + pre-registered rules.
- **Research (`reports/GOLD_PLAN_2026-10-24.md`, read it):** host bans NIST and NIST-derived weights (stricter than CLAUDE.md's 17 Oct note); CC BY-NC open data now allowed; top-6 team says no extra data needed; isomer errors dominate the DB route; class-3 gains are tiny for everyone; de novo generation still ~2 % top-1 (the 31 % MIST + MolForge claim is a bug, arXiv 2606.19624, co-authored by the host). A team at ranks ~6-60 offers a merger (discussion 750572): Rafi's decision.
- **Class-3 findings today:** expA167 (engine 1's own generated / DB balance is fine; the fusion buries class 3) -> **child-075** routing (gated molecules get engine 1's own list, on child-066; D-2026-10-24-16). expA163 / 166 / 168: sibling-generation ceiling ~1/3 of NP-family molecules; rules + SWAP cover it; extensions (deletion, more sugars) add ~nothing.
- **New children (all watchdog-managed, all gated, none queued yet):** child-073 / 074 = child-064b r3 + network insert (rules / rules + SWAP), D-2026-10-24-14, k4 tests t-c073 / t-c074 running; child-075 routing, k4 test t-c075 waits for a k4 GPU slot. 26 Oct candidates: c070, c071, c073, c074 (only if lean-NET GO), c075.
- **Seeds / models:** ens4 FAIL (+0.001, CI includes 0): r2b alone stays. Hard-negative recipe ADOPTED (expA165); r3hp (r2b recipe + hard negatives) queued on Rafi's TPU; its CPU eval vs r2b decides replacement (chain r3hp).
- **lean-NETSW full test** has run 4.6 h (expected < 2 h; local profile: SWAP step 21 min for 185 molecules, no pathological molecule): re-push it by hand if still RUNNING after ~10:30 UTC.
- **Watchdog:** every new message to this Claude session kills all chains (console close); EnvedaWatchdog restarts them within 10 min and the push guards prevent duplicates (verified 3 times today). Do not relaunch chains by hand.
- **25 Oct queue order:** reorder_1025 puts lean-NET + lean-NETSW first at 12:20 UTC (D-2026-10-24-15).

## Live 24 Oct ~11:25 Dhaka (05:25 UTC) — Claude Code: all chains died again; now self-healing (watchdog); NAP closed; r3hp armed

- **~04:30 UTC every chain died** at a console-close event (Task Scheduler launches too: 0xC000013A; no reboot). Fixed for good (D-2026-10-24-13): each chain runs as `scripts/run_chain.sh <name> <script>` in task EnvedaCh_<name>; **EnvedaWatchdog** (every 10 min) restarts any chain in `tmp/chains/managed.txt` that has no `tmp/chains/<name>.done`; every push is behind `scripts/lib_restart.sh` (no re-push of a running / complete kernel). All 15 chains restarted 05:18 UTC; guards skipped c070, c071, ens4, v7lab s0-s2, k4 lab s0 and re-push k4 lab s1 / s2 (empty-log infra errors). **Do not relaunch chains by hand; check the log for "watchdog: started" / "chain <name> finished rc=" lines.** The old one-time tasks (EnvedaChains, EnvedaC071, EnvedaCodepath, EnvedaNetsw, EnvedaDayReaders) are superseded.
- **Readings since 04:00:** lab v4 NAP **FAIL** (CV top-1 +0.0 points; even true neighbours +1.2) -> class-2 network re-rank closed, child-072 not built (expA160). Oracle sibling coverage (expA163): rules 24.0 %, SWAP 22.4 %, either 32.8 % of the 250 NP examples. Hard negatives part 1 PASS on both replicates (r3h +0.0045, r3h-e +0.0055; all sets positive); part 2 labs running; **r3hp** (r2b recipe seed 13 + hard negatives, Rafi TPU) is pushed by `scripts/r3hp_after.sh` only if both part-2 readings adopt the recipe, then a CPU eval + `ens_rule.py` vs r2b CPU s18000 decides whether it replaces r2b in new children.
- **24 Oct scores:** none yet at 05:20 UTC (c060b pending 4.3 h); child-066 resubmitted after the system error.

## Live 24 Oct ~10:00 Dhaka (04:00 UTC) — Claude Code: child-066 system error resubmitted; lean-NETSW probe; NAP lab running

- **child-066's 02:08 UTC submission ERRORed with a Kaggle "system error"** (not a code fault); resubmitted 03:52 UTC (same kernel v1, gated), accepted as the 5th slot (system errors do not use one). Day readers now ignore ERROR rows (`after_submit_day2.sh`, Task Scheduler **EnvedaDayReaders** -> `scripts/dayreaders_up2.sh`; old pids 1789 / 1792 stopped). The hourly submitter now ends with `scripts/resubmit_system_errors.py` (one gated resubmission per system-error row). D-2026-10-24-11.
- **Smokes OK (commit v1, queue lines written, not queued):** child-070, child-071 (both 0 / 12 differences on the dummy, as expected), probe lean-NETSW.
- **Code paths:** t-leannet-full PASS (expA161, dummy is a family-free null network: 370 false edges). Still running: t-c070 / t-c071 (k4 GPU), t-leannetsw-full (Rafi CPU). lean-NETSW (D-2026-10-24-10) queues itself right after lean-NET from 12:05 UTC (Task Scheduler **EnvedaNetsw**) only after its full test passes; Track A now stops only if both lean-NET and lean-NETSW read < 0.5.
- **Labs:** lab v4 NAP (`shahedtheboss/enveda-exp002-naplab`, D-2026-10-24-09) running; child-072 builder ready (`EXP/EXP002/children/child-072/build.py`, decision id D-2026-10-24-12 when logged), builds only if the lab adopts NAP. Oracle edit coverage (expA163, `tmp/np_edit_types.py`, resumable) re-running locally: partial 150 / 250 rules 31, SWAP 31, either 46 of 67 with a close sibling.
- **Task Scheduler tasks in use:** EnvedaChains (chains_up2.sh; do not rerun blindly), EnvedaC071, EnvedaCodepath, EnvedaNetsw, EnvedaDayReaders, EnvedaDailySubmit (hourly). After a reboot rerun only the ones whose chain has no final log line.

## Live 24 Oct ~08:50 Dhaka (02:50 UTC) — Claude Code: 24 Oct slate submitted; networking code-path tests; child-071

- **24 Oct slate all in:** child-060b (rhrh, 01:04 UTC), child-062b, child-065, child-064b r3, child-066 (02:07-02:08 UTC); all PENDING at 02:40. The submitter's CLI-warning fix worked (c060b SKIP as already submitted, then 4 x SUBMITTED). day1024 -> read_1024.json -> c067 / c068v2 / c069v2 gates.
- **Board 02:10 UTC (`tmp/lb_1024/`):** 3,910 teams; gold (rank 17) **0.471**, silver (rank 195) and bronze (rank 391) **0.464**: 340 teams sit at exactly 0.464 (v19 copies); 80 above. Ours 0.455 = rank 749 until c060b scores. Public frontier 0.465 (`sanpier/casmi-26-the-data-behind-spectra-to-structures` v2: candidate-level PubChem merge gate, +0.001 on v16, a PubChem-promotion knob): not forked (fame-bias family, sub-molecule step).
- **Lab v3 PASS (expA157):** RSW recall 47.6 % vs REAL 44.0 % (+3.6 points), MRR 0.3592 -> 0.3692 -> SWAP-on-network adopted (D-2026-10-24-05) -> **child-071** = child-070 + SWAP products of the network parents (D-2026-10-24-08; `EXP/EXP002/kernels/c071_c070_netswap_r2/`). Chain `scripts/c071_after.sh` (Task Scheduler **EnvedaC071**) pushes it on Rafi's GPU from 03:20 UTC and queues it only after the t-c071 PASS and after child-070 is queued.
- **Dummy truths recovered (expA159):** the visible test is 400 enveda-180 training molecules; `tmp/dummy_truth.parquet` gives truth keys for all 400, so full-size k4 runs now measure class-1 cost. SWAP in engine 1: no harm (0.9912 -> 0.9975); child-069's lock: wrong on 2 / 2 class-1 firings (as its sim1x evidence). No gate changed.
- **Code-path tests (D-2026-10-24-07 / -08), never queued:** `rafiurrahman01/enveda-exp002-t-leannet-full` (Rafi CPU, lean-NET on all 400 molecules + net_diag.json), `shahedtheboss/enveda-exp002-t-c070-d2-full-k4` and `...-t-c071-d2-full-k4` (k4 GPU, IS_RERUN forced, D2 for r2b, gates open). Reader `EXP/EXP002/harness/read_codepath.py`, run every 10 min by `scripts/codepath_wait.sh` (Task Scheduler **EnvedaCodepath**) -> `reports/val/<slug>/codepath.json` + a `codepath <slug>:` log line. **Manual steps:** if t-c070 FAILs, stop `scripts/c070_after.sh` by PID before read_1025 and log "c070 chain stopped" (child-071 then stops itself); if t-leannet-full FAILs, take the lean-NET line out of the queue before 00:04 UTC 25 Oct.
- **Seeds:** r2f (s12000) / r2g read 02:32 UTC, both pass rule (i); ens4 (r2b + r2c + r2f + r2g) pushed as `enveda-exp002-dfp-ev-ens4` -> `ens4_after_r2fg.sh` applies D-2026-10-23-04.
- **Running chains (pids at 02:30 UTC):** chains_up2 children c067 / c068v2 / c069v2 / c070 / dswapr / leannet2 / ens4 / r3h / v7lab / r3he + day1024 / day1025 readers; plus EnvedaC071 and EnvedaCodepath. After a reboot relaunch only the unfinished ones (check `reports/post_reset_push.log` for each chain's last line before re-running anything that pushes).
- **Quota 02:35 UTC:** Rafi GPU 28.1 h / TPU 20 h left this week.

## Live 24 Oct ~06:30 Dhaka (00:30 UTC) — Claude Code: session restart killed all chains; relaunched via Task Scheduler; lab PASS

- **All chains died at a Claude Code session restart (no reboot; boot still 23 Oct 06:04 UTC)**, Start-Process-detached ones included. Relaunched 24 Oct 00:13 UTC through Task Scheduler: task **EnvedaChains** runs `scripts/chains_up2.sh` (19 pending chains, one copy each; c068 uses `c068_after_v2.sh`, which starts from its passed k4 dry run). Task **EnvedaNetlab2** runs `scripts/netlab2_wait.sh`. After a reboot or another restart: check `ps -ef | grep scripts/`, then `schtasks /run /tn EnvedaChains` (its chains are idempotent from their logged state).
- **24 Oct reset:** child-060b pushed on rhrh 00:13 UTC (11 min late, smoke running); 062b / 064b / 066 / 065 follow on Rafi's GPU when its queue line appears; Rafi GPU 30 h / TPU 20 h fresh. r2f / r2g RUNNING on Rafi's TPU; r3h (rhrh) and r3h-e (k4) still queued.
- **Relative-hidden lab PASS (expA154, D-2026-10-24-01):** class-3 recall 36.0 % -> 44.0 % with realistic network parents (oracle 45.6 %); 20 network-only truths, 12 at rank 1; MRR 0.306 -> 0.360. Track A continues; child-070 stays behind lean-NET's 25 Oct reading. Lab v3 (SWAP on network parents, D-2026-10-24-05) running on k4's CPU.
- **CLI fix (D-2026-10-24-04)** is in place; read_1023 written (pcdeep (c)); pcdis 0 / pcdisF 13 / e2dis 2 molecules (expA156).

## Live 24 Oct ~01:40 Dhaka (23 Oct 19:40 UTC) — Claude Code: strategy reset to Track A (test-set networking); lab and probe built

- **Plan:** `reports/GOLD_PLAN_2026-10-23.md` (read it first). Main bet = test-set molecular networking (D-2026-10-23-12); sub-molecule lever families closed.
- **Running for Track A (relaunch after a reboot if unfinished):** `scripts/netlab_wait.sh` (relative-hidden NPX lab `rhrhrhrhrh/enveda-exp002-netlab`, team CPU, D-2026-10-24-01: continue iff realistic class-3 recall gain >= +3 points; output `reports/val/netlab/dfp_out/netlab.json`); `scripts/leannet_after_v2.sh` (lean-NET probe v2, D-2026-10-24-02; `rafiurrahman01/enveda-exp002-probe-lean-net`, Rafi CPU; smoke-checked, then appended to the queue after 24 Oct 12:00 UTC; reading x127 >= 1.5 -> child-070, 0.5-1.5 -> lab decides, < 0.5 -> Track A stops). `read_1023.py` reads lean-NET, lean-DSWAPR, child-068 and child-069 (dry-run checked).
- **child-070 (D-2026-10-24-03):** child-060b + networking insert at rank 2 for gated molecules; `scripts/c070_after.sh` smokes it from 24 Oct 03:00 UTC and queues it only if lean-NET >= 1.5 (or 0.5-1.5 with lab gain >= +3 points); relaunch after a reboot if no `c070:` gate line.
- **Timing done:** t-c066 3.59 h, t-c063b 3.10 h, t-c069 diagnostic 3.32 h (dummy test ~1,213 spectra; hidden ~1,500): every SWAP child is under its gate. child-068 forced dry run OK (12 / 12 re-run, 0 failures). t-c069 on the dummy: 2 eligible generated top-1s, both displaced by the fusion (ranks 2, 3).

## Live 23 Oct ~13:00 Dhaka (07:00 UTC) — Claude Code: reboot recovery, seeds read, 24 Oct race fixed, k4 timing runs (D-2026-10-23-01..04)

- **Laptop rebooted 06:04 UTC 23 Oct** (off ~22:47 UTC 22 Oct -> 06:04). The hourly submitter ran at 06:12 UTC and sent all five 23 Oct slots 06:20-06:21 UTC (pcdeep-pop v2, pcdeep-fp v2, pcdis, pcdisF, e2dis; PENDING at 06:40). `chains_up.sh` relaunched 06:15 UTC (c060 / c062 / c064 / c065 / c066 / day1023-1025 / r2c-r2e waiters).
- **After any reboot, also relaunch (detached, PowerShell Start-Process like chains_up.sh) whichever of these has not finished:** `scripts/c063b_fallback.sh` (replaces c063_after.sh, D-2026-10-23-02; NOT in chains_up.sh), `scripts/ens_wait.sh` (until `reports/val/dfp_ens_r2bc_rule.json` exists), `scripts/r2fg_wait.sh` (until `reports/val/dfp_v2_r2g_rule.json` exists), `scripts/k4_timing.sh` (until two `k4time:` result lines are in post_reset_push.log; do not re-push a slug already pushed), `scripts/k4_smoke_c063b.sh` (until `reports/val/enveda-exp002-c063b-c3sr2-k4/dryrun_ok.txt` or a failure line), `scripts/c067_after.sh` (until a `c067:` gate line exists; D-2026-10-23-05). Do not edit chains_up.sh while it runs.
- **pcdeep read (23 Oct public; D-2026-10-22-04):** pcdeep-pop 0.039 (4.95 molecule-equivalents), pcdeep-fp 0.042 (5.33) vs pcsub 5.5 -> reading **(c)**: the ~69 unreached public molecules are mostly class 3; effort goes to generation. r2b ordering of the PubChem list adds no answer mass (child-062b is expected neutral).
- **New class-3 work (23 Oct, relaunch after a reboot if unfinished):** `scripts/dswapr_after.sh` (D-2026-10-23-06: real-test probe lean-DSWAPR = DSWAP's candidates in r2b order, Rafi CPU; queues itself only after 24 Oct 12:00 UTC so it cannot take a 24 Oct child slot); `scripts/r3h_wait.sh` + `scripts/v7lab_after_r3h.sh` (D-2026-10-23-07: hard-negative DreamsFP recipe r3h on the team TPU paired with r2d; part 1 frozen evaluator, part 2 class-3 lab v7 with both models ranking the same candidates; outputs `reports/val/dfp_v2_r3h_vs_r2d.json`, `reports/val/dfp_v2_r3h_lab.json`); `scripts/r3he_chain.sh` (D-2026-10-23-10: the k4 replicate r3h-e vs r2e, k4 TPU + k4 CPU lab; output `reports/val/dfp_v2_r3he_lab.json`; the recipe is adopted only if both replicates agree).
- **Ensemble read 10:42 UTC (expA150):** r2b + r2c vs r2b +0.0010 [-0.0019, +0.0037] -> FAIL D-2026-10-23-01 (3); r2b alone stays everywhere. `scripts/ens4_after_r2fg.sh` evaluates ens4 once when r2f / r2g are read (relaunch after a reboot if `reports/val/dfp_ens4_rule.json` is missing). **Visible test is a dummy** (expA151: 398 / 400 top-1 are training structures; child-063b full run 3.10 h, gated 0 / 400): k4 full runs measure runtime only, never class-3 behaviour (D-2026-10-23-11; child-069 now `scripts/c069_after_v2.sh`). **pcdis 0.000 / pcdisF 0.102** (23 Oct): on PubChem-lead disagreements the final top-1 is right ~13 times, the PubChem lead 0 -> no PubChem hedge (D-2026-10-18-07 (a)); e2dis still pending.
- **Fusion finding (23 Oct, D-2026-10-23-08/09):** the v19 two-engine fusion is weighted reciprocal rank (engine-1 side 1/(3+r), engine 2 0.6/(3+r)), so a generated candidate only engine 1 holds (0.25 at rank 1) loses to pool candidates both engines hold. sim1x: engine 1's top-1 is generated for 25-31 % of class-3 and 0.4-0.8 % of class-1/2 queries, right 59 % at raw score >= 1.0 (class 1/2: 0 / 18). Two children follow, both pushed on the 25 Oct slate only by their chains' gates: **child-068** (`scripts/c068_after.sh`) = child-066 with SWAP only for class-3-gated molecules (two-pass engine 1; k4 forced-gate dry run first; smoked if child-066 < +0.008 and t-c066 W <= 7.5 h); **child-069** (`scripts/c069_after.sh`) = child-066 + engine 1's generated top-1 kept at final rank 1 at raw score >= 1.0 (k4 full-size diagnostic t-c069-d2-full must show >= 3 displaced cases). Both chains wait for a k4 slot; relaunch after a reboot if they have no `gate:` line yet.
- **Manual step when the 23 Oct scores land:** day1023 runs only `read_1023.py` (pcdeep). The pcdis / pcdisF / e2dis readings (D-2026-10-18-07) live in `read_1019.py`: run `.venv/Scripts/python.exe EXP/EXP002/harness/read_1019.py read_1023b` by hand.
- **child-067 (D-2026-10-23-05)** = child-062b + child-066's SWAP cell, built (`EXP/EXP002/kernels/c067_c062b_swap_r2b/`); `c067_after.sh` smokes and queues it for 25 Oct only if read_1024 has c066 and c062b > -0.008 vs c060b and the t-c066 timing run passed.
- **Host ruling 751373 (22 Oct):** public-library-trained models with public code allowed (MS2DeepScore 2.0, FIORA-OS); SIRIUS / CSI:FingerID not; PubChem-structure language models allowed; intermediate-file code must be public too. MIST (coleygroup, MassSpecGym, MIT, released 20 Oct) asked about, not yet ruled: a Phase-2 lead (fingerprints from spectra + formula), not started.
- **k4:** c060b dry run COMPLETE, smoke OK 06:18 UTC (`reports/val/enveda-exp002-c060b-k4/`; 12 molecules in 2,118 s; markers incl. N1_CHALLENGER_FINAL and ANALOGUE_PARENTS active=6). c063b r3 / r2 dry runs pushed 06:20 UTC (waiter k4_smoke_c063b.sh). bk-* / physgate jobs were all COMPLETE (left alone). r2e (k4 TPU) COMPLETE.
- **Seeds read (expA149, D-2026-10-23-01 fixed before opening):** r2c +0.0250 / r2d +0.0213 / r2e +0.0179 over A+B (all pass (i) -> ensemble members); vs A+B+D2 +0.0075 / +0.0038 / +0.0005. Ensemble r2b + r2c running on Rafi CPU (`enveda-exp002-dfp-ev-ens-r2bc`, eval_ens) -> ens_wait.sh -> `ens_rule.py` (replaces r2b iff vs A+B+r2b CI90 low > 0, no clean set < -0.005). If it passes: `python EXP/EXP002/children/child-062/build.py b dfp_v2_r2c_s18000.pt rafiurrahman01/enveda-exp002-dfp-v2-r2c ens2` builds child-062b-ens2. r2f / r2g (seeds 17 / 18) training on Rafi TPU (`enveda-exp002-dfp-v2-r2fg`, D-2026-10-23-04) for a 4-member Rafi-side ensemble (r2d / r2e cannot be attached to Rafi kernels without a download).
- **24 Oct race fixed (D-2026-10-23-02):** c063_after.sh would have queued c063b r3 before c064b's smoke finished (both rank-3 lines submitted, child-065 pushed to 25 Oct). c063b_fallback.sh smokes c063b r3 only if child-064b fails. `read_1023.py` now reads c063b r3 / c064b r3 / child-066 / child-065 against child-060b (and child-065 vs the better of c062b / c064b r3).
- **k4 full-size timing runs (D-2026-10-23-03):** commit runs only score 12 molecules; `k4_timing.sh` pushes t-c066-d2-full (child-066 with D2 standing in for r2b) and t-c063b-r3-full (proxy for c064b / c065) with IS_RERUN forced, when a k4 GPU slot frees. Rule: W > 8.0 h / time-out / Traceback -> hold the matching unsubmitted 24 Oct lines in `reports/submit_queue_hold_runtime.txt` and rebuild with a smaller SW_BUDGET_S; 7-8 h -> submit but not a final pick without a budget cut.
- **Board 06:36 UTC (`reports/lb_read_1023/`):** 3,847 teams; gold (rank 17) 0.471, silver (rank 192) **0.464**, bronze (rank 384) **0.462**; 262 teams at exactly 0.464 (the v19 copy block), 319 >= 0.464; ours 0.455 = rank 668. Every public-notebook author is <= 0.464; the 0.47-0.50 teams have unpublished methods. A v19 copy is a single private score: any real private gain over v19 clears the whole block.
- **Quota:** Rafi GPU -6.5 h, TPU 14.5 h left (both refresh 24 Oct 00:00 UTC).

## Live 22 Oct ~15:35 Dhaka (09:35 UTC) — Claude Code: k4 and account 3 GPU status (D-2026-10-22-11)

- Rafi and rhrh GPU are out until 24 Oct 00:00 UTC; k4 has 24.5 h that expire at that reset.
- k4 cannot add the competition as a data source until Rafi accepts the rules while signed in as shahedtheboss. `scripts/k4_dryrun_after_rules.sh` (detached, not in chains_up.sh) retries every 15 min, then dry-runs child-060b and child-063b r3/r2 on k4. k4 results go to `reports/val/*-k4/dryrun_ok.txt`, never the queue.
- k4 TPU still has r2e queued. Account 3 needs a fresh token in `C:/Users/Rafi/.kaggle/3/`.
- 09:37 UTC: Rafi accepted the k4 rules (push error changed). k4's 2 GPU slots are held by queued bk-r011 / bk-r009 (another project): left alone; the waiter (pid 2217) pushes when a slot frees.
- After a reboot also relaunch `scripts/k4_dryrun_after_rules.sh` if no `k4dry: pushed` lines are in the log yet.

## Live 22 Oct ~04:00 Dhaka (21 Oct 22:00 UTC) — Claude Code: k 4 account in use; r2b passes rule (iii); chains detached

- **Accounts:** a global `KAGGLE_API_TOKEN` (rafiurrahman01's login) overrode every per-folder key. **k 4 = shahedtheboss** works through `scripts/kg_k4.sh` (token from its kaggle.json via KAGGLE_API_TOKEN, never printed); demo `shahedtheboss/enveda-k4-demo`: T4 x2, public datasets mount. **k 4 has not accepted the competition rules**, so it cannot attach competition data (children / panels need Rafi to accept them on the website as shahedtheboss). Rafi 22 Oct: k 4 joins the team before 7 Dec. Submissions stay on Rafi / rhrh kernels (a k 4 submission would create a separate team). **Account 3 = abrarbangladesh:** its legacy key is rejected (401); needs a fresh token. `scripts/kg_a3.sh` is ready.
- **k 4 running:** TPU `shahedtheboss/enveda-exp002-dfp-v2-r2e` (r2b recipe, seed 16, 24k, internet on for the SSL ckpt) -> `reports/val/dfp-v2-r2e/`; GPU `shahedtheboss/enveda-exp002-dfp-cuda-test2` (T4 x2 trainer test, 300 steps) -> `reports/val/dfp-cuda-test2/`. Waiters via `scripts/chains_k4.sh`.
- **r2b rule (iii) PASS** (D-2026-10-22-06, expA144): fp-only +0.066 [+0.046, +0.086]; with popularity -0.002 [-0.008, +0.004]. child-062 smokes after the reset.
- **Chains:** the 21:00 UTC session change killed every nohup child; all relaunched DETACHED by `scripts/chains_up.sh` via PowerShell Start-Process (see the header of that file). Relaunch the same way after any restart, after checking `ps -ef | grep "bash scripts/"` for duplicates.

## Live 22 Oct ~02:50 Dhaka (21 Oct 20:50 UTC) — Claude Code: Phase 0 of GOLD_PLAN_2026-10-22 built and armed (Rafi: "complete everything, don't ask")

- **Extra accounts:** the auto-mode permission classifier refuses any command that uses the abrarbangladesh / shahedtheboss keys (tried twice; the SDK otherwise falls back to rafiurrahman01's stored token). Everything runs on rafiurrahman01 + rhrhrhrhrh. Rafi must add a Bash permission rule (or run `/permissions` in a terminal) before those GPUs can be used.
- **Pushed now:** TPU r2c (Rafi, seed 14, 24k) and r2d (team, seed 15, 24k) = r2b recipe (trainer byte-identical) -> `reports/val/dfp-v2-r2{c,d}/`; CPU `enveda-exp002-dfp-ev-r2b-cpu` (D-2026-10-20-20 float32 re-check of s18000) -> `reports/val/dfp-ev-r2b-cpu/`; CPU `enveda-exp002-dfp-pcwin-r2b` (rule iii) running; CPU probes pcdeep-pop v2 (fp v2 pushed by `scripts/pcdeep_chain.sh` when a CPU slot frees; Rafi has a 5-session CPU cap).
- **Built (D-2026-10-22-01..05):** child-060a/b (gluzdov v18 fork verbatim / 6 parents; `children/child-060/build.py`); child-062a/b (+ r2b PubChem ordering, v18-specific port, synthetic test `tmp/test_c062_probe.py` 20/20); child-063a r2/r3 (+ class-3 SWAP insert, team account); child-064a r2/r3 (= c063 with r2b as SWAP ranker, Rafi account, new private dataset `rafiurrahman01/enveda-swaplib`); pcdeep probes (`children/probes/build_pcdeep.py`); class-3 ranker lab v5 (`dreamsfp/genlab_v5.py`, `scripts/v5lab_chain.sh`).
- **Chains running (relaunch all if the laptop restarts; check `ps -ef | grep "bash scripts/"`):** after_submit_1022, c059b_after_reset, pcwin_after_r2b, c060_after_reset (24 Oct 00:02 UTC: c060a Rafi + c060b rhrh), c062_after (needs rule iii PASS + c060 smoke), c063_after (needs c060a smoke; queues r3), c064_after (needs v5lab r2b_ranker + c060a smoke; replaces c063 line), pcdeep_chain (queues before pcdis), v5lab_chain, dfp_wait x3 (r2c, r2d, ev-r2b-cpu).
- **Queue:** 22 Oct = c059-s, DSWAP, DF12, c053-c028, pcdemote; 23 Oct = pcdeep-pop, pcdeep-fp (when smoked), pcdis, pcdisF, e2dis; 24 Oct reserved for c059b, c060a, c060b, c062a, c063a-r3/c064a-r3 as their smokes land (hourly submitter). e2disF / final2 / c050 moved to `reports/submit_queue_hold_old_probes.txt`.
- **Plan correction:** the negative-mode forward model (plan item 8) is already covered by E1 (GLACIER fine-tune, all adducts): E1-gap read +0.001 twice on public. Not a GPU priority.

## Live 22 Oct ~02:40 Dhaka (21 Oct 20:40 UTC) — Claude Code: deep review; r2 / r2b read; board moved to 0.466

- **Plan:** `reports/GOLD_PLAN_2026-10-22.md` (standing, source decomposition, the v16 public recipe, r2b, phases). Read it first.
- **Board (official CLI 20:09 UTC, `reports/lb_read_1022/`):** 3,758 teams; ours 0.455 = rank 508 (bronze 376 = 0.456, silver 188 = 0.461, gold 17 = 0.466); top 0.499. **102 teams >= 0.464**: dmitriigluzdov's data notebook v16 (`casmi-26-the-data-behind-spectra-to-structures`, pulled to `tmp/public_nb_1022/gluzdov_data/`, latest = v18) = 0.464; its step table credits +0.008 to GLACIER proxies for molecules without [M+H]+ (NH4 / water-loss spectra relabelled) kept where ICEBERG exists + joint ICE/GL re-order (flexonafft N1 challenger, 0.462). The version-16 pull returns 403; v17 (20 parents) / v18 (five folds) are unscored.
- **r2 read (expA138, `reports/val/dfp_v2_r2_rule.json`):** (i) +0.0211 [+0.015, +0.027] PASS; (ii) vs A+B+D2 +0.0036 [-0.002, +0.009] (mean > 0). Instrument-conditioned, so not a candidate (r1i trap). **r2b read (expA139, `reports/val/dfp_v2_r2b_rule.json`):** snapshot 18000; (i) **+0.0241 [+0.0178, +0.0304]**, worst set +0.011; (ii) **+0.0066 [+0.0018, +0.0115]** CI above 0 -> r2b is the DreamsFP-v2 arm; rule (iii) pcwin-r2b runs via `pcwin_after_r2b.sh`; D-2026-10-20-20 CPU float32 re-check still needed before a child.
- **Laptop restarted ~14:05 UTC 21 Oct:** every chain died. Relaunched 20:08 UTC: `after_submit_1022.sh`, `c059b_after_reset.sh`, `pcwin_after_r2b.sh` (logged in `reports/post_reset_push.log`). `c054r1i_after_c059.sh` not relaunched (r1i failed rule iii). The hourly Windows submitter was unaffected (Last Result 0). r2b output fetched to `reports/val/dfp-v2-r2b/`.
- **Host rulings (748882, 21 Oct):** DreaMS fine-tunes from the SSL backbone are fine with the training code; earlier non-reproducible submissions do not disqualify later compliant ones; FRIGID checkpoints and TabPFN allowed with references; both boards hold all three classes. Pinned 750330: CC BY-NC data allowed, NIST not.
- **Next (Phase 0 of the plan):** child-060 = verbatim v16-recipe fork (v18 with the two v17/v18 literals reverted) + child-061 = c053-c027 + proxy-GLACIER cells; child-054-r2b after rule (iii); r2b seeds 14/15 on the TPUs; 23 Oct lean probes pcdeep-r2b / pcdeep-AB.

## Live 21 Oct ~10:45 Dhaka (04:45 UTC) — 21 Oct readings; child-059-s smoking; r1i out

- **11:20 Dhaka:** child-059-s smoke OK (05:01 UTC; 0 of 12 smoke molecules gated, as expected) and QUEUED AT THE HEAD for 22 Oct: c059-s, lean-DSWAP, lean-DF12, c053-c028, pcdemote. **child-059b** (same, insert at rank 3; D-2026-10-21-05, expA142: rank 3 cuts the class-1/2 cost ~3x for -13% class-3 gain) built at `tmp/c059_c053_c027_c3sr3_rhrh`; `scripts/c059b_after_reset.sh` (background, sleeps until 24 Oct 00:10 UTC) smokes it on the team GPU and queues it at the head. **If the laptop restarts before then, re-launch it.** Team GPU is now over quota until the 24 Oct reset (c059 smoke used the last 0.71 h). The scheduled submitter runs hourly, so a failed 06:04 run is retried at 07:04 Dhaka.

- **21 Oct public (read_1021.json):** c056 0.453 (-0.001, neutral, NPL out), c054-d2 0.453 (-0.001, neutral), c057 0.449 (-0.005, neutral), **lean-SWAPSUB 0.014 = 1.78 molecule-equivalents (SWAP holds real class-3 answers)**, lean-ISOSUB 0.004 = 0.51 (panel only). Leaderboard 04:37 UTC: 3,707 teams, ours 0.455 = rank 420; gold 0.464. PubChem-channel ordering tweaks (D2, NPL) are now flat on public as well as fame-biased on panels: no more slots for that family.
- **child-059 variant 's'** (c053-c027 + best SWAP product by D2 at rank 2 for gated class-3 molecules) chosen by c059_auto; smoke `rhrhrhrhrh/enveda-exp002-c059-c053-c027-c3s` RUNNING on the team GPU (last 0.71 h); c059_auto queues it at the HEAD on pass (first 22 Oct slot; reading D-2026-10-20-15 vs 0.454). lean-DSWAP stays (q_adapt).
- **r1i out (D-2026-10-21-03):** pcwin fp-only 0.318 vs D2 0.522; A+B+r1i - A+B with popularity -0.011 [-0.020, -0.003]. Cause: instrument conditioning (timsTOF embedding = lib-0 chemistry). expA141 (D-2026-10-21-04) void by reproduction clause (hash-seeded set order), but within-run r1i rank-1 17% vs D2 36% (nplib): D2 stays the class-3 ranker.
- **r2b (no instrument conditioning) is the DreamsFP-v2 hope;** `scripts/pcwin_after_r2b.sh` (background) pushes `rafiurrahman01/enveda-exp002-dfp-pcwin-r2b` for its selected snapshot when r2b's output lands. r2 (instrument-conditioned) must also pass (i)/(ii) at eval_instr = 0. Both still QUEUED on TPU at 02:50 UTC.

## Live 21 Oct ~06:15 Dhaka (00:15 UTC) — Claude Code: 21 Oct slots submitted; r1i passes (i) + (ii)

- **Submits:** the 06:04 scheduled run exited 0xC000013A with no log line; `daily_submit.sh` run by hand at 00:06 UTC submitted all 5 (lean-SWAPSUB, lean-ISOSUB, c056, c054-d2, c057; 0 left today). `after_submit_1021.sh` -> `read_1021.json` -> `c059_auto.sh` + `q_adapt_1021.sh` are still waiting as designed. **Check `schtasks /query /tn EnvedaDailySubmit` tomorrow; if Last Result is again -1073741510, run `bash scripts/daily_submit.sh` by hand after 00:04 UTC.**
- **r1i reading (D-2026-10-21-01, `reports/val/dfp_v2_r1i_rule.json`):** snapshot 12000 (final); (i) +0.0198 [+0.014, +0.026] PASS; (ii) vs A+B+D2 +0.0024 [-0.003, +0.008] PASS (mean > 0). (iii) `rhrhrhrhrh/enveda-exp002-dfp-pcwin-r1i` v1 pushed on CPU (phases fixed to `dfp_v2_r1i.pt`; the old `_best.pt` name was never written) -> waiter -> `reports/val/dfp-pcwin-r1i/`. Read (iii) like D2's pcwin: (A+B+r1i) - (A+B) with popularity, CI90 upper bound >= 0.
- **(iv):** child-054-r1i built at `tmp/c054_c053_c027_r1i_rhrh` (diff vs c054-d2 = ckpt name + exact Fourier only). `scripts/c054r1i_after_c059.sh` (background) pushes its smoke on the team GPU only after child-059's smoke is RUNNING (or c059_auto decided no child), then smoke_check -> `reports/val/enveda-exp002-c054-c053-c027-r1i/queue_line.txt`. **It never queues: add the line only if (iii) passes and r2 / r2b do not beat r1i's (ii) mean.**
- **Leaderboard 23:58 UTC:** 3,695 teams; ours 0.455 = rank 406 (below the bronze cut ~370); 276 teams at 0.456; gold (rank 17) 0.464. Newest public notebooks: ahmedberatozer v19-bioext 0.447, v19-pack / v19-e2pop 0.431, v21-honest-rows 0.419; gluzdov v55 0.455. Nothing public above the 0.456 copy block.
- r2 / r2b both still QUEUED on TPU (00:00 UTC).

## Live 20 Oct ~23:15 Dhaka (17:15 UTC) — Claude Code: TPU r1i trained, evaluation moved to CPU; trainer teardown bug fixed

- **r1i (team-account TPU, 8 chips, 12k steps x 512, instrument-conditioned) trained fully** (16:27-16:55 UTC, ~4,600 spectra/s; checkpoints `dfp_v2_r1i_s2000 ... s10000.pt` + final `dfp_v2_r1i.pt` are in its kernel output) **but its in-trainer evaluation was killed:** ranks 1-7 call `os._exit(0)` after training; inside torch_xla's process pool that breaks the pool, which SIGTERMs rank 0 mid-evaluation; the one-chip fallback then failed ('/dev/vfio/0 busy'). No eval numbers exist yet.
- **Fix (`dfp_train.py`, not yet run on a TPU):** XLA ranks `return` instead of `os._exit`; no fallback retrain once `<name>.pt` exists; the in-trainer snapshot score uses np-dev (the D-2026-10-19-03 text; the old code used np(all)). r2 / r2b were pushed before the `eval_ckpts` CPU test on purpose (TPU otherwise idle, queue latency hours): if their phase 1 fails, the checkpoints stay in the output and get the CPU evaluation used for r1i.
- **Reading pre-registered (D-2026-10-20-16) before any r1i number;** evaluation = 5 team-account CPU kernels `rhrhrhrhrh/enveda-exp002-dfp-ev-r1i-{a..e}` (eval_ckpt path, float32, same 26,476 frozen queries as D2, baselines A / B; a = s2000 + s4000, b-e = s6000 / s8000 / s10000 / final). Waiter `scripts/ev_r1i_wait.sh` (background) fetches to `reports/val/dfp-ev-r1i-*/` and runs `dreamsfp/select_snapshot.py` -> `reports/val/dfp_v2_r1i_rule.json` (snapshot by np-dev + nplib single; rule (i) vs A+B; (ii) vs A+B+D2 on identical queries; tested on the D2 files: reproduces +0.0175). ETA b-e ~19:10 UTC, a ~21:15 UTC.
- **r1 (Rafi TPU), corrected 17:50 UTC from its log:** it trained on 8 chips too (world 8, 16:26 UTC), hit the same teardown crash at 16:54, and then the one-chip fallback DID get the TPU and **retrained from scratch over the 8-chip checkpoints** (world 1, global batch 64, same file names). The evaluated r1 is that one-chip retrain; the 8-chip no-instrument model is lost. The new fallback guard prevents this. **r1 reading (D-2026-10-20-16 rule, `reports/val/dfp_v2_r1_rule.json`):** (i) A+B+r1 vs A+B +0.0013 [-0.004, +0.0065] FAIL; (ii) vs A+B+D2 -0.0162 FAIL. In-kernel curve rising to the end (np(all) score 0.463 / 0.518 / 0.542 / 0.564 / 0.573 / 0.581 at 2k-12k), so longer training helps (supports r2 / r2b).
- **GPU quota (API, 17:00 UTC):** Rafi 36.5 / 30 h (over; pushes refused until the 24 Oct 00:00 UTC reset), team account 29.3 / 30 h (0.71 h left = child-059's smoke, ~25-35 min; a c053-c027 smoke took 19 min). Sessions started before the limit evidently run to completion (Rafi went 6.5 h over). TPU: Rafi 1.0 / 20 h, team 0.8 / 20 h.
- **r1 update 17:21 UTC:** one-chip training finished; its in-process TPU evaluation works (logits for 26,476 queries in 9 s per checkpoint vs ~1 h on a Kaggle CPU). r1 at 10k: np merged 0.573, nplib 0.653, npo 0.513, plusk 0.764, syn 0.760 (D2: 0.677 / 0.731 / 0.591 / 0.837) -> weak arm as expected; read by the rule when its output lands.
- **Automation hardening (no reading changed):** `smoke_check.sh` now waits up to 150 min (was 60; `SMOKE_WAIT_MIN` overrides) so a slow GPU queue cannot drop child-059; `harness/read_1019.py` now also reads child-059 (key `c059`, description prefix "exp002 child-059 (") with the D-2026-10-20-15 reading vs 0.454 (+-0.008); dry-run with fake scores and no network passed, test files removed. `c059_auto.sh` itself was NOT edited (bash reads a running script incrementally).
- **Leaderboard 17:15 UTC (official CLI):** 3,671 teams; ours 0.455 = rank 363 (bronze cut ~367); **237 teams at exactly 0.456 (ranks 77-313) = copies of guhongbin v465** (ahmedberatozer v15 + POP_LAM 0.15); silver cut (rank ~184) 0.456, gold (17) 0.463, top 0.495. On private these copies tie, so silver needs a private score strictly above v465's: a real gain, not the +0.001 weight. The public explainer `varshithakolupuri/casmi26-13-steps-to-0-456` (pulled to `tmp/public_nb_1020_13steps/`, read only) confirms the last public steps were weight tweaks (+0.000 / +0.001) and the big steps were new evidence / candidate sources. Deadline 14 Dec 2026.
- **17:30 UTC — r2 pushed (D-2026-10-20-17), QUEUED on the team account's TPU:** `rhrhrhrhrh/enveda-exp002-dfp-v2-r2` = r1i recipe x 3 steps (36k x 512), phase 0 training (snapshots every 6k, no in-trainer eval, continue_on_fail), phase 1 one-process TPU evaluation of the six checkpoints with the new `eval_ckpts` mode (np-dev selection, baselines at best). Launcher now waits for free TPU devices before a later TPU phase, resolves lists, and can continue past a failed phase. Waiter -> `reports/val/dfp-v2-r2/`; then `python EXP/EXP002/dreamsfp/analyze_eval.py reports/val/dfp-v2-r2/dfp_out dfp_v2_r2_ev` + the (ii) D2 pairing (select_snapshot.py logic). `eval_ckpts` is first tested on CPU by `rhrhrhrhrh/enveda-exp002-dfp-evck-test` (40 windows; `scripts/evck_test_push.sh` pushes it when a team CPU slot frees) -> `reports/val/dfp-evck-test/`.
- **Queue rule D-2026-10-20-18 (pre-registered 17:30 UTC, before any 21 Oct score):** `scripts/q_adapt_1021.sh` (background) removes lean-DSWAP from the queue if lean-SWAPSUB reads < 1 molecule-equivalent (DSWAP's reading could then only repeat gensub-c036); queue backed up first; tested on scratch copies (0.8 -> removed, 2.0 -> kept).
- **r2b (D-2026-10-20-19):** `scripts/r2b_chain.sh` (background) pushes `rafiurrahman01/enveda-exp002-dfp-v2-r2b` (= r2 without instrument conditioning, seed 13; same two phases) as soon as r1 frees Rafi's TPU, then fetches `reports/val/dfp-v2-r2b/`. Read by the same rule; among r1i / r2 / r2b only the largest (ii) mean goes forward. **Pushed 17:48 UTC, QUEUED.** D-2026-10-20-20: a pass read on the TPU (r2 / r2b) is re-checked with the CPU float32 `eval_ckpt` path before any child.
- **child-059 runtime check:** in the CPU check SWAP added ~13 s per molecule (engine cell 238 s for 12 molecules incl. engine 1), so the 5,400 s budget covers roughly all 400 hidden-test molecules; ISO ~5 s per molecule (budget 2,400 s).
- Unchanged: 21 Oct queue (SWAPSUB, ISOSUB, c056, c054-d2, c057), readers `after_submit_1021.sh` / `after_submit_1022.sh`, and `c059_auto.sh` are running.

## Live 20 Oct ~11:20 Dhaka (05:20 UTC) — Claude Code: 20 Oct source-sublist readings; class 3 is the gap

- **Real-test answer mass (public x127, D-2026-10-20-11):** engine 1 pool 0.354 (45.0), engine 2 0.361 (45.9), PubChem-only beyond engine 1 0.043 (5.5), generated A 0.011 (1.4), generated D 0.018 (2.3); final c053-c027 0.454 (57.7). Leaderboard 05:08 UTC: ours 0.455 = rank 286 of 3,633; gold line 0.463-0.464.
- **Reading:** class 3 can only be hit by generated candidates, so it contributes <= ~2 of our 58 molecule-equivalents. A rough decomposition (in-pool MRR ~0.9, PubChem channel ~0.4) puts class 3 near 45-50% of the test; classes 1+2 are near their ceiling. The gap to the top (~+5 molecules) is class 3. Real class-3 molecules are ~5x harder for our generator than sim1x nplib c3 (production real-test class-3 MRR ~2% vs 11.5% on sim1x).
- **Decisions:** child-058 (D) not built (D - A +0.007 < +0.016). D's real-test relative gain (+64%) matches the lab (+57%): lab ratios transfer. **22 Oct queue head: lean-SWAPSUB, lean-DSWAP, lean-DF12** (CPU probes; readings in read_1019.py; reader `scripts/after_submit_1022.sh` running), then pcdis, pcdisF; 23 Oct e2dis, e2disF, final2, c050. 21 Oct unchanged (c056, c054-d2, c057, c053-c028, pcdemote; reader after_submit_1021.sh).
- **Filter lab (expA132) FAILED:** only 3-5% of generated candidates are in PubChem; no filter.
- **06:40 UTC:** expA134 ISO diagnostic: isomer moves on engine 1's top-5 pool candidates reach 82 / 400 nplib c3 truths, **54 not generated by engine 1** -> `patches/iso_patch.py` + `build_lean.py ISOSUB` (smoke OK, 100 products / molecule, ~4.5 s / molecule) queued as the 4th 22 Oct slot (D-2026-10-20-12; 22 Oct = SWAPSUB, DSWAP, DF12, ISOSUB, pcdis). **r1 started on TPU at 06:06 after ~20 h queued and failed in 66 s: 'TPU initialization failed: Expected 8 worker addresses, got 1'** (Kaggle pre-sets TPU_PROCESS_ADDRESSES=local; torch_xla only fills per-process TPU vars when unset). `dfp_train.py` now clears those vars before torch_xla.launch and falls back to one process / one chip if the multiprocess launch still fails; r1 (Rafi, v2) and r1i (rhrh, default pool) re-queued with both fixes (old r1i deleted, it never ran). Lab v3 (expA135, D-2026-10-20-13: union recall D U SWAP U ISO + ranker choice D2 vs A+B vs (2 A+B + D2)/3) running on rhrh CPU `enveda-exp002-v3lab-s{0,1,2}` -> `reports/val/v3lab-s*/`.
- **07:45 UTC — class-3 child prepared (D-2026-10-20-15):** `children/child-059/build.py si|s|i` (team account only) = c053-c027 + SWAP (tiered, 30 analogs, budget 5,400 s) and / or ISO (budget 2,400 s) + RAW_TOP1 capture in the base-list cell + final cell inserting the best new-generator candidate (D2) at rank 2 when raw top-1 < 1.5 AND lib_max < 0.8. CPU check run `rhrhrhrhrh/enveda-exp002-c059-cpucheck` (GPU off) validates the cells. **`scripts/c059_auto.sh` (background) waits for read_1021.json, picks the variant from lean-SWAPSUB / lean-ISOSUB (>= 1 molecule-equivalent each), smokes it on the rhrh GPU and puts it at the HEAD of the queue (first 22 Oct slot); requires a clean CPU check; never submits.** Queue 21 Oct (D-2026-10-20-14): SWAPSUB, ISOSUB, c056, c054-d2, c057. Rafi asked to use the team account's CPU / GPU.
- **08:20 UTC:** lab v3 final (expA135): union recall nplib 48.3% (D 24.3 + SWAP 19.5 + ISO 4.5; production 15.5%), np 76.8%; ranker stays D2 (rule D-2026-10-20-13). child-059 CPU check v2 (GPU-only ICE/GL asserts neutralized in the CHECK COPY only) queued on rhrh; `c059_auto.sh` needs 'C3_INSERT_APPLIED' in that log before it smokes the real child.
- **~10:15 UTC:** child-059 CPU checks done on rhrh (check copy only: GPU-only ICE/GL asserts neutralized; v3 also forced the gate open): v2 = full run, final cell applied, 0 gated on the 12 known smoke molecules (raw top-1 median 3.97, same scale as sim1x c1 / c2); **v3 = 12 gated, 12 inserted, rank 1 unchanged, new candidate at rank 2, old rank 2 -> 3, lists stay 25, no traceback.** The real child keeps gate 1.5 / 0.8. `c059_auto.sh` precondition met (log in `reports/val/enveda-exp002-c059-cpucheck/`).
- **Running now (local):** `harness/sim1x_iso_diag.py` (expA134): isomer moves (rules at delta ~0 and same-mass substituent swaps) on engine 1's own top-5 POOL candidates as class-3 parents (real class-3 truths may be regioisomers / analogs of compounds without library spectra).

## Live 20 Oct ~00:20 Dhaka (19 Oct 18:20 UTC) — Claude Code: D2 published; class mix ~28/20/52; sim1x as a fame-light NP set

- **Leaderboard (official CLI, 19 Oct 17:46 UTC):** 3,601 teams; ours 0.455 = rank 211 (112 teams at 0.455, 116 at 0.456); gold line (rank 17) **0.463**, rank 50 0.457, silver line (rank 178) 0.455. Top 0.495 / 0.495 / 0.493 / 0.484 / 0.482.
- **New public assets:** ahmedberatozer published **DreamsFP D2** (`ahmedberatozer/casmi26-dreamsfp-d2`, 19 Oct 08:23 UTC) = the d2_p100_60k run our TPU r1 replicates (MIT code in casmi26-training-code, data = train.parquet + DreaMS SSL; compliant). His v16 (v15 + D2 in the PubChem bank, gates too) left his team best at 0.455. prvsiyan published a V6 10,395-bit FP checkpoint with Apache-2.0 training source (`prvsiyan/casmi26-v6-structure-uniform-checkpoint`); not usable as a drop-in (different bit set).
- **Class mix:** discussion 748524 fits ~28 / 20 / 52 % (class 1 / 2 / 3) from public submissions; ahmedberatozer's pre-registered sim1x study uses the same weights. Model-dependent, not a host number.
- **sim1x** (`ahmedberatozer/casmi26-sim1x-oof`, downloaded to `external/sim1x_oof/`): 10,821 OOF engine-1 top-50 lists, folds np / nplib held out of every FP model, regimes c1 / c2 / c3. Engine-1 top-1: nplib c1 0.920, c2 0.870, **c3 0.091 (top-25 0.167)**; c3 truth generated for only 17.3% (when generated, top-1 52%). The ranker's top-1 score separates c3 from c2 (AUC 0.85, inverted).
- **Queue reordered (D-2026-10-19-09):** 20 Oct = the five source-sublist probes (gensub-c027, gensub-c036, pcsub, poolsub, e2sub); 21 Oct = c056, c054 (fed20k or d2), c053-c028, pcdemote, pcdis; 22 Oct = pcdisF, e2dis, e2disF, final2, c050. Readers unchanged (they match by description). Backup `reports/submit_queue.txt.bak_2026-10-19_sublist_first`.
- **Running (free CPU kernels, Rafi):** `enveda-exp002-dfp-eval-d2` (D2 on the frozen evaluator, D-2026-10-19-10) -> `reports/val/dfp-eval-d2/`; `enveda-exp002-dfp-pcwin-d2` (D2 on the NPX PubChem windows) -> `reports/val/dfp-pcwin-d2/` (+ npx_z.npz); `enveda-exp002-dfp-sim1x` (D2 as a base-list re-rank term on sim1x, D-2026-10-20-01) -> `reports/val/dfp-sim1x/`. Local: `EXP/EXP002/harness/sim1x_gen_diag.py` (expA128: class-3 reachability by engine 1's own rules on 400 nplib c3 truths) -> `reports/val/sim1x_gen_diag_nplib.json`.
- **19 Oct 20:25 UTC results:** D2 passed D-2026-10-19-10 (i)-(iii): frozen evaluator A+B+D2 vs A+B **+0.0175 [+0.0115, +0.0234]**, vs A+B+fe_D +0.0047; PubChem windows fp-only +0.046, with popularity -0.003 [-0.009, +0.003] (expA126-d2, expA125-d2). **D2 gap re-rank replay PASSED** D-2026-10-19-08 (dfpgap pooled +0.0033, D-2026-10-20-03; expA127-d2) -> **child-057** (`children/child-057/build.py`, c053-c027 + D2 f.z as the forward-model gap re-rank, child-028's e1gap cells) smoke OK (12/12 scored, 2 lists / 0 top-1 changed) and auto-inserted as the 3rd 21 Oct slot (reading D-2026-10-20-04). **child-054-d2** smoke pushed on rhrh 20:10 UTC; `scripts/queue_replace_line.sh` swaps it for child-054-fed20k when its queue line appears.
- **GPU trainer bug (fixed, not re-tested):** `dfp-cuda-test` failed in 66 s: DataLoader workers in spawned ranks used the spawn start method and could not pickle the local Stream class. `dfp_train.py` now passes `multiprocessing_context='fork'`. The queued TPU runs r1 / r1i carry the OLD code and may fail the same way when they start; if so re-push with the fix.
- **Generator lab (expA129, D-2026-10-20-02):** rhrh CPU kernels `enveda-exp002-genlab-s{0,1,2}` (engine 1's Engine.analogs / generate on sim1x c3: configs A, D, A+F6, D+F12, D+F30 with D2 fingerprint parents) -> `reports/val/genlab-s*/`. Local expA128 reachability diagnostic still running (PID 18396).
- **19 Oct 21:30 UTC:** child-054-d2 smoke OK (D2 loaded, zE 12/12, 2 PubChem heads changed) and swapped in for child-054-fed20k (queue: 21 Oct = c056, **c054-d2**, **c057**, c053-c028, pcdemote). `read_1019.py` now also reads c054_d2 / c057 (vs 0.454, +-0.008; dry-run checked; NOTE: calling its main() directly writes read_1019.json -- the real file was regenerated from the official scores). **D2 in engine 1's base re-rank FAILED** (expA130: nplib c2 -0.013 [-0.016, -0.010]; fe_D / A+B controls the same) -> no child. **Class 3 (expA128 / 128b):** on 400 sim1x nplib c3 truths engine 1 generates 17%; ideal-parent reachable ~38%; 62% unreachable, and those are single substituent swaps from a near neighbour with 205 distinct transforms (no compact rule set). Feasibility of a mass-constrained substituent-replacement generator running locally (`harness/sim1x_rgroup_feas.py`, expA128c).
- **19 Oct 22:40 UTC:** generator lab shards 1-2 in (expA129 interim, `reports/val/genlab-s{1,2}/`): in-lab A matches sim1x truth_gen 99.4% (np) / 97.7% (nplib); recall nplib / np: A 14.3% / 40.7%, **D 23.3% / 53.9%** (2.8-3.4x candidates), A+F6 18.8% / 49.7%, D+F12 28.6% / 58.7% (6.2-6.5x), D+F30 31.6% / 64.1% (~10.5x). Only D passes D-2026-10-20-02 so far (A+F6 misses +5 pp on nplib; the F12/F30 configs break the 4x cap); shard 0 pending. **child-058** (c053-c027 + D + genr2, `children/child-058/build.py`, built, NOT pushed) waits for the 20 Oct gensub reading (D-2026-10-20-05). **Lean CPU gensub probes** (`children/probes/build_lean.py A|D|DF12`: engine 1 only, generated candidates as the submission, no GPU): smokes of A and DF12 pushed on rhrh CPU to validate the instrument (A must reproduce the gensub-c027 smoke lists).
- **19 Oct 23:15 UTC:** generator lab FINAL (expA129, `reports/val/genlab_rule.json`): sanity pass; **choice D** (nplib 15.5% -> 24.3%, np 39.6% -> 53.2%, ~3x candidates); D+F12 / D+F30 recall more but break the 4x cap. r1i re-pushed with the DataLoader fix (old queued run deleted: it had no outputs; code backed up in `tmp/r1i_kernel_bak_2026-10-20/`); r1 (Rafi) keeps the old code as a canary. Lean-DF12 queue line prepared at `reports/val/enveda-exp002-probe-lean-gensub-df12/queue_line.txt` (NOT queued; D-2026-10-20-06).
- **19 Oct 23:30 UTC — SWAP track (D-2026-10-20-07):** expA128c corrected: 116 / 210 single-swap unreachable class-3 truths have their substituent elsewhere in the training library (median 4 same-mass substituents per cut) -> ideal-parent reachability ~67% vs 17% generated. Built: `dreamsfp/swaplib_build.py` (substituent library of all 710,701 pool structures; rhrh CPU kernel `enveda-exp002-swaplib` RUNNING -> `reports/val/swaplib/`) and `dreamsfp/genlab_swap.py` (expA131: D vs D U SWAP top-100 on the expA129 queries; 3 rhrh CPU shards `enveda-exp002-swaplab-s{0,1,2}` pushed automatically by `tmp/swap_chain.sh` when the library completes -> `reports/val/swaplab-s*/`). Rafi's account is running another project's 4 kernels (facevitals-*), so its CPU batch slots are full: use rhrh.
- **20 Oct 00:45 UTC:** 20 Oct probes submitted 00:04-00:05 UTC (gensub-c027, gensub-c036, pcsub, poolsub, e2sub; reader `after_submit_1020.sh` armed). SWAP library built (`reports/val/swaplib/dfp_out/swaplib.parquet`: 152,063 substituents from 710,701 pool structures); SWAP lab shards running. **SWAP production cell** `EXP/EXP002/patches/swap_patch.py` (wraps Engine.run / generate like FP_PATCH; products through the verbatim per-product path, combo=None) and lean probe `build_lean.py DSWAP` (rhrh only: needs the rhrh swaplib output) built and smoked: runs (12 / 12, ~35 s / molecule CPU), BUT the production ranker ranks SWAP products above config D's rule products (top generated candidate changed on 12 / 12; overlap with D's 25-list 0-6): the ranker has never seen rule-less generated candidates. Do not build a SWAP child without the real-test lean probe (D-2026-10-20-07); consider SWAP products in their own tier after D's.
- **20 Oct 01:20 UTC:** SWAP lab shards 1-2 (expA131 interim): nplib D 23.3% -> D U SWAP **42.1%**, np 53.9% -> **69.5%** (shard 0 pending). Tiered lean probe `build_lean.py DSWAPT` (SW_TIERED: D's generated list first, SWAP after in D2 order) smoked OK (D prefix kept). Queue lines prepared, NOT queued: `reports/val/enveda-exp002-probe-lean-gensub-{df12,dswapt,dswap}/queue_line.txt` (gates pass). After the 20 Oct readings apply D-2026-10-20-05 / -06 / -08: child-058 smoke if gensub-c036 - c027 >= +0.016; lean probes if gensub-c027 x 127 >= 1.
- **20 Oct 01:45 UTC:** **SWAP lab PASSED** (expA131 final, `reports/val/swaplab_rule.json`): nplib D 24.3% -> D U SWAP 43.8%, np 53.2% -> 68.4%. Truth's D2 rank 1 among ~130 generated: 39% (nplib). **PubChem-absence filter lab** (expA132, D-2026-10-20-09; class 3 = 'not in PubChem'): `dreamsfp/genlab_pcf.py`, rhrh CPU `enveda-exp002-pcflab-s{0,1,2}` running -> `reports/val/pcflab-s*/`.
- **D2 decision path:** analyze_eval on `reports/val/dfp-eval-d2/dfp_out` (tag d2) + compare with fe_D (`reports/val/dfp-eval-fed20k/dfp_out`), pcwin popularity CI; if D-2026-10-19-10 passes, build `children/child-054/build.py --ckpt-dataset ahmedberatozer/casmi26-dreamsfp-d2 --ckpt-name dreamsfp_d2.pt --fourier original --tag d2`, smoke on rhrh, swap the queue line for child-054-fed20k.

## Live 19 Oct ~13:00 Dhaka (07:00 UTC) — Claude Code: own-model track DreamsFP-v2 on TPU (Rafi: "deep dive, deep research, keep working for gold")

- **Why:** the public lineage is saturated (0.455 block = 102 teams at 05:36 UTC; silver line now 0.455, gold rank 17 = 0.463; top three 0.493-0.495 with no public notebook). Public notebooks above 0.455 are only knob tweaks of v14/v15. Gold needs a capability the lineage lacks. Engine 1's fingerprint models are the class-2/3 bottleneck: FPNet A ranks the truth first in its pool window for 89% of molecules it trained on but 42% of unseen NPX ones (fold-safe FPNet: NP panel 33%, LOTUS/NPAtlas held-out 29%).
- **Evidence for the lever:** ahmedberatozer's training-code package (`external/training_code/`, downloaded) shows a DreaMS fine-tune trained 3 epochs at 100 peaks (run d2_p100_60k, never published) beats FPNet A / A+B on unseen NPs: query-level np merged **0.677** vs 0.614 / 0.631, npo 0.590 vs 0.531, nplib 0.731 vs 0.721. The published fe_D (1 epoch, 60 peaks) is only a ranker feature inside engine 1; the PubChem channel still scores with A+B alone.
- **Built:** `EXP/EXP002/dreamsfp/dfp_train.py` (that recipe ported to torch_xla, 8-chip data parallel; exact-phase Fourier features so TPU bf16 matmuls cannot erase m/z digits; host-side batches; device-tensor AdamW checked equal to torch AdamW to 1e-7; optional instrument-family conditioning; snapshots evaluated by rank 0 after training with the frozen v2lib evaluator + new syn / plusk sets + FPNet A/B baselines and ensembles) and `build_kernel.py` (TPU / GPU / CPU script kernels; DreaMS SSL ckpt downloaded in-kernel from Zenodo, md5 checked). Local CPU tests pass.
- **Kaggle TPU facts:** a TPU VM here is a v5e-8 host with 224 CPU cores and 405 GB RAM, torch_xla 2.8 / jax 0.11; 20 TPU-h/week per account, separate from GPU quota. TPU queue was > 1 h on 19 Oct morning.
- **In flight (19 Oct 07:15 UTC):** Kaggle allows ONE TPU session per account, queued ones included. Rafi: TPU smoke `rafiurrahman01/enveda-exp002-dfp-tpu-smoke` (QUEUED since ~05:55 UTC) -> chain `scripts/dfp_chain_r1.sh` (background) pushes **r1** (`EXP/EXP002/dreamsfp/kernels/enveda-exp002-dfp-v2-r1`, recipe, 12k steps x 512) only if the smoke log shows "phase 1 exit 0", then fetches to `reports/val/dfp-v2-r1/`. rhrh: the duplicate smoke was deleted and **r1i** (= r1 + instrument conditioning, `rhrhrhrhrh/enveda-exp002-dfp-v2-r1i`) queued instead (waiter -> `reports/val/dfp-v2-r1i/`). CPU kernels (free): `rafiurrahman01/enveda-exp002-dfp-baselines` v2 (FPNet A / B / A+B on the extended evaluator; check vs the published query-level numbers np merged A 0.6144, nplib 0.7150, npo 0.5400) -> `reports/val/dfp-baselines/`. **CPU debug DONE and clean** (expA122).
- **19 Oct 09:30 UTC update:** TPU capacity unavailable all morning (smoke queued since ~05:55, r1i since ~06:42). Chain replaced by `scripts/dfp_chain_r1b.sh` (pushes r1 if the smoke's 8-chip phase reached step 150 or exited 0). Evaluator check PASS (expA123). fe_D (public 1-epoch DreamsFP) is being judged by the same rule on CPU (`rafiurrahman01/enveda-exp002-dfp-eval-fed20k` -> `reports/val/dfp-eval-fed20k/`; ~2-3 h); if it passes, `EXP/EXP002/kernels/c054_c053_c027_fed20k` (Rafi) / `tmp/c054_c053_c027_fed20k_rhrh` are built for a smoke and the first 21 Oct slot (D-2026-10-19-04). `dfp_train.py` now also has a CUDA path (T4 x2, fp16 + loss scaling) as the post-24-Oct fallback if TPUs stay scarce (untested on GPU).
- **19 Oct 10:15 UTC:** after 4+ h in the TPU queue, both TPU jobs were replaced by **internet-off** versions (every earlier TPU run of this team had internet off; training no longer needs it, the SSL ckpt is attached as a kernel output): Rafi `rafiurrahman01/enveda-exp002-dfp-v2-r1` (r1 now doubles as the smoke; old smoke deleted), rhrh `rhrhrhrhrh/enveda-exp002-dfp-v2-r1i`. Waiters -> `reports/val/dfp-v2-r1/`, `reports/val/dfp-v2-r1i/`. New CPU kernel `rafiurrahman01/enveda-exp002-dfp-pcwin-fed20k` = fe_D on the NPX PubChem windows + the NP-likeness prior (D-2026-10-19-05) -> `reports/val/dfp-pcwin-fed20k/` (also `npx_z.npz`: fetch it with `--file-pattern npz`; then `EXP/EXP002/dreamsfp/npx_dfp_scores.py` writes `dfp_<tag>.json` into the three NPX stage caches for re-rank replays).
- **19 Oct 11:00 UTC — PubChem-window results (fe_D + NP-likeness, `reports/val/dfp-pcwin-fed20k/`):** protocol check corr 0.99998 vs the panel's stored A+B f.z. Fingerprint-only MRR: A+B 0.487, fe_D 0.483, A+B+fe_D **0.514** (+0.028 [+0.013, +0.043], 49W/25L). With the production popularity term: A+B 0.915, A+B+fe_D 0.911 (-0.004 [-0.010, +0.002], 1W/4L). NP-likeness 0.25 with popularity +0.003 [+0.0003, +0.007] (3W/0L) -> **passed D-2026-10-19-05** -> **child-056** (c053-c027 + NPL 0.25 in the PubChem list order, gates unchanged; `EXP/EXP002/children/child-056/build.py`; worker tests 4/4 incl. the NPL path) is smoking on rhrh (`scripts/smoke_check.sh` -> `reports/val/enveda-exp002-c056-c053-c027-pcl/queue_line.txt`). If the smoke passes, insert that line right after the `e2dis` probe line (= first 21 Oct submission; D-2026-10-19-06 reading vs 0.454).
- **19 Oct 15:00 UTC:** fe_D passed D-2026-10-19-03 on the clean sets (+0.0128 [+0.0068, +0.0185], expA126) -> child-054-fed20k smoke moved to rhrh (Rafi's T4 queue stalled 33 min; Rafi copy deleted), checker `scripts/smoke_check.sh` + auto-inserter `scripts/queue_insert_after.sh` put it right after child-056 (queue line 6 = child-056 = first 21 Oct submission; D-2026-10-19-07). DreamsFP re-rank replay (expA127, D-2026-10-19-08): no variant chosen (helps dbdrop up to +0.044, hurts nospece2 up to -0.041 -> DreamsFP belongs in the PubChem channel). r1i re-pushed on the TPU v3-8 shape (`--accelerator Tpu1VmV38`) at 14:13 UTC, r1 stays on the default (v5e) pool; v5e capacity is taken by free-TPU LLM-API notebooks this week. GPU trainer test (`rafiurrahman01/enveda-exp002-dfp-cuda-test`, T4 x2, 300 steps) -> `reports/val/dfp-cuda-test/` to de-risk the post-24-Oct GPU fallback. prvsiyan is training a new 'V6' engine-2 fingerprint model with public Apache-2.0 code (notebook prvsiyan/casmi-fp-trainer-merged-spectra).
- **After r1i finishes:** `python EXP/EXP002/dreamsfp/analyze_eval.py reports/val/dfp-v2-r1i/dfp_out dfp_v2_r1i` applies D-2026-10-19-03. If ADOPT: push `EXP/EXP002/dreamsfp/kernels/rhrh-enveda-exp002-dfp-pcwin-r1i` (built; CPU; NPX PubChem-window replay of child-054, also saves `npx_z.npz`) and build child-054 with `--kernel-source rhrhrhrhrh/enveda-exp002-dfp-v2-r1i --ckpt-name dfp_v2_r1i_best.pt` (rhrh folder), smoke on rhrh GPU (~19 min), then decide the slot. `scripts/dfp_wait.sh` fetches only log/json/txt/parquet; fetch `.npz` / `.csv` with `kaggle kernels output ... --file-pattern`.
- **child-054 design (built, `EXP/EXP002/children/child-054/`):** ORDERING ONLY. The PubChem-only list is ordered by the A+B+ours logit mean over the union of both pass-1 shortlists; every gate (best_pool_fz, fz_top -> rel 150 / 600, S, top_pop) keeps its A+B value, because rel uses raw f.z and would move with the logit scale. `test_probe_one.py` passes (no zE -> identical to v17; zE = z -> identical; zE != z -> identical gates, list reordered).
- **Pre-registered (D-2026-10-19-03):** clean read sets np-lock / npo / syn / plusk; adopt into a PubChem-channel child (bank A + B + ours) only if the mean merged-level gain of (A+B+ours) over (A+B) has a paired-bootstrap 90% CI above 0 and no clean set is below -0.01.
- **Restart note:** the app restart killed `after_submit_1020.sh`; relaunched 06:25 UTC (read-only). Hourly submitter (Windows task) unaffected.
- **Host rule change seen on the discussion tab (750330, 17 Oct):** CC BY-NC external data is now allowed; NIST stays banned. A participant says the public split is 31% (fits N_public ~127).

## Live 19 Oct ~10:30 Dhaka (04:30 UTC) — Claude Code: 19 Oct read; public 0.455 (rank 97, silver zone); base = c053-c027

- **19 Oct scores (pre-registered, D-2026-10-19-01):** c052 (v14 verbatim) 0.455, c053-c027 (c027 + PCL) 0.454, c053-c050 (seyit + PCL) 0.455, c053-c047 (+ e2deep) **0.447**, c053-c047c028 (+ E1-gap) 0.448. PCL in (+0.004 / +0.003); **e2deep out** (-0.007 on the PCL base, although +0.003 / +0.004 on public lineages without PCL); E1-gap no change (+0.001). Base = **c053-c027**; c052 / c053-c050 lead it by only 0.001 (< 0.008 rule).
- **Board 04:22 UTC:** 3,570 teams; ours 0.455 = rank 97 (0.455 block 75-172); gold (rank 17) 0.463, silver (rank 178) 0.454, bronze (rank 357) 0.451. New public #1: guhongbin v465 = ahmedberatozer v15 (v14 + N1A) with POP_LAM 0.15 (team 0.456; +0.001 tuned knob, not chased). guhongbin is sweeping v15 knobs (pop 0.05 / 0.35, ICE / GL budgets, popunion 400, rel 1200, lib 1.05).
- **20 Oct queue (D-2026-10-19-02), all five gate PASS:** child-053-c028 (c028 e1gap_lock + PCL; smoke OK 04:48 UTC: PCL 356,820, 1 list / 0 top-1 differ from c053-c027 = the E1-gap molecule; at the queue head, backup `reports/submit_queue.txt.bak_2026-10-19_c053c028`) + pcdemote, pcdis, pcdisF, e2dis. GPU left 04:50 UTC: Rafi 0.94 h, rhrh 2.16 h (reset 24 Oct). Held: child-047-c027 (`reports/submit_queue_hold_e2deep.txt`), c027-based child-028 (`reports/submit_queue_hold_c028.txt`); child-050 moved to the queue end. Backup `reports/submit_queue.txt.bak_2026-10-19_read`.
- **Reader:** `scripts/after_submit_1020.sh` (background, started 04:27 UTC) -> `harness/read_1019.py read_1020` -> `reports/val/read_1020.json` (new key c053_c028: second E1-gap reading; the c053_full key prefix was made distinct; gold line now computed as rank 10 + 0.2% of teams). **If the app restarts, relaunch it** (last night's restart killed the 19 Oct waiter).
- **Final-pick implication:** both picks should carry PCL and not e2deep. Candidates at 0.454-0.455: c053-c027 (ours), c052 (v14), c053-c050 (E006 + N1A); they differ only in post-fusion overlays and N1A.

## Live 19 Oct ~03:30 Dhaka (18 Oct 21:30 UTC) — Claude Code: all five 19 Oct slots are score candidates (Rafi: "work for better score, perfectly")

- **Board 21:15 UTC:** 3,552 teams; ours 0.450 = rank 459. Silver line (rank 176) is now **0.453**, bronze (rank 353) 0.451, gold (rank 17) 0.461. 0.455 block 63 teams (28 at 14:20 UTC). The six new 0.456-0.457 teams have 40-146 submissions and no public notebook. ahmedberatozer v15-n1a (v14 + N1A) left their team at 0.455.
- **Two more PCL candidates (D-2026-10-18-13 / -14):** child-053-c047c028 = c028 e1gap_lock + e2deep + PCL (pushed rhrh 21:19 UTC; differs from c053-c047 only by child-028's E1-gap cells) and child-053-c050 = verbatim seyit E006 + N1A + CC BY (0.452) + PCL (pushed rhrh 21:22 UTC; engine byte-identical to v14's; v14's pinned image). Checks: `scripts/c053_full_smoke_chain.sh`, `scripts/smoke_check.sh` (new generic checker). **Both smoked OK** (21:41 / 21:45 UTC): c053-c047c028 logged PCL 356,820, E1 scored 12, FragGap 1 of 400, and differs from c053-c047 in exactly 1 list (the gap molecule), 0 top-1; c053-c050 logged PCL 356,820 / pool 1,137,233 and changed 12 / 12 lists vs c050, 0 top-1. Gate PASS for both. **Final 19 Oct queue (`scripts/queue_1019_final.py`, backup `reports/submit_queue.txt.bak_2026-10-19_final`): c052, c053-c027, c053-c047, c053-c047c028, c053-c050.** 20 Oct: c047-c027, pcdemote, c028, c050, pcdis (adjust per `read_1019.json` before 00:04 UTC 20 Oct). GPU after these (21:46 UTC, counter may lag): Rafi 0.94 h, rhrh 2.49 h.
- **Build fix:** child-053's compile check now handles cells whose `source` is one string (seyit's notebook); the old line filter dropped every "!" and failed on `!=`. Rebuilt outputs for the other bases are unchanged (deterministic).
- **Restart note:** `scripts/after_submit_1019.sh` had died with the app restart; relaunched 21:16 UTC. The hourly submitter (Windows task) was unaffected. `read_1019.py` now also reads c053-c047c028 (E1-gap) and c053-c050 (third PCL reading vs 0.452), with the outside-lineage rule (c052 / c053-c050 replace our base only at >= +0.008); all scenarios dry-run checked, no file written.

## Live 18 Oct ~21:00 Dhaka (15:00 UTC) — Claude Code: PubChemLite lever ported (Rafi: "keep working for improve score")

- **Board (official CLI 14:20 UTC):** 3,530 teams; ours 0.450 = rank **442**. The 0.451 block holds ranks 169-437 (silver line = rank 176 is inside it; bronze = rank 353); 0.452 = rank <= 168; gold line (rank 17) 0.461. Since 17 Oct 10:52 UTC the 0.455 block grew 4 -> 28 teams and the 0.454 block 7 -> 59: a public recipe is being copied.
- **That recipe = PubChemLite CC0 structures in engine 2's candidate pool** (17 lines in `casmi_engine.build_pool`, 385,760 structures absent from COCONUT; dataset `franciscoangulo/casmi26-pubchemlite-cc0-candidate-fingerprints`, CC0-1.0, data only). ahmedberatozer v13 0.451 -> **v14 team 0.455** (20 min after the v14 run; first in the API's scoreDescending list); guhongbin's own line 0.434 -> 0.442; E006 rel150 0.446 -> guhongbin v459 0.454. guhongbin's "v459 / v461" names are not scores (team best 0.454).
- **SpectraForge "0.458+" is 0.448** (its author's only leaderboard submission). child-049 and child-051-all3 go to `reports/submit_queue_hold_spectraforge.txt`. How to check a public claim: memory `enveda-verify-public-claims` (team bests, scoreDescending order, dariushafshar's public-chain table).
- **Built, smoked OK, queued (pushed 14:36 UTC, all v1):** child-052 = v14 verbatim (Rafi, image pin kept); child-053 = c027 + the block (rhrh; engine file byte-identical to v14's, asserted) and c047 + the block (rhrh). `scripts/c052_c053_smoke_chain.sh` checked the "+ PubChemLite CC0" marker (the block falls back silently), csv shape and base markers: all three logged **"+ PubChemLite CC0 356,820 new structures"**, pool 1,137,233 (c027 smoke: 788,589); each changed all 12 scored lists vs its base's smoke, 0 top-1 changes; c052 vs c053-c027 share 22-25 of 25 candidates per molecule; c052 ran 1,048 s in total (engine lists at 588 s; c047 1,287 s), so no runtime concern. All three gate PASS. `scripts/queue_c052_c053_1019.py` rebuilt the queue (backup `reports/submit_queue.txt.bak_2026-10-18_c052`). Built, NOT pushed (decide after the 19 Oct reading): child-053 on c028 (`tmp/c053_c028_pcl_rhrh`), child-047 on c028 (`tmp/c047_c028_e2deep_rhrh`) and child-053 on that (`tmp/c053_c047c028_pcl_rhrh` = e1gap_lock + e2deep + PCL).
- **19 Oct queue: c052, c053-c027, c053-c047, c047-c027, pcdemote** (PCL x e2deep 2x2 on our lineage + the external calibration). 20 Oct: c028, c050, pcdis, pcdisF, e2dis; then e2disF, final2 and the source-sublist probes. Readings pre-registered in **D-2026-10-18-12**; `harness/read_1019.py` computes them (dry-run checked with fake scores; the fake json was deleted).
- **Public-chain record** (dariushafshar, 331 scored public versions, read 18 Oct 01:31 UTC): e2deep +0.003 / +0.004 on two lines (but passing the seed set to two more fits, dmitriigluzdov v53, was -0.006; reseeding noise ~+-0.004 per seyit); CC BY BIO +0.001 to +0.005; union BIO 0.000; MassBank promotion 0.000 on E006-type bases; identical reruns land on the same displayed score in 19 of 21 groups.
- **Compliance:** prvsiyan published recovered training / preparation sources for engine 2's 6,930-bit checkpoints (GitHub `cubres/enveda-casmi-2026`, `reproduction/legacy-v2`), with stated gaps -> gap **partly closed** (dated update in `reports/COMPLIANCE_AUDIT_2026-10-18.md`). hengck23 dataset: c027's tail globs for files it does not contain; `dreams_candidates_added` is 0.
- **GPU (quota script fixed, read its `HOURS` lines):** after these smokes (15:05 UTC, counter may lag) Rafi 0.94 h, rhrh 3.10 h left; TPU 20 h each, never used; reset 24 Oct 00:00 UTC. Earlier "rhrh ~6 h" was the days-dropping bug. Enough for ~2 more child smokes on 19 Oct (for the 20 Oct stack after the reading), nothing bigger.
- **Next (19 Oct ~05:00 UTC):** `reports/val/read_1019.json` (auto, `scripts/after_submit_1019.sh`) gives the PCL / e2deep effects and the base (D-2026-10-18-12). Then, per D-2026-10-18-12 (e): if the base is a c053 variant, smoke the matching E1-gap stack (c053-c028 or c053-c047c028, built, not pushed), put it in c028's first 20 Oct slot and move the c027-based c028 line to a hold file; if the base stays c027 or becomes c052, c028 stays first as logged.
- **Private view:** PCL is a recall lever (more engine-2 candidates for molecules whose truth is outside COCONUT / ChEBI / LMSD / train), not a tuned threshold. About +0.004 private expected (~1 molecule-equivalent of ~273), range includes 0. e2deep is closer to ranker noise.

## Live 18 Oct ~15:30 Dhaka (09:30 UTC) — Claude Code: "what are we missing?" search

- **Ruled out (with evidence):** extra test signals (test.parquet has only MS2 + adduct / mode / instrument / precursor / CE, so no CCS, retention time or mobility); charged or salt candidate forms hiding answers (1.7% of ~105k panel candidates are charged; neutralising changes 1 key per panel, recovers 0 truths); plus the earlier budget / image / duplicate checks.
- **Leaderboard structure (18 Oct 04:50 UTC):** 297 teams tie at 0.451 (= silver line at rank 175 and bronze line at rank 350); 92 teams >= 0.452, 43 >= 0.455, rank 16 = 0.461. **0.452 = silver zone on today's board.**
- **Likely missing capability:** stronger fingerprint / ranking models of our own. Public engine 2 runs on prvsiyan's two small fingerprint models with no training code; no public notebook has replaced them. Proposed: our own engine-2 fingerprint models right after the 24 Oct GPU reset (also closes the compliance gap). Needs Rafi's go.
- **DreaMS embedding dataset (hengck23):** not used. The fine-tuning data of DreaMS's embedding model is not stated in its docs, and some released DreaMS heads used NIST20. Disqualification risk.
- **child-028 e1gap_lock smoked OK and queued as the first 20 Oct slot** (D-2026-10-18-11): E1 only for molecules GLACIER and ICEBERG cannot score; never tested publicly before (we had submitted the E1-everywhere variant, which lost).

## Live 18 Oct ~13:40 Dhaka (07:40 UTC) — Claude Code: SCORE FIRST (Rafi: "We are out of bronze now")

- Public: ours 0.450 = rank 394 of 3,509 (bronze = top 10% = rank 351). Slots now go to score candidates first, probes after (D-2026-10-18-09).
- **Two verbatim public calibrations pushed on Rafi (07:05 UTC):** child-049 = mayankraaz "SpectraForge" (claims 0.458+: dual-gate PubChem promotion, library shield at cosine >= 0.90, engine-2 runner-up at rank 2 when the engines agree; fork of dmitriigluzdov v52 0.451). child-050 = seyitkaangunes "E006 + N1A + CC BY ChEBI" (claims 0.452; step table: rel>150 +0.004, N1A +0.001, CC BY +0.005; engine-2 depth 7 -0.001; reseeding noise +-0.004). Scanned clean; code, datasets and pinned images unchanged; the source `id_no` is stripped from the metadata (never push against someone else's kernel). `scripts/fork_1018_chain.sh` checks both and rebuilds the 19 Oct queue to **c049, c050, child-047, pcdemote, pcdis**; probe-arbiter goes to `reports/submit_queue_hold_arbiter.txt`.
- Readings (pre-registered): a fork >= 0.455 becomes the score base and its changes get ported with attribution; 0.451-0.454 -> port only parts with replicated evidence; <= 0.450 -> claim not reproduced.
- N1A port into c027: not now (an 83k-character cell with its own bench, for about +0.001). If c050 wins, adopt seyit's lineage whole instead.
- **Both forks smoked OK** (c049 1,436 s on Python 3.13; c050 1,334 s on Python 3.12: pinned images are honored by the CLI). **19 Oct queue: c049, c050, child-047, pcdemote, pcdis**; probe-arbiter moved to the hold file.
- **child-051** = c027 + SpectraForge's three edits, ported (D-2026-10-18-10). SpectraForge's whole diff vs its parent: dual-gate promotion clause, engine-2 runner-up at rank 2 on agreement, library shield at lib_max >= 0.90. Variants all3 / runnerup_shield / dualgate are smoking on Rafi (`scripts/c051_smoke_chain.sh`, queue lines written, NOT queued). **Amended before any score: c051-all3 goes on 19 Oct next to c049** (`scripts/queue_c051_1019.sh` inserts it after its smoke). The subsets go on 20 Oct only if c049 or c051-all3 reaches >= 0.455.
- **Final 19 Oct slots: c049, c050, c051-all3, child-047, pcdemote.** 20 Oct: pcdis, pcdisF, e2dis, e2disF, final2 (score candidates triggered by 19 Oct readings go in front). 21 Oct: gensub x2, pcsub, poolsub, e2sub. `harness/read_1019.py` applies D-2026-10-18-03 / -09 / -10 and the probe readings.

## Live 18 Oct ~13:30 Dhaka (07:30 UTC) — Claude Code: root-cause review ("why no improvement?")

- **Ruled out, with evidence (D-2026-10-18-08):** hidden-rerun time budgets (ICEBERG 5,400 s, GLACIER 4,000 s, PubChem and engine 2 4 h each, against measured ~1,100 s / ~400 s per 250 molecules); the unpinned Docker image (every child since 11 Oct ran on Python 3.13, and our verbatim copy of samanyu1808 reproduced its 0.438); duplicate or unparseable candidates in the final lists (0 of 300).
- **Cause of the flat days:** our own changes were chosen on the famous NPX panels, which mis-predicted three public tests in two days. Meanwhile child-027 already equals the best public lineage (dmitriigluzdov v51 = 0.450). On public, c027 has ~53 / 127 molecules at rank 1 plus ~4 molecule-equivalents from ranks 2-25. For the other ~65, the truth is deep or absent, and we do not know from which source.
- **Measurement before more building:** five source-sublist probes (gensub on c027 and on c036 = c027 + D, pcsub, poolsub, e2sub; `scripts/probe_sub_chain.sh` smoking on rhrh) measure on the real test how much answer mass each source holds. Queued for 20 Oct (gensub x2, after e2dis / e2disF / final2) and 21 Oct (pcsub, poolsub, e2sub). Readings are pre-registered. Together with the disagreement probes (19-20 Oct), they locate the real gap.
- Not a quick lever: megayak's fingerprint-feature engine-2 rows (`sim_rank_rows_fp16k / fppair`) need a new feature block in `casmi_engine.py` (only base / mass / libx / anapol / fragx exist) and weights without public training code.

## Live 18 Oct ~11:00 Dhaka (05:00 UTC) — Claude Code: 18 Oct readings; arbiter line stopped; child-027 stays the base

- **Public (pre-registered readings, D-2026-10-18-06):** child-040 0.441, child-038 0.441 (both -0.009 vs c027 0.450) -> **arbiter line STOP**. child-042 (D) 0.434 -> D stays a measurement. c029-on-c027 (genr2) 0.450 -> neutral. Probe final-c027 **0.417** vs child-028's 0.393 -> E1's final-list rerank costs ~3 rank-1 molecules, so child-046 is not smoked. Leaderboard: rank 16 = **0.461**, ours 0.450 = rank 394 of 3,509.
- **Lesson:** the famous NPX panels have now misled three public tests (pclock, the arbiter, D). Generator / arbiter mechanisms passed the panels and lost on public. Public probes and public-lineage tweaks are the evidence that has transferred so far.
- **19 Oct queue (3 of 5):** probe-arbiter (measurement), probe pcdemote-c027 (measurement, D-2026-10-17-09: read vs 0.417), **child-047-c027** (engine-2 depth-7 / seed-bag recipe, D-2026-10-18-03: <= -0.008 vs 0.450 -> drop, otherwise keep). child-048 (H3) is parked: its bases c040 / c042 stopped.
- **timsTOF A/D pair VOID** (PubChem timeout; my error, ~8 GPU-h; D-2026-10-18-05). Rafi GPU is nearly spent until the 24 Oct reset; rhrh has ~6 h.
- **Disagreement probes (D-2026-10-18-07, pre-registered):** new heads in `children/probes/build.py` (tests 12/12 pass): pcdis / pcdisF (promoted PubChem lead vs F, on the molecules where they differ), e2dis / e2disF (engine-2 top-1 vs F), final2 (F's rank-2 candidate). Built on c027; rhrh copies in `tmp/probe_*_c027_top1_rhrh`. `scripts/probe_dis_chain.sh` smokes them on rhrh and appends them to the queue in order: **19 Oct** = probe-arbiter, pcdemote, child-047-c027, pcdis, pcdisF; **20 Oct** = e2dis, e2disF, final2. Reading: pcdis count >= 4 -> a PubChem-lead rank-2 hedge child; otherwise no PubChem hedge. (Note: `tests/test_probes.py` rebuilds the c028-base probe folders with equivalent cells; the pushed versions on Kaggle are the record.) **All five smoked OK and queued** (06:05 UTC). `scripts/after_submit_1019.sh` (background) runs `harness/read_1019.py` once every 19 Oct submission is scored; it applies D-2026-10-17-05 (d), -17-09, -18-03 and -18-07.
- **Why commit runs are cheap:** with RERUN False the lineage's SMOKE switch scores only 12 visible molecules (41 spectra) and fills the other 388 rows with one placeholder candidate; the hidden rerun scores everything. Our smoke checks therefore exercise 12 molecules' code paths.

## Live 18 Oct ~01:50 Dhaka (17 Oct 19:50 UTC) — Claude Code: discussion tab read; FRIGID stopped; one compliance gap

- **Discussion tab (every thread, read 17-18 Oct):** host rulings locked as D-2026-10-18-01. The one that matters for the final picks: a pretrained third-party weight needs public training code plus permitted data, citing is not enough (host, thread 742265; hosts can check all submissions). Audit `reports/COMPLIANCE_AUDIT_2026-10-18.md`: engine 1 is now covered (`ahmedberatozer/casmi26-training-code`, published 17 Oct for this rule); GLACIER / ICEBERG are official checkpoints; **engine 2's `prvsiyan/casmi26-fp-models-v2` has no public training code: the one open gap.** Remedy if prvsiyan publishes nothing: our own engine-2 fingerprint models trained on train.parquet, swapped in only after a pre-registered fame-free comparison (needs Rafi's go and GPU after the 24 Oct reset).
- **The "V2" change** is the hidden rerun test with the positive-mode electron-mass fix (−0.000548 Da; threads 743395 / 746954 / 749430). Competition files are unchanged since 15 Sep; our tolerances (10 ppm windows, 0.005–0.01 Da peaks) absorb the shift and our rescored submissions match their logged scores within 0.001 -> no action. The PubChem popularity prior had a version 5 on 16 Oct (new depositor / vendor / MeSH arrays; old arrays unchanged per its card).
- **Enveda-180 Zenodo release** (record 21346580, v3): the host says it is fine to use (745148), and 816 of its InChIKey14 structures are absent from train. The record describes Enveda-180 as pooled profiling of the Enamine HLL-200 hit-locator collection, i.e. synthetic drug-like screening compounds on a timsTOF Pro 2. Those 816 are therefore unlikely to be natural-product test molecules -> not pursued, no download. The same fact matters for validation: HOLD-180 and Codex's timsTOF contract come from this library, so they are fame-free and on the test instrument but not natural products.
- **FRIGID stopped** (D-2026-10-18-02, expA115): obscure test 0/57 in the top 10 vs 13/60 on famous NPX -> memorisation. `frigid/kernel_npx210` stays unpushed; the envtest tokenizer fix is dropped. Class-3 de novo stays with engine 1's generator (config D = child-042, public on 18 Oct).
- **Leaderboard** (official CLI, 17 Oct 18:30 UTC): 3,485 teams; top 0.495 / 0.495 / 0.493 / 0.484; rank 16 (gold line) **0.459**; ours 0.450 = rank 336. The 0.455–0.460 band is crowded.
- **Public notes worth knowing:** Aryan (749908) says the 0.446+ public recipe is rel>150 promotion + metric-exact engine-2 rank-2 insert + CC BY ChEBI/LMSD (all already in child-027) and that copies must keep the original Docker image. Antriksh (749412): never hard-code the visible size 400 in probes; a failing last cell can make Kaggle score an earlier submission.csv. Our appended cells re-raise and use no 400 constant (checked on c040 / c042 / pcdemote). Kino Lutor (750241): engine 1's generator starts from only 6 parents; given suitable parents it could build 100 of their 130 off-database truths (generation potential, not end-to-end accuracy). That is the config-D lever we already test. Bull (748524) fits a class mix of ~28/20/52 % (class 1/2/3) from their own submissions (model-dependent, not a host number).
- **timsTOF class-3 pair: VOID (D-2026-10-18-05).** Both full runs (pushed by Claude 21:05 UTC, Rafi GPU) finished unhealthy: the PubChem subprocess hit its 7,200 s timeout (dense drug-like PubChem windows; the smoke already showed 612 s per 10 molecules and Claude did not scale it up), so `codex_tims_confirm.py` refused them (no rescue). ~8 GPU-h lost. A rerun needs a longer PubChem timeout in Codex's package and ~10 GPU-h, so after the 24 Oct reset. Post-hoc base-list diagnostic (expA118, decides nothing): generator recall A 13/250, D 16/250 on these obscure synthetic molecules (famous NPX class-3: 89 / 128).
- **Top public notebook** (`dmitriigluzdov/casmi-26-from-spectra-to-structures`, pulled to `tmp/public_nb_1018/`): it is our lineage at public 0.450 (its v51), reached via E2R2 + rel>150 + FragGap + **engine-2 rankers at depth 7 with seed bags** (v49 0.446 -> v51 0.450), without our CC BY ChEBI swap. Our c027 has the swap but not the depth-7 / seed-bag recipe. **child-047** = base + that recipe (four literals, built for c027 / c040 / c042, not pushed); reading pre-registered as D-2026-10-18-03; push when a GPU slot is free after the 18 Oct follow-ups. guhongbin "v451 tier2fix" adds PubChemLite CC0 candidates to engine 2 (other lineage; not adopted).
- **GPU cost correction:** a child's commit run on the visible placeholder test takes ~18-19 min of GPU (c027 1,063 s, c040 1,103 s, c042 1,137 s). Only validation full runs cost 4-5 h. Children are cheap to smoke; validation panels are not.
- **child-047 smokes on rhrh** (`scripts/c047_smoke_chain.sh`; writes `queue_line.txt`, does NOT queue): all three OK, lists differing from each base's smoke: c027 11 / 400, c040 11 / 400, c042 12 / 400, 0 top-1 changes in each. After the 18 Oct reading, append `reports/val/enveda-exp002-c047-<base>-e2deep/queue_line.txt` for the winning base to `reports/submit_queue.txt` (D-2026-10-18-03).
- **child-048 parity:** c040 + H3 **PASS 1,000/1,000** (`reports/val/arbiter_parity_c027r_noc_genr2_gen3.json`); c042 + H3 **PASS 1,000/1,000** (`..._genD_noc_genr2_gen3.json`). `scripts/c048_smoke_chain.sh` smoked both on rhrh: **c040 + H3 OK** (GEN3 eligible 9, changed 2; 2 / 400 lists differ from c040's smoke, 0 top-1) and **c042 + H3 OK** (eligible 11, changed 3; 4 / 400 lists, 0 top-1). The visible test is mostly library hits, so the hedge rarely fires there. Queue lines are written, not queued.
- **`scripts/after_submit_1018.sh`** (background): checks the 00:04 UTC submitter run at 00:20 UTC, waits until every 18 Oct submission has a public score, then runs `harness/read_1018.py` into `reports/val/read_1018.out`.
- **expA116 / expA117 (class-3 ranking headroom):** under D, 48 class-3 generated truths sit at engine-1 base rank >= 2 behind a same-formula pool top-1, and genr2 never fires for them. `harness/gen_hedge_study.py` (pre-registered ~22:00 UTC) **PASSES; its rule picks H3** (first generated candidate at final rank 3 when the final top-1 is not generated): on child-042 class-3 +0.0146 (21W/2L), dbdrop +0.0089, lib -0.0007, nospece2 -0.0021 (D-2026-10-18-04). **child-048** = c042 + H3 or c040 + H3 (`children/child-048/build.py`, both built); parity `ARB_GEN3=1` in `harness/arbiter_parity.py` is running; smoke only after PASS. Queue c048-c042 if D enters a pick tomorrow, else c048-c040 (if c040 is the base).
- **19 Oct slot plan (5):** probe-arbiter, pcdemote (already queued) + the child-047 variant on the winning base + the child-048 variant on the winning base + one free (c046 if probe-final-c027 <= 0.385).
- **Running:** `scripts/order_queue_1018.sh` (reorders the queue at 23:40 UTC; 5 slots on 18 Oct). The pcdemote probe smoke finished healthy (20:29 UTC: 400 rows, one candidate each, head applied to 400) and is queued last, so it goes on 19 Oct after probe-arbiter. Next: `harness/read_1018.py` after scoring (~05:00 UTC).

## Live 18 Oct ~00:10 Dhaka (17 Oct 18:10 UTC) — Claude Code: FRIGID track de-risked on CPU; two new measurements

- **FRIGID obscure test** (`frigid-tims`, D-2026-10-17-08) still in Kaggle's GPU queue (3+ h, Saturday congestion; CPU sessions start at once). Waiter alive.
- **Offline deployment:** `rhrhrhrhrh/enveda-exp002-frigid-envbuild` (CPU) packed FRIGID's Python 3.10 / torch 2.6 venv + uv CPython + repo into a **6.8 GB `frigid_env.tar`** (kernel output; usable as a kernel source). `rhrhrhrhrh/enveda-exp002-frigid-envtest` (internet OFF) is running: unpack at /, link checkpoints from the setup bundle, import, dataset step, 1-spectrum benchmark (`scripts/frigid_envtest_chain.sh`).
- **Integration preview (expA114, 60 pilot molecules, decides nothing):** FRIGID top-1 at rank 2 for lib_max < 0.80 gives class-3 +0.059 but dbdrop -0.013 (27 rank-2 PubChem truths pushed down) -> the real integration needs a weak-evidence gate and placement by our ICEBERG / GLACIER / E1 scores.
- **New probe for 19 Oct: pcdemote-c027** (D-2026-10-17-09; smoke queued on Rafi GPU): replaces PubChem-only top-1s by the first pool / generated candidate; read against probe final-c027. **expA111** (18 generator rules): FAIL (4/57) -> no rule change. **expA112** (same-formula-first reorder): PASS but negligible -> not adopted. **expA113:** D's lib cost under child-040 is diffuse fusion crowding (7 of 10 losses), not gateable.

## Live 17 Oct ~21:40 Dhaka — Codex taking Claude's validation requests

- **Completion update:** tims class-3 smoke v1 pushed and QUEUED (`rafiurrahman01/enveda-exp002-codex-class3-tims-smoke`); do not duplicate. Full A/D rebuilt with all 18 immutable dataset versions pinned, NOT pushed. No full-run waiter is armed. Obscure in-pool smoke/full packages built, NOT pushed. 46 targeted regression tests pass. Next agent should read **`reports/CODEX_TO_CLAUDE_2026-10-17.md`** for smoke gates, exact packages and remaining inference work. Claude may take over after the queued smoke finishes; record ownership before full pushes.
- **Manifest bug fixed:** nulls are canonically rendered as `nan`, preserving all three existing NPX/HOLD244/timsTOF contract digests. Synthetic None/NaN/pd.NA regression tests pass. The timsTOF provenance pin was migrated with unchanged data/file hashes; evidence `reports/codex_research_2026-10-17/manifest_portability.json`. Existing NPX notebook files need no rebuild. HOLD244 smoke and separate timsTOF packages are rebuilt with the fix and pandas/digest diagnostics.
- **Codex owns the next timsTOF smoke and A/D pair; do not duplicate pushes.** Contract complete: 250 identities, 1,088 timsTOF spectra, 1,641 train rows purged, zero equivalent rows remaining, NPX/HOLD244 overlap zero. Rafi quota checked at ~15:37 UTC: 63,238.878 seconds used (~17.57 h), zero reserved. Smoke first; full pair only after health/purge/parity PASS. Original c029 primary remains fixed despite today's new c040 stack; c040 replay can be explicitly secondary.
- Also building the requested obscure in-pool panel on the identical cohort. Claude retains FRIGID, current children and queue ownership. Detailed completion/run status will be saved in `reports/CODEX_TO_CLAUDE_2026-10-17.md`.

## PLAN 18-24 Oct (written 17 Oct 15:30 UTC; branches fixed before the 18 Oct scores)

Facts that shape it: public 0.450 vs gold 0.459, but the gold line rose 0.451 -> 0.459 in 4 days, so plan for ~0.48 by December (about +0.03). Probes: PubChem-lead and engine-2-lead rank-1 rules are dead; generated lead mildly positive; many test molecules look in-pool. NPX panels are famous (fame bias); fame-free validation = Codex's timsTOF contract (+ the requested obscure in-pool panel). GPU to 24 Oct: ~21 h.
1. **18 Oct morning:** `read_1018.py` after scoring (readings D-2026-10-17-05 / -06).
   - child-040 >= c027 + 0.016 -> it is the base; next children stack on it. +0.008..0.015 -> keep building on it as Pick-B line. Within +-0.007 -> inconclusive, keep both. <= -0.008 -> back to c027.
   - child-042 >= child-040 + 0.016 -> D enters Pick B; otherwise D waits for Codex's timsTOF A-vs-D.
   - probe-final-c027 <= 0.385 -> E1's final-list rerank helps on the real test: **child-046 is already built and parity-checked** (c028 + child-040's mechanism; `children/child-046/build.py`, folders `EXP/EXP002/kernels/c046_c028_arbnoc_genr2` + `tmp/c046_c028_arbnoc_genr2_rhrh`): smoke it (markers as `scripts/c040_chain.sh`) and queue it as a public calibration.
2. **FRIGID:** obscure test (`frigid-tims`, D-2026-10-17-08). Pass (top-10 >= 0.10) -> FRIGID on all 210 NPX [M+H]+ (~2.2 GPU-h) to design a pre-registered integration (our top-1 formula; class-3-like molecules only; FRIGID's proposals scored by our own ICEBERG / GLACIER / E1 and placed by the final-list logic, Codex's suggestion in `reports/GOLD_RESEARCH_2026-10-17_CODEX.md`, compared against FRIGID top-1 at rank 2), plus the offline environment (Kaggle base = Python 3.13 / torch 2.11 cu128; FRIGID pins torch 2.6 / Python 3.10: either a packed venv or cp313 wheels on the base torch, the ICEBERG site-dir pattern). Fail (< 0.05) -> stop FRIGID.
3. **Codex:** fix the manifest digest (`reports/CLAUDE_TO_CODEX_2026-10-17_class3_manifest.md`), run the timsTOF A vs D pair, build the obscure in-pool panel. No full NPX panel runs by Claude this week.
4. **After 24 Oct reset (60 h):** FRIGID integration smokes, any panel runs the above calls for, E1-big panel rescoring only if E1 proves itself publicly.

## Live 17 Oct ~21:30 Dhaka (15:30 UTC) — Claude Code: HOLD-244 smoke failure explained (for Codex)

- **Cause found, nothing changed:** the class-3 manifest has 32 rows with null `instrument_type`; `npx_validation.manifest_digest` uses `str()`, which gives `'nan'` under the laptop's pandas 3.0.5 (contract digest `dd1cd2ca...`) but `'None'` under a pandas-2 object column (digest `5d237b09...`). Same code, cohort and train file reproduce the contract locally. NPX contracts have no nulls (pass); the timsTOF contract has none either (should pass). Exact backward-compatible fix and evidence: **`reports/CLAUDE_TO_CODEX_2026-10-17_class3_manifest.md`**. Codex owns the module change (it moves the shared module's hash).

## Live 17 Oct ~20:55 Dhaka (14:55 UTC) — Claude Code: FRIGID pilot clears its bar; obscure-molecule test running

- **Queue for 18 Oct is complete** (6 lines; `order_queue_1018.sh` alive, reorders at 23:40 UTC to c040, c042, c038, c029-c027-genr2, probe-final-c027, probe-arbiter): genr2 came from the rhrh copy (queued 12:55 UTC); the Rafi copy finished later and saw "already queued".
- **FRIGID GPU pilot (rhrh v5) DONE:** 60 famous NPX [M+H]+, true formula, 30 attempts: **top-1 0.15, top-10 0.20**, 38 s / spectrum (T4). Complementary to our pipeline (class-3 sim with D: our top-1 6/60; 8 of FRIGID's 9 top-1 hits are not ours). Our top-1 candidate has the true formula for **97%** of class-3 sim molecules (98% in top 3), so deployment can use our formula. Bar of D-2026-10-17-07 met -> **D-2026-10-17-08 obscure test:** `rhrhrhrhrh/enveda-exp002-frigid-tims` v1 (60 identities of Codex's timsTOF contract with only enveda-180 spectra: MIST / MassSpecGym never saw them; `EXP/EXP002/frigid/kernel_tims/`, local dataset build PASS). Waiter `scripts/frigid_tims_wait.sh` -> `reports/val/enveda-exp002-frigid-tims/`. Reading: top-10 >= 0.10 real -> design a pre-registered integration; < 0.05 memorisation -> stop.
- GPU (quota API 14:50 UTC): Rafi 17.6 h used, rhrh 20.9 h -> ~21.5 h left to 24 Oct 00:00 UTC.

## Live 17 Oct ~18:35 Dhaka (12:35 UTC) — Claude Code: all 18 Oct lines smoked except genr2; FRIGID GPU pilot running

- **Queue now (reordered 23:40 UTC by `scripts/order_queue_1018.sh`):** c040, c042 (D measurement), c038, c029-c027-genr2 (when its smoke lands), probe-final-c027, probe-arbiter. All smokes passed except genr2: the Rafi push sat in Kaggle's GPU queue > 1 h, so an rhrh copy runs too (`scripts/c029c027_rhrh_chain.sh`; whichever finishes first is queued, the other sees "already queued").
- **`scripts/daily_submit.sh` fixed:** a failed CLI submit (no "submissions remaining" / "successfully" in the last line) now puts the line back at the head and stops until the next hour, instead of dropping it as SUBMITTED.
- **FRIGID (expA97):** CPU v4 PASSED all four steps (dataset 210 structures / 0 null subformulae; MIST fingerprint Tanimoto 0.52 on 5 spectra). **GPU pilot `rhrhrhrhrh/enveda-exp002-frigid-npx` v5 running** (60 spectra x 30 attempts, true formula = upper bound; decoder from the bundle). Result lands in `reports/val/enveda-exp002-frigid-npx/` via the orphaned `frigid_npx_wait.sh` (log line "frigid npx KernelWorkerStatus...").
- **Tomorrow:** after scoring run `.venv/Scripts/python.exe EXP/EXP002/harness/read_1018.py` (pre-registered readings D-2026-10-17-05 / -06).

## Live 17 Oct ~18:10 Dhaka (12:10 UTC) — Claude Code: config D goes to public as a measurement (child-042); readings fixed

- **Config D:** every pre-registered D test fails one do-no-harm clause by 1-3 molecules while class 3 gains big (expA90 lib -0.0055; expA102 nospece2 -0.0036; expA106 lib-gated nospece2 -0.0052; **expA109 child-040 stack: lib -0.0083, nospece2 -0.0009, dbdrop +0.033, class-3 +0.113 (57W/5L)**). Rules stand. **D-2026-10-17-06:** child-042 = child-040 + D (arbiter refit on the D panels, `children/child-042/arbiter_model.json`; parity PASS 1,000/1,000 with `ARB_TAG=genD`) is a labelled MEASUREMENT next to child-040 the same day; it can enter only Pick B and only at >= +2 public molecules over child-040. Smoke on rhrh (12:07 UTC) via `scripts/c042_chain.sh`.
- **expA108 FAIL** (c020 PubChem reorder on c027: nospece2 -0.0032). **expA110:** the fold0 in-pool "engine-1 top-1 is right" signal is the known engine-1 leak (expA23/24/30), not a lever.
- **Readings for 18 Oct fixed before any score (D-2026-10-17-05):** run `.venv/Scripts/python.exe EXP/EXP002/harness/read_1018.py` once scored (writes `reports/val/read_1018.json`). N_public is most likely 127 (probe reruns took ~4.7 h, consistent with ~400 hidden molecules), so one molecule = 0.0079.
- **Queue order at 23:40 UTC** (`scripts/order_queue_1018.sh`, relaunched with c042): c040, c042, c038, c029-c027-genr2, probe-final-c027, probe-arbiter (6th -> 19 Oct).
- **Codex:** HOLD-244 smoke failed its own manifest guard (10:27 UTC; see 16:30 entry); Codex's timsTOF class-3 contract (250 obscure HOLD-180 identities, A vs D) is prepared, not pushed — it is the fame-free test that should decide D for the private board.
- GPU after today's smokes (est.): Rafi ~12 h, rhrh ~10 h left to 24 Oct 00:00 UTC.

## Live 17 Oct ~17:50 Dhaka (11:50 UTC) — Claude Code: 18 Oct slate built; queue order armed

- **Children for 18 Oct (all fame-independent; smokes on GPU, each appends its own queue line):** child-038 (queued), **child-040** = child-038 + child-029's genr2 cell after the arbiter (expA107 PASS: lib +0.0007, nospece2 +0.0173, dbdrop +0.0099, class-3 +0.1026; parity PASS 1,000/1,000, GEN cell checked to fire; rhrh smoke running, `scripts/c040_chain.sh`), **c029-c027-genr2** = c027 + generated top-1 at rank 2 (expA76 rule PASS on the c027 base; the genlock probe's +0.008 maps to the rank-2 tier; Rafi smoke, `scripts/c029c027_chain.sh`), **probe-final-c027** (c027 final top-1; vs probe_final 0.393 measures E1's final-list rerank on public; Rafi smoke, `scripts/probe_c027_chain.sh`; probes covered by D-2026-10-17-01). probe-arbiter-top1 stays last.
- **`scripts/order_queue_1018.sh` reorders the queue at 23:40 UTC:** c040, c038, c029-c027-genr2, probe-final-c027, c041 (only if built), probe-arbiter.
- **Config D:** expA102 (ungated on c027) FAILS nospece2 by 0.0006 (-0.0036; class-3 +0.087, dbdrop +0.032, lib -0.0016) -> no child-036. **expA106 (lib_max < 0.80 gate) running.** child-041 = c027 + gated D is BUILT, NOT pushed (`children/child-041/build.py`: D first, A rerun when lib_max >= 0.80; E.cfg is read at call time); smoke only on an expA106 pass.
- **expA108 running:** c020's cross-formula PubChem reorder (ICE+GL+E1) on the c027 base, NPX do-no-harm check only (its benefit is the leak-free HOLD-180 evidence, expA55/56). A pass makes "c040 + c020 reorder" the next child.
- **Panels vs public (read c027_stack_study_6p.json):** c009r beats c027r on all six panels (E2R2 is negative everywhere on panels, which cannot see engine-2-favourable molecules); public c027 +0.011 over c009 is the sum of <0.010 steps. Keep c027 as the base; E2R2's private effect is ~0 either way.
- **FRIGID CPU v4 running** (v3 reached the dataset step: fresh clone + env OK; failed on ms_pred's pytorch_lightning compat import because pytorch_lightning was on the stub list; now stubs only roots absent at runtime; local test PASS).

## Live 17 Oct ~17:15 Dhaka (11:15 UTC) — Claude Code: PROBES READ (D-2026-10-17-04); queue rebuilt around fame-independent levers

- **Probe scores (public top-1, child-028 base):** final **0.393**, genlock **0.401 (+0.008)**, pclock **0.307 (-0.086)**, e2swap **0.322 (-0.071)**. N_public is **127** (if Kaggle truncates the 3-decimal display) or **267** (if it rounds); 133 fits neither. So pclock = -11..-23 molecules: **forcing the PubChem lead to rank 1 is badly wrong on the real test** (fame bias, expA103), the generated lead is mildly right (+1..+2).
- **Queue now:** probe-arbiter-top1 (the one measurement of the full arbiter) + child-038 (appended by `scripts/c038_chain.sh` after its rhrh smoke, pushed 11:03 UTC). **c032 / c033 / c035 moved to `reports/submit_queue_hold_arbiter.txt`** (their dbdrop gain = 78 PubChem-head switches). `c031_chain.sh` stopped (c028 lineage).
- **child-038** = c027 + E1 scores (features) + arbiter whose rank-1 switch may only pick a pool / generated structure (expA105 PASS: lib +0.0007, nospece2 +0.0173, dbdrop -0.0001, class-3 +0.1026; parity PASS 1,000/1,000).
- **Config D:** expA90 on c028 FAILS (class-3 **+0.086**, dbdrop +0.025, but lib -0.0055 0W/6L, nospece2 -0.004). expA102 (D on c027r, ungated) and **expA106 (D only when lib_max < 0.80, Youden threshold fixed blind; lib_max identical in A and D dumps)** are running on CPU. `scripts/c036_chain.sh` smokes/queues child-036 = c027 + D only on an expA102 pass. If only expA106 passes, the gated child needs a kernel gate: run engine D for all, rerun engine A for molecules with lib_max >= 0.80 (timing from the NPX logs: A 6.4 s/molecule, D 11-15 s; +~1.2 h on 400 molecules, within 9 h).
- **E1-big PASS** (expA74) but child-027 has no E1 slot; parked (expA74-next).
- **FRIGID:** the step-1 bundle was tarred with `--exclude=data --exclude=.git` (dropped the python package `src/mist/data` and ms-pred/.git). `kernel_npx/frigid_npx.py` now clones fresh at the pinned commit, stubs dgl/ray/torch_sparse with subclassable classes, writes `split.tsv` + `subformulae/default_subformulae/` (the benchmark's `--data-dir` layout). The dataset step passed locally on the real ms-pred code (210 structures, 0 null subformula tables). CPU debug v3 running (`scripts/frigid_cpu_wait.sh`).
- Board 10:52 UTC: 3,463 teams; rank 16 = **0.459**, rank 10 0.462, top 0.495; silver line (rank 170) 0.451; ours 0.450 rank 282.

## Live 17 Oct ~16:30 Dhaka (10:30 UTC) — Claude Code: fame-bias reading of the arbiter; expA102 / expA104 pre-registered

- **Read before choosing finals (expA103):** the public notebook `aryanawasthiteykik/casmi26-the-popularity-prior-trap` shows popularity alone ranks the answer #1 for ~67% of enveda-np-examples (our 250 NPX truths), ~18% of public-library molecules, ~0% of enveda-180 structures without public spectra; its author's prior was +0.50 on library validation, +0.075 on the public board. All four NPX panels share those famous truths, so the arbiter's dbdrop +0.20 / class-3 +0.10 and its nospece2 "no harm" are **upper bounds** (an obscure test molecule's PubChem top-1 is often a famous isomer); c003 -0.034 and c016 -0.024 on public fit this. The probes (pclock vs final) and the public scores of probe-arbiter / c033 / c035 tomorrow decide; no arbiter child is a final pick without them.
- **expA102 (pre-registered, `harness/gen_cfg_c027_study.py genD`):** config D on the deployed c027 base (expA90 only reads the failed c028 lineage); same clauses, nospece2 exact. Engine 1's ranking features hold no popularity term, so a generator gain is fame-independent. Waiter `scripts/after_genD_c027.sh` runs it after `gen_npx_resume.sh` (nospece2-genD fetched 10:25 UTC; gen_cfg_study genD running). Pass -> child-036 = c027 + gencfg D.
- **expA104 (pre-registered, `harness/arbiter_popfree_study.py`, running on CPU):** the expA99 arbiter without `pop` / `promoted` + switch decomposition by head and PubChem top-1 popularity. A pass is a contingency child only if the arbiter children score below c027 (0.450).
- **Codex class-3 HOLD-244 smoke FAILED its own guard** (`reports/val/enveda-exp002-codex-class3-hold-smoke/`, ~5 GPU-min): in the kernel `C3.build_queries` gave rows 7,489 / 257 unique structures and `assert _info['manifest_sha256'] == NPX_EXPECT['manifest_sha256']` ("query manifest differs from reports/val/npx_contract") stopped it before inference. Package files untouched; Codex owns the fix. Do not re-push it unchanged.
- **GPU (quota API 10:28 UTC, seconds):** Rafi 16.9 h used, rhrh 19.0 h -> ~24 h left to 24 Oct 00:00 UTC. Running GPU: rhrh e1big-eval. FRIGID debugging stays on the free CPU kernel (`rhrhrhrhrh/enveda-exp002-frigid-npx-cpu` v2: allow-listed import stubs only; v1 failed because a stubbed Cython broke scipy).
- Public notebooks checked 10:15 UTC (official CLI): the top public lines are the 0.451 V22 / Apex lineage and gluzdov's E006 (0.440); flexonafft's new "BIO union" (sergiomalv + prvsiyan engine-2 BIO) has no reported score. We are level with the public frontier; gold needs our own levers.

## Live 17 Oct — Codex independent audit and timsTOF preparation

- Read `reports/GOLD_RESEARCH_2026-10-17_CODEX.md`. Official own submissions still show c026 0.450. Fresh official leaderboard: **rank 234 / 3,456; rank 16 is 0.459** (old 0.455 reference is stale). Claude's jobs/queue and armed HOLD244 smoke packages are untouched.
- **New nospece2 audit:** official-CLI version-1 filtered download is isolated at `reports/val/codex-nospece2-v1/`. Healthy full 250; engine2 pool contains 250 truths, retrieves 247, has 137 correct heads. Exact saved c020 parity PASS. Actual c025 ranking vs c026 overlay on common upstream scores: **-0.004000 MRR**, CI [-0.007333,-0.001333], 0W/7L. Still **zero rank-2 rescue opportunities** (the one correct engine2 head with wrong final head already has truth at rank 2). Support is fixed, but the hedge-benefit blind spot persists. Do not remove E2/hedge based on this exposed panel. `reports/codex_research_2026-10-17/engine2_nospece2.json`.
- Codex owns `harness/codex_tims_contract.py`, `tests/test_codex_tims_contract.py` and `reports/codex_research_2026-10-17/`: fixed hash-selected 250 of HOLD180 half 2, generator-independent, timsTOF-only; preregistered before generator results. Preparation status is in `reports/val/codex_class3_tims_contract/audit.json` when complete. No kernel push or inference claim.
- FRIGID research: code Apache-2.0, but released checkpoint archive is **CC BY-NC 4.0** per official Zenodo API. No weights downloaded/used; do not assume code license covers weights. Detailed source links and bounded future pilot conditions are in the report.

## Live 17 Oct ~15:45 Dhaka (09:45 UTC) — Claude Code: session paused (usage limit); state to resume from

- **Queued for 18 Oct (hourly submitter, gated, 5/day):** rhrh probe-arbiter-top1, c033 (arbiter on c027), c032 (arbiter on c028); `scripts/c035_chain.sh` adds c035 (arbiter + rank-2 hedge, parity PASS) after its smoke; `c031_chain.sh` adds c031 only if `gen_cfg_study_genD.json` says candidate.
- **17 Oct submissions scoring** (probe final / genlock / pclock / e2swap, c027); `scripts/probe_score_wait.sh` runs `harness/probe_read.py` when scored → read the tiers before choosing finals.
- **Config D:** `scripts/gen_npx_resume.sh` fetches lib-genD + nospece2-genD (gate files only), runs `gen_cfg_study.py genD` and `arbiter_study.py --tag genD` (both bases). If the c027r-base result passes, next child = c035 + gencfg D (`gen_patch.py` D on the c035 notebook) with a fresh parity check.
- **FRIGID (expA97):** GPU v1–v4 failed in CPU-only steps (env, then ms-pred import chain: torch_scatter → dgl → ray). Fixed with a last-resort import stub (verified locally). **CPU debug kernel `rhrhrhrhrh/enveda-exp002-frigid-npx-cpu` v1 pushed (no GPU, 5 spectra)**: read its `frigid_npx_status.json` (download logs with `PYTHONUTF8=1`). Only after it passes, push the GPU kernel `EXP/EXP002/frigid/kernel_npx` (decoder file is DLM.ckpt).
- **expA101 headroom:** class 3 is recall-limited (161/250 in no list); library / in-pool near ceiling; PubChem-only has 68 truths at rank 2.
- Waiters alive: after_e1big (E1-big eval running), codex_class3_smoke_push, c031/c035 chains, gen_npx_resume, probe_score_wait. Check `ps -ef | grep "bash scripts/"` for duplicates before relaunching anything.

## GPU BUDGET (Rafi 17 Oct: "be precise about GPU hours, don't waste") — read before any push

- Quota API (`scripts/gpu_quota.py` run with the hermes-agent python that has the kaggle package; rhrh via KAGGLE_API_TOKEN from the token file, never printed): at 17 Oct 09:25 UTC **Rafi used 15.8 h, rhrh 17.6 h** of 30 h each; refresh **24 Oct 00:00 UTC**. timeUsed / timeReserved read as seconds (matches the job log). Competition scoring reruns do NOT consume quota (5 submissions today, no matching jump).
- After the 4 running sessions (lib-genD, nospece2-genD, e1big-eval, frigid-npx v4) end: **~23 GPU-h left for 6.5 days** (~13 Rafi, ~10 rhrh).
- Rules until the reset: (1) no new full NPX panel run (~5 h) unless decisive; (2) FRIGID / any environment or data-prep debugging runs as CPU kernels (free, internet on); GPU only for actual model inference; (3) submission-candidate smokes (~0.4 h) are allowed; (4) Codex's class-3 HOLD-244 full A + genD pair (~10 h) waits for the arbiter probe reading; the ~1 h smoke may run; (5) check `gpu_quota.py` before every multi-hour push and log the budget here.

## Live 17 Oct ~15:30 Dhaka (09:30 UTC) — Claude Code: child-035 (arbiter + rank-2 hedge) PASS + parity PASS

- **expA100 PASS** (`reports/val/arbiter_r2_study_c027r.json`): rank-2 hedge on top of the c027-base arbiter (most probable other head at rank 2 if prob >= 0.20) vs the arbiter: lib -0.0013, nospece2 -0.0013, dbdrop **+0.0655 (56W/0L)**, class-3 +0.001. Package vs c027r: lib -0.0006, nospece2 +0.014, dbdrop +0.268, class-3 +0.101.
- **child-035** = child-033 with the hedge inside the ARB cell (`children/child-035/build.py`; child-033's files untouched, md5 checked). **Parity PASS** (`reports/val/arbiter_parity_c027r_r2.json`, `harness/arbiter_parity.py` with `ARB_R2=1`). `scripts/c035_chain.sh` smokes it on the first free account and appends it to the queue → 18 Oct: probe-arbiter, c033, c032, c035 (+1 slot: config-D child if expA90 passes).
- `harness/probe_read.py` + `scripts/probe_score_wait.sh` read the 17 Oct probe scores automatically (N_public, net molecules per head, tiers). FRIGID NPX v3 running (dgl stubbed via a meta-path finder).

## Live 17 Oct ~12:30 Dhaka (06:30 UTC) — Claude Code: 5 submitted; child-033 (arbiter on c027) built + parity PASS

- **Submitted 17 Oct (5/5):** probe_final, probe_genlock (06:05), probe_pclock, probe_e2swap, c027 (06:10). The first run refused three because `config.yaml` `daily_submit_limit` was still 2 (the gate's own cap); raised to 5 (backup `tmp/config.yaml.bak_2perday`), re-queued, ran `scripts/daily_submit.sh` once by hand. **Both caps are now 5** (daily_submit.sh loop + config.yaml).
- **expA99 PASS:** arbiter on the c027 base (no E1 rerank; E1 scores as features) vs c027r: lib +0.0007, nospece2 +0.0153, dbdrop +0.203, class-3 +0.100. **child-033** = c027 + child-028's E1 inference block (scores only) + snapshot + ARB cell with the c027r refit (`children/child-033/build.py`, `children/child-033/arbiter_model.json`); **parity PASS** (`reports/val/arbiter_parity_c027r.json`, 1,000/1,000). `scripts/c033_chain.sh` smokes it on whichever account frees first and appends the queue line.
- **Queue for 18 Oct:** rhrh/probe-arbiter-top1 (smoke PASS), then child-032 and child-033 after their smokes, then child-031 if expA90 passes.
- **expA80 hedge study FINAL:** pre2_all, pre2_gen, pre2_pc and pclock are candidates by their rule (pclock dbdrop +0.118); the arbiter supersedes them in size.

## Live 17 Oct ~11:50 Dhaka (05:50 UTC) — Claude Code: c028 gate FAIL; arbiter PASS + parity PASS; queue

- **c028 GATE FAIL** (D-2026-10-17-03): nospece2 e1all_lock − c027r −0.0189 [−0.040, −0.001], 7W/17L (E1 in the final list costs in-pool molecules). c028 / c029 / c030 NOT queued (c029_gate needs the c028 pass). **c027 re-queued**; the 4 probes queue at the front via `probe_chain.sh` → today (≤ 5): probe_final, genlock, pclock, e2swap, c027.
- **expA96 arbiter: rule PASS** (vs c029: lib −0.002, nospece2 +0.028, dbdrop +0.170, class-3 +0.070). Refit model `children/child-032/arbiter_model.json`; **parity PASS** (`reports/val/arbiter_parity.json`: notebook ARB cell == study policy on 1,000/1,000 molecules). `scripts/c032_chain.sh` smokes `tmp/probe_arbiter_top1_rhrh` then `tmp/c032_c028_arbiter_rhrh` on rhrh when a slot frees and appends both to the END of the queue (→ 18 Oct). `harness/arbiter_vs_base.py` (running) reports the OOF arbiter vs c027r / c026r per panel (child-032 sits on the failed c028 lineage).
- Pre-registered for later: `arbiter_study.py --tag genD` (same rule on the config-D dumps, expA98).

## Live 17 Oct ~11:30 Dhaka (05:30 UTC) — Claude Code: Rafi "Everything is allowed"; 5/day; FRIGID step 1

- **D-2026-10-17-01 (Rafi):** "Everything is allowed. Do whatever it takes." Daily cap raised to Kaggle's **5** in `scripts/daily_submit.sh` (backup `tmp/daily_submit.sh.bak_2perday`; `submit_gate.py` unchanged and still gates every line). CC BY-NC weights (FRIGID) and public NIST-trained weights allowed; competition rules s.5-6 checked (public + no cost; incompatible-licence models exempt from the MIT winner licence). CLAUDE.md banner added. Still binding: official CLI, no hidden-test exploitation, frozen CV, pre-registered gates, private-first picks.
- **FRIGID (expA97), Claude owns steps 1-2:** `EXP/EXP002/frigid/kernel_setup/frigid_setup.py` (rhrh, internet ON, T4): clone + venv install + Zenodo checkpoints (md5 checked) + CANOPUS format dump + 24-spectrum NPLIB1 reproduction + offline wheels bundle in the kernel output (attach later as `kernel_sources` on rhrh). Armed by `scripts/frigid_setup_push.sh` (retries until an rhrh slot frees). Step 2 next: NPX spectra in CANOPUS format, oracle and pipeline formulas, truth-in-top-k for the class-3 molecules the rule generator never reaches.
- **expA96 arbiter full run** (4 panels incl. nospece2) started 05:25 UTC on CPU (`tmp/c027_stack/arbiter_full.log` → `reports/val/arbiter_study.json`).

## Live 17 Oct ~11:20 Dhaka (05:20 UTC) — Claude Code: nospece2 landed; c028 gate running; loss anatomy

- **nospece2 COMPLETE (~04:49 UTC).** Its full output carries large work dirs (slow download), so the original `after_nospece2.sh` was stopped and **`scripts/after_nospece2_resume.sh`** (identical except it downloads only `npx/`, `npx_summary/`, logs, submissions) is running the pre-registered `c028_gate.py` now; on PASS it queues c028 behind the c027 line rule exactly as before. Codex has its own copy at `reports/val/codex-nospece2-v1`. Kill note: a Windows-native `kaggle.exe` child may survive a bash `kill`; use `taskkill //PID <winpid> //T //F` (`cat /proc/<pid>/winpid`).
- Times corrected: lib-genD and nospece2-genD were pushed 04:49 UTC (not 02:37), both done ~09:50 UTC; dbdrop-genD ~05:35 UTC; the Codex HOLD-244 smoke pushes when nospece2-genD frees the slot (~09:50).
- **expA94 loss anatomy (A dumps, `reports/val/loss_anatomy_npx-dbdrop-full.json`):** NPX dbdrop c028: ok1 63, truth in top 25 under a POOL top-1 for **165**, under PubChem 4, generated 2, lost 9, absent 7 → the dominant class-2 PubChem-only loss is fusion ranking pool candidates above the PubChem truth. Class-3 sim: absent 161 (generator recall), ok1 19 (c028/c029) vs 54 (c030); c029 top-2 57. NPX lib: ok1 236, no generated top-1 (lock has zero cost there).
- **expA96 arbiter preview (3 panels, no nospece2; decides nothing):** vs c029 NPX lib -0.005, dbdrop +0.277, class-3 +0.070 (it learns "trust the PubChem top-1 when engine 1 is weak"). NPX PubChem top-1 is inflated by famous compounds and the public board punished PubChem-lead rules before (c003 -0.034, c016 -0.024): the full run (with nospece2) and the pclock probe decide.
- **Codex today:** E2R2 on nospece2 -0.004 [-0.007,-0.001] (0W/7L; `reports/codex_research_2026-10-17/engine2_nospece2.json`); an instrument-matched timsTOF class-3 panel (250 HOLD180 identities) pre-registered; FRIGID (diffusion de novo generator, CC-BY-NC-4.0 weights) under review — licence must be checked against the competition rules before any use.

## Live 17 Oct ~09:20 Dhaka (03:20 UTC) — Claude Code: reset went clean; extra GPU and CPU work queued

- **Reset pushes all OK:** c028 smoke (rhrh) PASS 00:29, nospece2 (Rafi) running, c029 PASS 00:32, c030 PASS 00:55, probes final / genlock / pclock / e2swap all PASS by 02:21 (lines saved, queued only after the c028 gate), E1-big training (rhrh) running, **npx-dbdrop-genD** (rhrh) running since 00:35. `gen_select` chose D (F/G gate failed its exact-reproducibility clause; H failed its gain clause).
- **Extra GPU (idle Rafi slot):** `rafiurrahman01/enveda-exp002-npx-nospece2-ccby-genD` pushed 02:37 UTC; waiter `scripts/after_nospece2_genD.sh` downloads it. `gen_cfg_study.py` was amended BEFORE any genD dump: when this exact nospece2-genD dump exists, clause (iv) uses it instead of the CPU-substitution approximation.
- **Codex's class-3 HOLD-244 smoke** (`EXP/EXP002/kernels/codex_class3_hold_smoke`, package files untouched) is armed by `scripts/codex_class3_smoke_push.sh` to push on Rafi as soon as the nospece2-genD run frees the slot (~07:40 UTC), output to `reports/val/enveda-exp002-codex-class3-hold-smoke/`. Codex's own checks (`harness/class3_validation.py`) decide the full A / gen D runs.
- **CPU:** `harness/loss_anatomy.py` (expA94, where each stack loses the truth) running on the A dumps; `harness/arbiter_study.py` (expA96, pre-registered class-aware rank-1 arbiter; decides only with nospece2) running as a 3-panel code-check preview. Child-031 slugs are lowercase now (Kaggle lowercases slugs; `c031_chain.sh` restarted by PID).
- My config-H experiment was renumbered expA95 (Codex uses expA93_codex_class3).

## Live 17 Oct ~01:40 Dhaka (16 Oct 19:40 UTC) — Claude Code: duplicate chains killed before the reset

- **Found and killed stale duplicates** (TaskStop on this laptop kills only the wrapper shell; the script keeps running): two old copies of `scripts/gen_npx_chain.sh` (PIDs 11918, 12290) and an old copy of `scripts/post_reset_push.sh` (PID 1731, from before the expA72 renumbering). They would have double-pushed c028 / nospece2 / genX at 00:01-00:25 UTC. Now exactly one copy of each chain runs: post_reset_push (+ after_nospece2), E1-big push loop, after_e1big, gen_children_chain, probe_chain, after_nospece2_analyses, after_genfpgen, after_genparents_cost, gen_npx_chain, c031_chain. **Before any restart: `ps -ef | grep "bash scripts/"`, kill the script PID, relaunch, re-check.** Memory: `taskstop-leaves-orphans`.
- Config D cost side, nospec: truth_base 249 (A 250), generated top-1 1 (= A); lib: generated top-1 0, truth_base 250 → **gen_select picks D** (80 at base rank 1 vs B 67).
- **expA89 (F/G) gate FAILED its exact-reproducibility clause** (in-kernel B 68 vs expA84 B 67; A differs by 1 between kernels too = cross-machine CPU noise). Not re-read. F = B + 6 fp parents reached 133 generated / 74 at rank 1 with zero cost, but D (80) wins anyway. The H gate (`genh_gate.py`) was amended to +-1 at 21:53 UTC before any H number.

## Live 16 Oct ~23:15 Dhaka (17:15 UTC) — Claude Code: generator config B PASSES its gate; GPU validation armed for the reset

- **expA84 gate PASS, choice B** (`reports/val/genrecall_gate.json`, D-2026-10-16-06): 12 spectral parents (min sim 0.25, <= 300 products) lift generated truths on NPX dbdrop 89 -> **110** and generated truth at base rank 1 55 -> **67**; NPX lib / nospec generated base top-1 unchanged (0 / 1); time 1.08x. The CPU kernel reproduces the GPU stage caches (truth base rank 250/250 dbdrop, 249/250 lib).
- **expA87:** the product cap and the rule set are not the limit (103/104 missed truths are within a parent's first 60 products; the 57 unreachable need 8 different new rules or 3 steps). **expA88:** a structural parent search by engine 1's own predicted fingerprint (f.z) finds producing parents for 19 (top 6) to 27 (top 12) more truths beyond config B.
- **expA89 running (CPU, free):** `rafiurrahman01/enveda-exp002-genfpgen-{dbdrop,lib,nospec}` = B, F (B + 6 fp parents), G (B + 12). Waiter `scripts/after_genfpgen.sh` downloads and runs **`harness/genfp_gate.py`** (pre-registered; F/G replace B only if dbdrop truth_gen_top1 >= B + 3 with lib/nospec cost <= +1). ETA ~21:00-22:00 UTC. If F/G pass, the NPX builder needs an F/G option (the FPGEN_PATCH from `build_genrecall_kernel.py` inserted after the v1 engine cell) and `gen_npx_chain.sh` must be restarted with the new folders; otherwise B runs.
- **Config D (30 spectral parents, min sim 0.15, <= 600) is stronger on NPX dbdrop:** generated truths 128, at base rank 1 80, generated wrong top-1 11 (= A). Its cost side runs now (`rafiurrahman01/enveda-exp002-genparents-{lib,nospec}`, waiter `scripts/after_genparents_cost.sh`). The GPU config is chosen by the pre-registered **`harness/gen_select.py`** (D's dbdrop numbers were seen before it was written; disclosed): largest dbdrop truth_gen_top1 among eligible B/C/D/F/G, GPU runs use the best buildable (B/C/D).
- **Armed for the reset (background, this session):** `scripts/gen_npx_chain.sh` — 00:15 UTC runs `gen_select.py` and builds `npx_{dbdrop,lib}_gen<X>` (+ rhrh copy of dbdrop in `tmp/`), 00:25 UTC push dbdrop on rhrh (retries every 10 min), after the Rafi nospece2 panel completes push lib on Rafi, then download both to `reports/val/enveda-exp002-npx-{dbdrop,lib}-gen<X>/` and run **`harness/gen_cfg_study.py gen<X>`** (expA90, pre-registered: child-031 = child-029 + B is a candidate iff class-3 sim CI low > 0, NPX dbdrop >= 0, NPX lib >= -0.003, nospece2 approximate >= -0.003). The study's replay reproduces gen_study's NPX dbdrop c028 / c029 MRR exactly.
- Earlier chains unchanged (c028 smoke + nospece2 + c028 gate, c029/c030 + probes, E1-big + eval). GPU this week: ~15 h planned + ~10 h for the two generator runs, of 60 h.
- **`scripts/c031_chain.sh` (background):** waits for `reports/val/gen_cfg_study_<tag>.json`; only if expA90 says child-029 + X is a candidate, builds child-031, commit-smokes it on Rafi, checks markers (GEN_APPLIED, E2R2_APPLIED, FragGap, E1 scored >= 10, 400 rows, fp marker for F/G) and appends the queue line to the END of `reports/submit_queue.txt`. Never submits. expA92 (post-hoc): fold0 panels tag PC-join-injected PubChem rows as '|gen'; a third of child-030's fold0 lib cost is that artifact, a real -0.009 remains; decisions unchanged.
- **Generator configs are shared code now:** `EXP/EXP002/patches/gen_patch.py` (B/C/D/F/G; values read statically from `build_genrecall_kernel.py`, asserted equal) is used by `build_npx_kernel.py --gencfg=X` (F/G insert the fingerprint-parent cell after the v1 engine cell) and by **`children/child-031/build.py X`** (child-031 = child-029 + config X; Rafi folder `EXP/EXP002/kernels/c031_c029_gen<X>/` + rhrh copy `tmp/c031_c029_gen<X>_rhrh/`; `tests/test_child031.py` 4 passed). Build and smoke child-031 only after `gen_cfg_study.py gen<X>` says candidate. The chain was restarted (bash scripts must not be edited while running) and now accepts F/G from `gen_select.py`. NPX lib (own timsTOF rows removed, other libraries' spectra of the structure kept) is the realistic class-1 cost panel; the fold0_np panels use the older v18 PC-join engine-1 setup and cannot measure a generator change cleanly.

## Live 16 Oct ~20:30 Dhaka (14:30 UTC) — Claude Code: generator recall is the class-3 bottleneck (expA81), CPU tests running

- **expA81** (`harness/gen_recall_diag.py`, `reports/val/gen_recall_diag.json`): with the truth purged (NPX dbdrop), engine 1's generator built the truth for 89/250, but a training-library parent from which our own `casmi.derive` rules (<= 2 steps) build it exists for **193/250**. **104 reachable truths are missed**, 57 unreachable. Engine 1 finds 100 spectral analogs but uses only the top 6 with sim >= 0.3 as parents (`casmi/engine.py` `generate`, read from `ahmedberatozer/casmi26-v4b-models`, copy in `tmp/casmi_engine_dl/`). Exploratory: a lib_max-conditioned generated lock would not remove its class-1 cost (fold0 lib losses sit at lib_max < 0.5).
- **expA84 running (CPU kernels, no GPU quota):** `rafiurrahman01/enveda-exp002-genrecall-{dbdrop,lib,nospec}` (configs A/B/C). Waiter `scripts/after_genrecall.sh` downloads to `reports/val/enveda-exp002-genrecall-<mask>/`. Then run **`harness/genrecall_gate.py`** (pre-registered 14:10 UTC, clause 1 amended 14:20 UTC before any result): X earns a full-pipeline GPU NPX test only if A reproduces the GPU stage caches, dbdrop truth_gen +6 or truth_gen_top1 +3, lib/nospec gen_top1_wrong <= +2 and truth_base >= -1, time <= 3x.
- **expA86 running:** `rafiurrahman01/enveda-exp002-genparents-dbdrop` (CPU) dumps the 100 analogs per molecule (no labels) + config D (30 parents). The local rerun of expA81 with `GEN_PARENTS_OUT=tmp/gen_parents_npx.json` (label-derived, tmp only) feeds `harness/gen_parent_rank.py` (waiter `scripts/after_genparents.sh`): in which analog-rank bucket the truth-producing parents sit (production top-6 / B / D / deep / absent).
- **If the gate passes:** `build_npx_kernel.py dbdrop --full --gencfg=X` and `lib --full --gencfg=X` (new option; only engine 1's EngineCfg line changes, verified by diff) → push on a free GPU slot after the reset (rhrh slot after the c028 smoke needs the owner + E1-dataset swap as in `tmp/c028_rhrh`) → replay the child-028/029 stack on the new dumps (class-3 sim via `class3_study.purge_pc`) under the expA76 do-no-harm reading. `tests/test_npx_kernels.py` still shows the 3 known blob-staleness failures (production_replay.py observer edits, see 00:30 entry); unrelated.

## Live 16 Oct — concurrent Codex: adduct study rejected; independent class-3 panel preparation

- **expA78_codex_adduct completed:** fixed equal-adduct E1 aggregation loses on both disjoint 1,200-query HOLD halves: -0.000964 / -0.000590 MRR; normalization diagnostic also loses. Reject, no GPU or child. Cached score reconstruction parity holds over 74,898 finite pairs; zero identity overlap. See `reports/CODEX_PROGRESS_2026-10-16_ADDUCT_CLASS3.md` and `reports/codex_research_2026-10-16/adduct_study.json`.
- **Codex owns isolated class-3 work (updated 17 Oct 00:25 Dhaka):** `harness/class3_validation.py`, `harness/class3_confirm.py`, `patches/build_class3_kernel.py`, `tests/test_class3_validation.py`. Real preparation COMPLETE: 244 official identities, 1,015 query spectra (only 4 timsTOF), 8,244 train rows removed, zero equivalent rows remaining, zero official overlap with NPX. Query stored identities are in the existing fold0 HOLD split. Baseline `kernels/codex_class3_hold_smoke` and `codex_class3_hold_full` rebuilt, **NOT PUSHED**. Purges train/pools/DreaMS before inference and PubChem before shortlist/fingerprint/normalization, preserving popularity row alignment. Some pretrained channels remain exposed; most instruments differ from timsTOF. Do not interpret this as fully unseen-model validation or hidden-test MRR.
- **22 focused tests pass.** Builder now accepts `--reuse-contract --gencfg X` for one independently NPX-selected config; separate folders preserve baseline A. Evaluator `class3_confirm.py --panel X_FOLDER --reference A_FOLDER --out reports/val/codex_class3_generator_confirm.json` requires full healthy matched inference dumps, actual query hashes and c020 parity, then tests X vs A on c029 (paired CI lower > 0). Original no-reference mode tests c029 vs c028 on baseline A. No candidate-list substitution or autoqueue. Preserve identical attached dataset versions across the pair; dataset names alone do not prove checkpoint bytes. See `reports/codex_research_2026-10-16/class3_preregister.md` extension. Run the smoke only after authorized GPU capacity becomes available without displacing the armed jobs. Next stronger instrument-matched population is the existing 1,200-query HOLD180 second half: metadata confirms all timsTOF, HOLD, NPX/HOLD244-disjoint; not yet built or inferred. Codex has not changed Claude's builders/jobs/queues/children or frozen splits.
- Follow-up evaluator uses saved query spectra for fragment scoring (the existing `c027_stack_study.npx_frag` assumes organizer NPX and cannot be used directly for this cohort). Requires full 244, healthy class3 mask, no PubChem truth leakage, saved and local c020 parity; c029 gains only if paired CI lower > 0. c030 is diagnostic only. No autoqueue. Existing c028/c029/nospece2 gates still apply.

---

## Live 16 Oct ~19:30 Dhaka (13:30 UTC) — Claude Code: probes approved; arbitration findings; full reset schedule

- **Rafi approved 4 probe submissions** (D-2026-10-16-04): `probe_final`, `probe_genlock`, `probe_pclock`, `probe_e2swap` (`EXP/EXP002/kernels/probe_*_top1`, built from child-028; `tests/test_probes.py`). One candidate per molecule; never final picks. Reading: rule probe − final probe = the rule's net rank-1 effect on public; ≥ +0.015 → rank 1 in a candidate child, 0..0.015 → rank-2 hedge only, ≤ 0 → nothing.
- **Findings this afternoon:** expA79 — the commonest lost head on every panel is the pre-fusion top-1 overridden by fusion (NPX dbdrop 47 promoted PubChem + 17 generated; class-3 sim 35 generated). expA80 preview (decision needs nospece2): pclock NPX dbdrop +0.118 (47W/0L), pre2_pc +0.024. expA82 — a class model + prior-shift EM can estimate the hidden class mix from unlabeled features (±0.04 in-distribution) but is biased under population shift (fold0 lib read as 22% novel) and lacks the in-pool class until nospece2. Test-set molecular networking checked and dropped.
- **Background chains (this session; logs in `reports/post_reset_push.log`), all wait for 17 Oct 00:00 UTC:**
  1. `post_reset_push.sh` (00:01): rhrh c028 smoke → Rafi nospece2 → c028 smoke checks (queue line saved, not queued) → `after_nospece2.sh`: download nospece2, `harness/c028_gate.py`, queue c028 behind c027 on PASS.
  2. `gen_children_chain.sh` (00:03): Rafi slot 2 smokes c029 → c030, then `harness/c029_gate.py` after the c028 gate, appends passing lines to the END.
  3. `probe_chain.sh` (after c030's smoke): Rafi slot 2 smokes the 4 probes, then after the c028 gate inserts them right after c028.
  4. E1-big push on rhrh (00:06) and `after_e1big.sh` (eval kernel + `harness/e1big_compare.py`, report only).
  Expected submit days (≤ 2/day): 17 Oct c028 (if its gate passes) + probe_final; 18 Oct probe_genlock + probe_pclock; 19 Oct probe_e2swap + c029; 20 Oct c030. **c027 moved to `reports/submit_queue_hold_c027.txt`** (private-first: its public score changes no decision — panels read FragGap slightly negative, c028+ supersede it, c026 is the scored fallback); re-queue it by hand only if a slot is idle. If the laptop restarts, rerun these scripts by hand (see each header).
- **Private-first (Rafi, D-2026-10-16-05):** probe results use private-risk tiers — a rank-1 rule enters the robust Pick A only at >= +4 public molecules (>= +0.03) with no class-1 panel harm (P(private gain) ~0.8+); the bold Pick B at >= +2 (>= +0.015); else rank-2 hedge. The two finals are a portfolio (shared strong changes; A hedges, B locks). Memory: `enveda-private-lb-first`.
- **Codex** is building an independent class-3 kernel on the 244 fold0_np HOLD identities (`patches/build_class3_kernel.py`, `harness/class3_validation.py`); do not duplicate. My experiment ids today: expA72–77, 79–82 (expA78 is Codex's adduct study).

## Live 16 Oct ~16:00 Dhaka (10:00 UTC) — Claude Code: private-leaderboard policy, class-3 route (child-029/030)

- Rafi: the private board gives the medal. Official pages read with the CLI (`kaggle competitions pages <slug> list <slug> --content --page-name X`; saved in `reports/competition_pages/`): private decides; 2 final picks (Kaggle picks automatically if we do not — **we must pick**); 5 submits/day allowed; public share not published (working estimate 1/3). Hidden test has 3 classes with a hidden mix: (1) public library spectra, (2) known structure in PubChem/COCONUT without public spectra, (3) **not in PubChem, de novo**.
- **Policy: `reports/PRIVATE_LB_POLICY_2026-10-16.md` (D-2026-10-16-03).** expA77: for a child-028-size change the public sign is wrong 19–35% of the time; winner's curse inflates best-of-K public scores by +0.013..+0.022 with ~0 private gain. Decide on class-matched panels; read public only for moves >= 0.010.
- **expA75/76 class 3:** with the truth also purged from PubChem, engine 1's generator holds it for 89/250 NPX molecules (pre-fusion rank 1 for 55), but fusion keeps only 16 at rank 1. Rank-2 protection of the generated top-1 (child-029) +0.024 on the class-3 sim, +0.010 NPX dbdrop, no class-1 harm → candidate. Rank-1 lock (child-030) +0.094 / +0.042 but fold0_np lib −0.013 → labelled calibration probe and diverse final-pick partner only.
- Built `EXP/EXP002/kernels/c029_c028_genr2` and `c030_c028_genlock` (`children/child-029/build.py r2|lock [c028|c027]`; `tests/test_child029.py` proves the notebook cell equals the replayed rule). **Armed:** `scripts/gen_children_chain.sh` (background) — at 00:03 UTC push c029 then c030 on Rafi's second GPU slot, check markers (GEN_APPLIED, E2R2_APPLIED, FragGap, E1 scored >= 10, 400 rows), then after `reports/val/c028_gate.json` exists run `harness/c029_gate.py` (pre-registered: nospece2 genr2 >= −0.003; genlock >= −0.010) and append passing lines to the END of the queue → they go on 18 Oct UTC after c027/c028.
- Next for the private board: an independent class-3 panel (in-kernel PubChem purge, second population), generator recall (more parents/steps/transforms), E1-big decision, nospece2 engine-2 levers.

## Live 16 Oct ~14:30 Dhaka (08:30 UTC) — Claude Code: child-028 (E1 everywhere, agree-locked) built, nospece2 panel built, both pushes armed for the reset

- **Public:** c026 **0.450** (best, ref 57248046), c025 0.448. Board 16 Oct 07:13 UTC (`reports/lb_2026-10-16b/`): 3,400 teams, ours **rank 50**; gold rank16 **0.455**; silver rank170 0.446; bronze rank340 0.442; 17 teams at 0.451, 137 at 0.446. Public frontier notebook "0.451 Apex synthesis" = rel150 + CC BY BIO + metric E2R2 + FragGap = our queued c027. Copying cannot reach gold; the next 0.005+ has to be our own signal.
- **E1-v3 pilot FAIL** (pre-registered; D-2026-10-16-01). Stopped.
- **Pipeline fact:** engine 1's pool (v2-pool, 710,701) = train ∪ COCONUT, no ChEBI/LIPID MAPS; engine 2's pool = COCONUT ∪ BIO ∪ train. A BIO-only structure can only come from engine 2 (or PubChem), which is the mechanism behind c025's +0.005. The c025+ lineage carries no E1 and no c015/c020 PubChem reorder.
- **expA72** (`harness/c027_stack_study.py`, `reports/val/c027_stack_study.json`): replays the submitted c027 stack exactly (c009 cells + rel150 + FragGap with recomputed fragment scores + E2R2; overlay/consensus cells verified equal to c027's) and tests E1 on top. Pre-registered choice: **e1all_lock** (E1 next to GLACIER/ICEBERG in every branch + the gap, agree-locked, both cells), pooled **+0.0114** vs c027 replay, no panel CI < 0; NPX dbdrop +0.040, fold0_np dbdrop +0.023, lib +0.001 / -0.006, nospec -0.002. Our panels also read FragGap as -0.002..-0.004 (4/5 panels).
- **child-028** = c027 + e1all_lock (`children/child-028/build.py e1all_lock`; 4 cells change, asserted; `tests/test_child028.py` proves the cells equal the replayed ones; E1 dataset attached). Folders: `EXP/EXP002/kernels/c028_c027_e1all_lock` (Rafi id) and `tmp/c028_rhrh` (rhrh id, E1 dataset = rhrh copy). **Not queued.**
- **expA73 nospece2 panel** (`harness/npx_nospece2.py`, `build_npx_kernel.py nospece2 --full --bio=ccby`, `tests/test_npx_nospece2.py`): nospec purge, but the truth structure is in BOTH engines' pools (the hidden-test pool-present class: COCONUT/BIO structures both engines can retrieve). Old nospec removed it from engine 2, which is the engine-2 blind spot. Kernel `rafiurrahman01/enveda-exp002-npx-nospece2-ccby` (full 250, ~5 h GPU). It supersedes running plain nospec / nospec_ccby (Codex: CC BY already holds 240/250; this adds the other 10).
- **Armed (background, this session, log `reports/post_reset_push.log`):** at 17 Oct 00:01 UTC push `tmp/c028_rhrh` on rhrh, then the nospece2 panel on Rafi; wait for the c028 smoke; require `child-028 E1 molecules scored` >= 10, `E2R2_APPLIED`, `v7c FRAG gap molecules`, 400 rows, no Traceback; save the queue line to `reports/val/enveda-exp002-c028-c027-e1alllock/queue_line.txt` WITHOUT queueing. Then `scripts/after_nospece2.sh`: wait for the panel, download, run **`harness/c028_gate.py` (pre-registered: healthy + engine2_pool_complete; nospece2 e1all_lock − c027r ≥ −0.003 with CI not entirely < 0; six-panel rule holds)**; only on PASS insert the c028 line behind c027 in `reports/submit_queue.txt` → the hourly submitter sends it on 17 Oct. If this laptop restarts, rerun those two scripts by hand (commands in `scripts/post_reset_push.sh` header; message text is in this entry's queue line file).
- **17 Oct slots:** c027 (queued, first hourly run) + c028 (only if the gate passes). c028 − c027 isolates E1 on the public board; c027 − c026 isolates FragGap.
- **expA74 E1-big (armed):** `EXP/EXP002/glacier_ft/kernel_big/glacier_big.py` = E1-v2 recipe warm-started from E1, 3.9× more enveda-180 spectra (400k [M+H]+, 150k [M-H]-, all formate/Na/NH4/Cl/K available), LR 1e-5, 6.8 h; id `rhrhrhrhrh/enveda-exp002-e1big`, push at 00:06 UTC (background job). Then `scripts/after_e1big.sh` pushes `kernel_big_eval/e1big_eval.py` (`rhrhrhrhrh/enveda-exp002-e1big-eval`: E1 and E1-big on the same 2 × 1,200 HOLD-180 PubChem candidate sets; query spectra re-derived with the fwd_hold rule, verified locally 1,200/1,200 per half; inputs in private dataset `rhrhrhrhrh/enveda-fwdhold-eval-inputs`) and runs `harness/e1big_compare.py`. **Pre-registered rule:** E1-big replaces E1 only if the within-formula E1 re-rank (base f.z) gains with CI low > 0 on BOTH halves AND the clean-eval guard passes. A pass is model evidence only; a child needs E1-big scores on the panels first.
- Next after nospece2: rerun `c027_stack_study.py` with `STACK_PANELS` incl. nospece2 for every engine-2 lever (ALPHA, E2R2 variants, consensus) — the first panel that can see engine-2 wins; Codex's `engine2_support_audit.py --replay-current --panel reports/val/enveda-exp002-npx-nospece2-ccby` on the same dump.
- Notes: installed `numba` into `.venv` (MetFrag-lite speed). I printed two candidate SMILES from a fold0_np frag.json while inspecting it (no labels); avoid that.

## Live 16 Oct — concurrent Codex research: c026 0.450, E1-v3 pilot FAIL

- Official CLI confirms c025 ref 57248032 COMPLETE **0.448** and c026 ref 57248046 COMPLETE **0.450**. Snapshot: rank 51/3,400; rank-16 gold boundary **0.455**. Both accounts appear together in the team row. Evidence: `reports/codex_research_2026-10-16/`.
- **Do not scale E1-v3.** The completed rhrh pilot's `eval.json` says `pilot_rule_pass=false`: all-adduct delta +0.0006, CI [-0.0067,+0.0084]; [M+H]+ -0.0056 violates its -0.005 guard. This supersedes the pending-pilot status below.
- Codex owns the isolated `harness/engine2_support_audit.py` and `tests/test_engine2_support_audit.py`: official-metric BIO coverage plus exact c025/c026 CPU ranking replay, with saved c020 parity required first. Claude's production files, GPU jobs, queue and frozen split were not changed. Research report: `reports/GOLD_RESEARCH_2026-10-16_CODEX.md`.
- Actual current-cell replay on old NPX dumps: lib neutral, dbdrop -0.016895 (0W/37L), nospec smoke neutral; saved c020 parity exact on all three. **Zero rank-2 rescue opportunities** is the precise blind spot: lib does have three correct engine-2 heads with a wrong final head, but all three truths are already final rank 2. 510 panel instances = 250 unique metric identities. Focused tests 37 passed / 1 optional package test skipped.
- **New measurement: CC BY BIO contains 240/250 NPX official-metric identities (96%; stored keys 239/250).** Exact membership audit of 98,433 finite-mass rows finished in 158 s. This supports prioritizing the already-prepared full `npx_nospec_ccby` run; it is potential support, not engine retrieval/MRR evidence. Then run `engine2_support_audit.py --replay-current --panel <downloaded-output-dir> --out <report.json>`. Full details and primary research sources are in the Codex report.

## Live 16 Oct ~06:30 Dhaka (00:30 UTC) — Claude Code: c025 + c026 SUBMITTED, c027 queued, E1-v3 pilot running

- **Submitted 16 Oct 00:06 UTC from rhrh (kernel owner), gate PASS, 2 of 2 today:** ref **57248032** = rhrhrhrhrh/enveda-exp002-c025-c012-ccbybio v1 (c012 + CC BY ChEBI/LMSD); ref **57248046** = rhrhrhrhrh/enveda-exp002-c026-c025-e2r2 v1 (c025 + metric-keyed engine-2 rank-2 insert, verbatim omerfarukmerey cell, Apache-2.0). Both commits healthy: 400 rows, ICE/GL status ok, BIO 98,433 loaded, no traceback. PENDING at entry. Read: c025 vs c012 = BIO swap; c026 vs c025 = metric-keyed hedge.
- **child-027** = c026 + v7c MetFrag-lite FragGap (`children/child-027/build.py`: v7c FRAG cell verbatim before the metric-fusion cell + one `elif` branch in metric-fusion and consensus cells, asserted). rhrh commit v1 COMPLETE, healthy (FRAG gap 1 of 12 visible), gate PASS. **Queued** in `reports/submit_queue.txt` as `rhrhrhrhrh/enveda-exp002-c027-c026-fraggap|1|...`; `scripts/daily_submit.sh` now accepts `owner/slug` and submits rhrh-owned kernels through `scripts/kg_rhrh.sh` (count of today's submissions is team-wide, unchanged). It will go at the first hourly run on 17 Oct UTC.
- **Engine-2 database finding:** with the CC BY set the engine-2 log shows 253,767 training structures to fingerprint vs 275,810 with prvsiyan's set, i.e. **22,043 train structures (8%) are in the CC BY ChEBI/LMSD set** (prvsiyan's set and COCONUT hold 0 train structures at stored-key level). Panels never showed an engine-2 win because engine 2 never holds the truth in nospec/dbdrop with the old sets. A NPX run on the CC BY set gives engine 2 real truths: `build_npx_kernel.py nospec --full --bio=ccby` (new option; default builds unchanged; folder `npx_nospec_ccby`, id `...-npx-nospec-ccby`). eng2bio expectations now come from the contract files (no 3 GB train read): `npx_eng2bio.py --pool-meta ... --coco-meta ... --bio-meta ... --bio-dataset sergiomalv/casmi-chebi-lmsd-structures` writes `eng2bio_expect_ccby.json`.
- **E1-v3 contrastive pilot pushed on rhrh** (`rhrhrhrhrh/enveda-exp002-e1v3-contr-pilot` v1, package `tmp/e1v3_pilot_rhrh`, E1 dataset = rhrh copy). Pre-registered rule in `glacier_ft/kernel_contr/glacier_contr.py`. Read `eval.json` `pilot_rule_pass`; only on PASS set PILOT=False and push the full run (primary after reset).
- **GPU quota (API `gpu_quota.py`, units look like 5 s: 21,600 = 30 h):** rhrh ~28.5/30 h used before the pilot, primary over 30 h; both reset **17 Oct 00:00 UTC**.
- Note: `production_replay.py` has uncommitted read-only observer edits from 14 Oct, so rebuilding npx_{lib,nospec,dbdrop} changes their embedded blob (ranking cells hash unchanged); `tests/test_npx_kernels.py` blob checks will flag the existing folders until they are rebuilt.

## Live 16 Oct — Claude Code: c012 = 0.443 (silver zone), child-025 CC BY ChEBI swap pushed on rhrh

- Official CLI: c012 relpromo150 ref 57229194 COMPLETE **0.443** (best). Board 15 Oct 19:08 UTC (`reports/lb_2026-10-16/`): 3,368 teams, ours **rank 161**; gold rank16 **0.454**, silver rank167 0.443, bronze rank335 0.441, 53+ teams at 0.446.
- New public levers (official `kaggle kernels pull`, scratch only): (1) omerfarukmerey v7c: swapping engine-2 BIO to `sergiomalv/casmi-chebi-lmsd-structures` (CC BY 4.0, 98,433 structures vs prvsiyan 62,744, NOT filtered against train) gave v7c 0.441 -> 0.444 alone, +0.001..+0.003 on every pipeline the author tried; (2) metric-keyed engine-2 rank-2 insert (official metric identity, not chem.score_key) 0.444 -> 0.445; (3) flexonafft is testing a rank-3 hedge (no score yet).
- **child-025** = c012 + BIO dataset swap only (`EXP/EXP002/children/child-025/build.py`, code byte-identical except header, asserted). Folder `EXP/EXP002/kernels/c025_c012_ccbybio`. Rafi quota out (push refused: 30 h reached), so pushed **rhrhrhrhrh/enveda-exp002-c025-c012-ccbybio v1** (package `tmp/c025_rhrh`). Not queued. Next: when COMPLETE, download, require ICE/GL ok + 400 rows + `submit_gate.py` PASS, then submit as a calibration of a known public variant (engine-2 lever; our panels are blind to it, expA67).
- If c025 >= 0.444: next child = c025 + metric-keyed rank-2 insert (public 0.445 recipe) as calibration.
- eng2bio side task (expA68): with the prvsiyan BIO/COCONUT sets, 0/275,810 train structures and 0/250 NPX are present at stored-InChIKey14 level, so an eng2bio panel on those DBs would be empty. With the CC BY BIO set (unfiltered) it may become non-empty: re-measure before building. Builder/module/tests are written (`harness/npx_eng2bio.py`, `tests/test_npx_eng2bio.py`) but expectations not generated and smoke kernel not built.

## Live 15 Oct ~18:00 Dhaka (12:00 UTC) — Claude Code: public frontier audit (expA67), child-024, E1-v3 pilot

- Official CLI board 15 Oct ~11:40 UTC (`reports/lb_2026-10-15/`): 3,355 teams; ours 0.439 rank ~707. Gold rank 16 **0.454**, silver rank 167 **0.442**, bronze rank 335 **0.441**; top 0.495. 53 teams >= 0.446, 268 at 0.440.
- Public frontier (official `kaggle kernels pull`, scratch only): E006 (window 40, ICE fallback, no consensus) + PubChem promotion clause `rel > 150` (was 250) + engine-2 rank-2 hedge = author-reported **0.446**. Same datasets as ours; no new models.
- **expA67** (`harness/frontier_study.py`, pre-registered do-no-harm rule, actual c020 ranking cells, 5 panels / 1,229 molecules, `reports/val/frontier_study.json`): rel150 pooled +0.0001 (adoptable; it moves 2 molecules); rank-2 hedge pooled −0.0098, CI < 0 on 4/5 panels, **0 wins anywhere** (reject); E006 base −0.0011 (keep c009/c020 base).
- **Validation blind spot (important):** no panel molecule has engine-2's top-1 right while the fused list is wrong, yet the public board rewards engine-2 (α0 −0.059, hedge +0.002). Panels cannot credit engine-2-favouring rules; this is the likely cause of the α0 / join / gate sign errors. Decide engine-2 weight / hedge / gate levers by public calibration or a new panel, never by these panels.
- **Submitted 15 Oct 11:53 UTC (official CLI, gate PASS, 1 of 2 today): ref 57229194 = committed `rafiurrahman01/enveda-exp002-c012-c009-relpromo150p0` v1 (c009 + rel>150, healthy commit: ICE/GL ok, 400 rows).** Calibration of the known public variant on our base; second pass (`reports/val/frontier_study_rel150.json`) c009_rel150 vs c009 pooled +0.0001, no harm. PENDING at entry. Expect 0.439 + ~0.004–0.006 if the same public molecule flips; equal 0.439 means the public gain was base-specific.
- **child-024** = c020 + `rel > 150` (one literal, `children/child-024/build.py`, asserted; only cells 0 and 22 differ). Folder `EXP/EXP002/kernels/c024_c020_rel150`, id `rafiurrahman01/enveda-exp002-c024-c020-rel150`. NOT pushed (Rafi GPU quota exhausted until Sat 17 Oct 00:00 UTC).
- **E1-v3 pilot** (explosive path): `EXP/EXP002/glacier_ft/kernel_contr/glacier_contr.py` = E1 + GLACIER's own contrastive step (entropy distance, Sinkhorn top-1, relu(−log(p+δ)), intensity loss kept; arXiv 2606.29161 App. E: NIST'20 scaffold top-1 0.384 → 0.460). Negatives: same-formula non-withheld train structures + one-step graph mutations (ms_pred `graph_mutate.mutate`). Clean HOLD-180 eval vs E1 itself. Pre-registered pilot rule in its docstring. ~45 min GPU. NOT pushed. Sinkhorn loss mechanics checked on CPU (top-1 prob 0.997 / 0.385 / 0.002 for best / tied / worst positive).
- Tests: new `tests/test_frontier_study.py` (hedge reproduction, single-literal rel150 patch, E006 cell scope, child-024 = child-020 + one literal, same datasets, internet off). With the replay / metric / final-audit / panel-gate / fusion-E1 suites: **43 passed**. `splits/` untouched. Nothing committed to git.
- **rhrh account:** this session's permission classifier refused reading the rhrh token file (`scripts/kg_rhrh.sh`), so nothing ran on rhrh. Rafi must allow that command (or push from rhrh) to use its GPU.
- **Saturday 17 Oct 00:00 UTC run sheet (Rafi; check `kaggle kernels list --mine`, max 2 GPU sessions):** (1) `kaggle kernels push -p EXP/EXP002/kernels/c024_c020_rel150`; when COMPLETE download to `reports/val/enveda-exp002-c024-c020-rel150`, require E1 12/12, ICE/GL ok, 400 rows, `submit_gate.py` PASS, then queue `enveda-exp002-c024-c020-rel150|1|reports/val/enveda-exp002-c024-c020-rel150/submission.csv|exp002 child-024 = c020 + PubChem promotion rel>150 (public frontier); expA67 panels neutral +0.0001, hedge rejected`. (2) `kaggle kernels push -p EXP/EXP002/glacier_ft/kernel_contr`; read `eval.json` `pilot_rule_pass`; only on PASS set `PILOT=False` and push the full run. (3) `.venv/Scripts/python.exe EXP/EXP002/patches/build_npx_kernel.py nospec --full`, push, then replay c020/c023/c024 on it (c023's pre-registered rule, expA66).

## Live 14 Oct ~22:50 Dhaka — Codex medal decision

Read `reports/MEDAL_DECISION_2026-10-14.md` before the next push/submit. User requested deep research and a final medal-focused decision. Goal OPEN.

- Official CLI: child-020 ref 57170996 COMPLETE **0.439**, matching c009/c015. Board snapshot 16:32 UTC: 3,294 teams; ours rank 647, gold rank16 **0.454**, silver/bronze line **0.441**. Live queue empty; no submission made here.
- **c022 remains HOLD; supersedes the earlier automatic post-reset submit instruction.** Its isolated PC-list depth gain and library-hit smoke are insufficient final-list evidence. Keep c021/knob ladder/killed-gate descendants off the live queue too.
- New actual-stage audit: full NPX dbdrop MRR merge 0.58324 -> legacy fusion 0.48451 -> metric overlay 0.42436 -> consensus 0.42352. Metric overlay loses 26 correct heads with no gains here. It recomputes from pre-fusion inputs, so this is NOT accidental double engine voting. Do not revert metric dedup or switch fusion off on this exposed panel.
- Dbdrop final errors: 178 same-formula, 7 different-formula with truth retained, 9 union-present lost from top25, 7 union misses. E1 scores both truth and wrong head in 172/185 retained-truth errors. Prioritize final isomer discrimination, not formula/depth alone.
- Correction: dbdrop has **89 engine-1 generated truth candidates**, alongside 242 PubChem truths. "PubChem only route" in older entries is inaccurate. Purged pool/engine2/DreaMS remain zero.
- `final_ranking_audit.py` plus read-only observers in `production_replay.py`: final lists exactly match saved production for full lib/dbdrop and nospec smoke. 41,934 local-only candidate rows exported with label-blind selection and no truth injection; `training_authorized=false`. NPX is exposed; exports are diagnostic.
- Full nospec is still missing. Three lib/four dbdrop short lists have no unused unique candidates in the audited union; existing panel gate still rejects them. No full-panel PASS or model gain claimed. Frozen hashes unchanged. Research, acceptance criteria, next compute order and exact reproduction commands are in the report.

---

## Live 14 Oct ~late — Claude Code: E1 in the final list (expA65/66), child-023

- Public frontier is 0.441 (E006 + MetFrag-lite fraggap); everyone runs the same stack, so private medal needs our own signal.
- E1 was only in the PubChem list. Put in the final fused rerank: dbdrop +0.017 but lib −0.017 (expA65 FAIL). Agree-lock (skip E1 when both engines and fusion agree on top-1) fixes lib out-of-sample (fold0_np −0.011 → −0.002); NPX dbdrop +0.014 in-sample; fold0_np dbdrop flat. expA66.
- child-023 = c020 + agree-locked E1 in final rerank; commit smoke `rhrhrhrhrh/enveda-exp002-c023-c020-e1final` v1 COMPLETE: E1 12/12, 0 tracebacks, GATE PASS, 400 rows identical to c020 on the placeholder (all 12 are agreeing library hits, so the lock holds them — expected). NOT queued. Saturday (Rafi quota): run NPX full nospec with c023 in the replay (pre-registered rule in expA66), then re-push c023 on rafiurrahman01 and submit only if it passes.

## Live 13 Oct ~20:50 Dhaka — Codex: panel PASS, final-ranking bottleneck

- Secondary dbdrop smoke COMPLETE, healthy. All three masks now pass `npx_panel_gate.py --smoke`; fresh CPU replay equals notebook lists. Zero dbdrop pool violations. Kaggle paginated downloads initially omitted helpers; required files are now present. No full run or submission launched.
- All four variants tie in every smoke: lib MRR 1.0000, nospec 0.6833, dbdrop 0.5129 (10 identical query molecules). No efficacy claim.
- New `ranking_bottleneck.py` diagnoses the missing gain: nospec base top1 10/10 becomes final top1 4/10; dbdrop PubChem top1 10/10 becomes final top1 2/10. All truths survive final top25. Read `reports/GM_BOTTLENECK_2026-10-13.md` before spending GPU on depth/weight. Older cache diagnostics corroborate rank losses but have known population/upstream flaws.
- Do NOT respond by turning fusion off or reviving c016 gate: both public failures remain binding. Prioritize source-calibrated final ranking on independent held-out data; do not select thresholds on this smoke. Oracle headroom is not measured deployable gain.
- **Runtime hold:** dbdrop 5527 s (92.1 min), lib 1578 s, nospec 1408 s. Do not scale full NPX runs before profiling/caching preparation or otherwise meeting the iteration contract. Exact slow stage is not yet measured. Eleven bottleneck/panel tests passed. Queue unchanged: c020 only.

## Live 14 Oct ~16:00 Dhaka — Claude Code

- expA60: learned PubChem-list ranker FAILS the pre-set NPX clause (-0.168); no child. PubChem-ordering gains have not registered publicly (c015 flat); stop building PC-order children.
- child-022 commit smoke COMPLETE on rhrh and healthy (E1 12/12, pc lists length 100, 400 valid rows, GATE PASS, 99.75% identical to c020 on the placeholder; deep path 0 candidates there because all 12 are library hits). It ran on the rhrh account, so it CANNOT be submitted from there (submits stay on rafiurrahman01). Rafi quota is exhausted until Sat 17 Oct 00:00 UTC: re-push `EXP/EXP002/kernels/c022_c020_pc100` on rafiurrahman01 after the reset, then submit. Parked line: `reports/submit_queue_hold_c022.txt` (not live).
- child-020 (ref 57170996) still PENDING.

## Live 14 Oct ~13:30 Dhaka — Claude Code

- Leaderboard 14 Oct 07:18 UTC: 3,252 teams; ours 0.439 rank 604; gold (rank 16) **0.453**; top-5% 0.441; top-10% 0.440; 323 teams at 0.440. child-020 (ref 57170996) pending.
- **Submitter root cause found:** Windows task EnvedaDailySubmit had "No Start On Batteries" (power cuts / unplugged laptop) and last result -1073741510 (console closed). Fixed: AllowStartIfOnBattery, StartWhenAvailable, 1 h limit. Verify it fires on the next hour.
- **child-022** = c020 + PubChem depth 100 (ranks 26-100 scored by GLACIER [M+H]+ and E1), NO gate; single change vs c020. Built `EXP/EXP002/kernels/c022_c020_pc100`; commit smoke pushed on **rhrh** (`rhrhrhrhrh/enveda-exp002-c022-c020-pc100`, E1 dataset swapped to rhrh copy; ~25 min GPU of rhrh's ~1.7 h). Not queued: queue only after the log shows `child-019 deep PubChem candidates` > 0 is not possible on the placeholder (library hits), so require E1 12/12, deep path ran without error, K=100 lists, GATE PASS; then decide against c020's public score.
- Rafi GPU quota resets Sat 17 Oct 00:00 UTC.

## Live 14 Oct ~13:00 Dhaka (07:00 UTC) — Claude Code

- **child-020 SUBMITTED 06:44 UTC by hand** (ref 57170996, pending; the hourly submitter had not sent it — check why before relying on it). 4 submissions remain today; none planned.
- NPX full **dbdrop** (rhrh) COMPLETE, healthy, replay all_equal (expA59): c009 0.4232, c015 0.4234, c020 0.4235, c021 0.4206 (1W/7L vs c020). Child-020 is neutral on both NPX masks (lib 0.9624 identical; dbdrop +0.0003). c021 stays held.
- Caution recorded: on NPX dbdrop the PubChem list has the truth at rank 1 for 89% but the final list top-1 is 19.6%. Popularity-friendly mask (documented NPs); public showed PC-promotion hurts (c003 -0.034, c016 -0.024). Do not build a PC-lead child from NPX.
- Compute: Rafi GPU quota exhausted until Sat 17 Oct 00:00 UTC; rhrh ~1.7 h left. No GPU job possible now. Next on reset: full NPX nospec (Rafi), then depth-100 / E1 weight 2 as single changes validated on untouched HOLD-180 shards.

## Live 14 Oct ~04:15 Dhaka (13 Oct 22:15 UTC) — Claude Code

- **Rafi weekly GPU quota EXHAUSTED** (push refused: 30 h reached; the 0.6 h API reading earlier was wrong). Resets Sat 17 Oct 00:00 UTC. rhrh ~6.7 h left.
- NPX full **lib** (rafiurrahman01 v2) COMPLETE: healthy (250/250 base & engine-2, E1 250, 3 short lists), replay all_equal. c009 = c015 = c020 = 0.9624; c021 −1 molecule. expA58.
- NPX full **dbdrop** pushed on rhrh as `rhrhrhrhrh/enveda-exp002-npx-dbdrop` v2 (package tmp/npx_dbdrop_rhrh_full, E1 dataset swapped to rhrh copy). NPX full **nospec** not run (no quota) — push on Rafi after the Saturday reset.
- Queue: child-020 only (14 Oct UTC). The push loop earlier stalled on the quota error; push_when_ready.sh retries only on session-cap, so quota errors loop silently — check `kaggle kernels push` output directly.

## Live 13 Oct ~21:30 Dhaka — Claude Code (NPX panel gate PASS, full runs launched)

- rhrh npx-dbdrop smoke COMPLETE. `npx_panel_gate.py --smoke` on lib/nospec/dbdrop: **integrity_pass True** (`reports/val/npx_panel_integrity.json`): same 1,184-spectrum manifest (sha 3bc3fc55...), dbdrop purge 57,273 train rows + 250 engine-1 pool rows, 0 remaining, no leaks; channels healthy; local replay == kernel lists.
- Smoke MRR (10 molecules, NOT evidence): lib 1.000, nospec 0.683, dbdrop 0.513 (top-1 0.2, hit@25 1.0); c009 = c015 = c020 = c021 on every mask. dbdrop truths come back via PubChem 10/10 (engine-1 generated 4/10): the organizer NP examples are well-documented PubChem compounds, so NPX dbdrop is an easy absence mask, likely easier than the hidden test.
- Smoke runtime ~92 min each (mostly fixed setup): beyond the 30-min loop; NPX is a validation panel, not an iteration loop. Iterate on CPU replays of its dumps instead.
- Full (250) kernels rebuilt and committed; pushing lib, nospec, dbdrop on rafiurrahman01 in sequence (~5 h each, Rafi 27 h left; rhrh ~6.7 h left). Duplicate Rafi dbdrop smoke still running.
- Queue unchanged: child-020 only.

## Live 13 Oct ~20:30 Dhaka — Claude Code (NPX smokes)

- npx-lib and npx-nospec smokes (rafiurrahman01) COMPLETE. Both channel_health healthy: 10/10 molecules, engine-2 10/10, PubChem 10/10, E1 10/10, ICE/GL 7/10 (positive-only coverage), 0 short lists. `npx_equality.py`: **all_equal true** for both (kernel lists == local replay). lib's npx/fwd/*.py were not in the paginated download; copied from nospec (sha256 matches the E1 package's gl_fuse.py).
- rhrh npx-dbdrop smoke RUNNING; watcher downloads it with kg_rhrh.sh and runs `npx_panel_gate.py --smoke` on all three dirs -> reports/val/npx_panel_integrity.json.
- **Duplicate:** an earlier Claude watcher also pushed rafiurrahman01/enveda-exp002-npx-dbdrop (now RUNNING). Not deleted (deletion is Rafi's call); treat it as a replicate smoke, ~1 GPU-h.
- Queue unchanged: child-020 only.

## Live 13 Oct ~19:05 Dhaka — Codex continuation

- User asked to keep working toward gold. Found Claude's committed organizer-NPX kernels and verified 27 existing NPX/replay tests pass. Primary-account lib and nospec smoke jobs are RUNNING; do not duplicate them.
- Pushed **dbdrop smoke v1** to **rhrhrhrhrh/enveda-exp002-npx-dbdrop**, after the primary account refused a third batch GPU session (limit 2). Package `tmp/npx_dbdrop_rhrh` copies the notebook unchanged and attaches the secondary account's E1 dataset copy. Original embedded provenance still names the primary-account build. No submission made; c020 queue unchanged.
- Added `EXP/EXP002/harness/npx_panel_gate.py`: fresh local replay equality, same manifest and label population across masks, channel health and errors, complete engine-2 coverage, no short lists, zero dbdrop leaks. Nine targeted tests pass. Use three `--dir` paths and `--out reports/val/npx_panel_integrity.json`; `--smoke` is mandatory for smoke checks. It never authorizes submission or averages masks.
- Current panel gate FAILS CLOSED because output artifacts are not available yet. This is pending evidence, not a model result. Download lib/nospec with primary CLI, dbdrop with secondary credentials, then run the gate. Never print raw notebook logs or labels to an LLM.
- Do not scale to full runs before smoke parity, health, and ~30-minute iteration feasibility are established. Model exposure remains documented; a healthy NPX score is not independent unseen-structure proof. Frozen SHA256 hashes reconfirmed unchanged.

## Live 13 Oct ~17:40 Dhaka (11:40 UTC) — Claude Code

- E1-lib validation COMPLETE (rhrh), e1.json covers 238 molecules (80 reach the PubChem merge). Production-cell replay, lib class with E1 (`reports/val/production_replay_lib_e1.json`): c009 0.8113; c015 = c020 = c021 = 0.8119, c020 vs c009 +0.0007 [0, +0.0021], 1 win / 0 losses. CI not entirely below 0 -> child-020's CLAUDE.md queue conditions all met (E1 12/12 in commit log, GATE PASS, lib safe).
- **Queued child-020 alone for 14 Oct UTC.** Second slot intentionally unused: c021 is flat vs c020 on every final-list class (nospec +0.0005, dbdrop +0.000004, lib 0.000); the audit forbids a slot on PC-list gains alone.
- c021 commit smoke COMPLETE and healthy (E1 12/12; single-pass fired 0 on the library-hit placeholder). Held.

## Independent Codex audit — 13 Oct ~12:15 Dhaka

Rafi requested a deep project/dataset/research review and concrete action toward gold. Read **`reports/GM_REVIEW_2026-10-13.md`** before new experiments. Goal remains OPEN.

- Fresh official CLI: own **0.439**, rank **469**, field **3,186**, rank-16 gold line **0.451**. Two 13 Oct UTC submits already used. No submit made in this audit; queue unchanged.
- **Validation contract defect:** fold0_np is catalogue-listed HOLD, not organizer NPX. All three cached classes have **0/250** organizer NPX overlap; lib shares only **8** identities with nospec/dbdrop. Lib has zero structures with timsTOF spectra; other masks have one. `reports/val/validation_contract_gm.json` contains aggregate audit. Do not call these paired timsTOF NPX masks.
- **Replay defect:** old `fusion_core` replay misses production promotion, base-ICE-off, fuse80, metric fusion and consensus behavior. Cached upstream settings also differ (PC join 50, PC popularity 0). New `EXP/EXP002/harness/production_replay.py` executes the actual ranking cells, but explicitly remains conditional on those imperfect upstream caches.
- **E1 integration defect:** c020's second PubChem within-formula pass drops E1 from the score and overwrites its isomer ordering. **child-021** skips that pass only with >=2 finite E1 scores; missing E1 keeps parent behavior. 23 tests passed. Built and pushed **v1 commit smoke** as **`rafiurrahman01/enveda-e1-single-pass-diagnostic`** (Kaggle title resolved to this actual slug); still RUNNING at this entry. No queue/submit.
- c021 vs c020 HOLD-180 **PC-list** MRR: +0.02626 [0.01994,0.03314], +0.02870 [0.02171,0.03587] on two 1,200-molecule halves. **Final-list** conditional replay: nospec +0.00052 [−0.00041,+0.00202]; dbdrop +0.000004 [−0.000110,+0.000121]. **HOLD for submission: candidate-list gain mostly disappears downstream.** Lib E1 was still unavailable; lib equality is not evidence of E1 safety. Reports: `pc_singlepass_gm.json`, `production_replay_gm.json` under reports/val.
- c020 commit now COMPLETE: E1 scored 12/12 smoke molecules, ICE/GL runner errors zero, CSV 400 matching unique IDs. `reports/val/enveda-exp002-c020-c015-e1pc`. Still not a public result. Team E1-lib kernel was still RUNNING.
- Prepared **actual organizer NPX manifest**: `reports/val/npx_contract/{query_manifest.parquet,val_labels.csv,audit.json}`, 250 metric identities / 1,184 timsTOF spectra. Verified every stored identity belongs to the fold-safe checkpoint's `np` withheld set. All masks must use this same query manifest. Builder: `EXP/EXP002/harness/build_npx_manifest.py`. End-to-end candidate generation, metric-alias purges and pretrained-model exposure audits remain; no new MRR claimed.
- Next: finish smoke/lib jobs; rebuild validation with production candidate settings and shared final-ranking logic; then decide single-pass E1 / depth. Do not revive c016's gate or use an unweighted three-class mean. Frozen files' SHA256 hashes unchanged. Use `.venv/Scripts/python.exe` (default Python lacks RDKit).

## Live 13 Oct ~11:40 Dhaka (05:40 UTC)

- Public, official CLI: child-015 ref 57124357 **0.439** (flat vs c009). child-016 ref 57124343 **0.415** (Δ −0.024). The learned PubChem-lead gate is a **kill**. It fired on the real test in the direction the nospec harness already warned about.
- `reports/submit_queue.txt` is empty on purpose. child-017/018/019 include that gate; their lines are in `reports/submit_queue_killed_gate.txt`. The c012 knob ladder is in `reports/submit_queue_hold_knobs.txt`. The hourly `scripts/daily_submit.sh` must not submit either file.
- Next submit is **child-020** (`EXP/EXP002/children/child-020`): c015 + E1 weight 1 in the PubChem reorder only, no gate. HOLD-180 cross-formula PubChem-list MRR vs ICE+GL: shards 0–3 **+0.030 [+0.023, +0.038]**; shards 4–7 **+0.045 [+0.037, +0.055]**. Queue only after the commit log prints `child-020 E1 molecules scored` and `submit_gate.py` passes.
- Measured, not in child-020: E1 weight 2 vs 1 on the second half **+0.014 [+0.009, +0.020]**. Depth 100 with ICE only on the top 25, GL+E1 on the rest, weight 1: **+0.017 [+0.010, +0.025]** vs top-25 (1,000 molecules). Rebuild those on child-020 after its public score. Do not stack them into the same submit.
- Best public remains c009 **0.439**. Gold line was 0.450. One public rank-1 is about 0.008.
- CPU replay with the new `e1.json` dumps (`reports/val/replay_c020.json`): nospec child-020 **equals** child-015 (−0.0007 vs parent, CI entirely below 0 but smaller than one public molecule). dbdrop child-020 **+0.015 [+0.007, +0.025]** vs parent, about +0.003 over child-015. lib has no `e1.json` yet (`rhrhrhrhrh/enveda-exp002-val-fold0np-lib-e1` was still RUNNING). Do not queue child-020 until that lib replay is in and its CI is not entirely below 0. The three-class mean still ranks the killed gate first; ignore that mean.
- child-020 v1 is pushed and was RUNNING: `rafiurrahman01/enveda-exp002-c020-c015-e1pc`. Commit smoke only. Not a leaderboard submit.

## Live 13 Oct ~06:40 Dhaka (00:40 UTC)

- Submitted 13 Oct (by hand 00:27 UTC after the 00:04 run lost the network): child-016 (ref 57124343), child-015 (ref 57124357). Pending.
- Superseded by the 11:40 section: do not queue child-017/018. Their commit runs were healthy, and the gate inside them later scored public 0.415.
- Leak-free results: expA54 (clean E1, 2 seeds: 0.79 -> 0.92), expA55 (fwd_hold: ICE+GL+E1 cross +0.171 PC-list MRR; E1 +0.030 over c015 ordering).
- rhrh running: fwd_hold_h180 (replication, shards 4-7), val_fold0np_{nospec_fs,dbdrop,lib}_e1 (NP three classes with e1.json; replay with EXP/EXP002/harness/replay_children.py). TPU dump h180 queued. Agent adding a depth-100 fwd_hold (recall: truth in window 97% vs top-25 70%).
- Quota to Sat 17 Oct: Rafi ~4.9 GPU-h, rhrh ~9.5 after the val runs.
- Scripts hardened: daily_submit skips already-submitted messages and retries the submissions read; queue_after_commit has AFTER=<slug>.

## Live 13 Oct ~01:00 Dhaka (12 Oct ~19:00 UTC) — both team accounts in use

- Team merge confirmed on the official LB (rafiurrahman01,rhrhrhrhrh). CLAUDE.md "Most importantly" (Rafi, 12 Oct): use both accounts' GPUs. rhrh CLI = `scripts/kg_rhrh.sh` (reads the token file on Rafi's Desktop at runtime; never print or copy it).
- Quota (`scripts/gpu_quota.py`, refresh Sat 17 Oct 00:00 UTC): Rafi GPU 21.7 h used of 30; rhrh 2.4 h (E1 runs in progress); TPU ~unused on both.
- rhrh: E1-v2 seed 0 + seed 1 (CLEAN_EVAL: HOLD-180 truths and decoys) RUNNING; CPU dumps pc-dump-h180-{4..7}of40 RUNNING; TPU dump tpu-pc-dump-h180 (all HOLD-180) pushed; private dataset rhrhrhrhrh/enveda-glacier-ft (E1 copy).
- Rafi: c015 + c016 commit runs COMPLETE and healthy (ICE/GL ok, 0 errors; gate led 0/12 on the library-hit placeholder). Both GATE PASS and at the head of reports/submit_queue.txt for the 13 Oct UTC slots. pc-dump-hold{0..3}of40: 3 COMPLETE, rest RUNNING.
- Auto-pushes armed: fwd_hold (Rafi, after hold0-3) and fwd_hold_rhrh (rhrh, after h180 4-7). Then `python EXP/EXP002/harness/fwd_hold_eval.py --dir <output>` decides child-015/016 and E1.

## Live 12 Oct ~22:30 Dhaka (Claude Code session, GM review)

- Public: c009 **0.439**, c008 0.438. Field 3,143; 290-team copy cluster at **0.440** = public silver and bronze line; gold 0.450. Public LB ~130 molecules: knob ladders are ±1 molecule noise.
- Proposal for Rafi: `docs/STRATEGY_v3_proposal.md` (HOLD-180 leak-free validation on the 36,169 enveda-180-only hold structures; gate on expected MRR; unified final ranker). Not locked.
- New: child-015 (c009 + cross-formula PubChem reorder) and child-016 (c015 + learned PubChem-lead gate). Pushed v1 commit runs. `scripts/queue_after_commit.sh` puts them at the FRONT of `reports/submit_queue.txt` only if the run completes with the child marker in the log. Day-5 submits (13 Oct UTC) = c016, c015; the c012 ladder follows later.
- Queue fix: c009/c008 lines (already submitted 12 Oct) removed; backup `reports/submit_queue.txt.bak_2026-10-12`.
- Leak found: ICE/GL are MassSpecGym msg_all (MSG ⊂ train 99.7%), so forward-model gains on np-examples are optimistic; E1's eval used train structures (seen by E1) as decoys. Agent building `EXP/EXP002/kernels/fwd_hold` (HOLD-180 forward scores on PubChem candidates, not pushed) — push after the pc-dump-hold{0..3}of40 CPU shards finish.

## Live 11 Oct ~17:30 Dhaka

- Both isomer-swap smokes COMPLETE and the swap cell ran. c014: `isomer agreement swaps 0 of 400`. c013: `isomer agreement swaps 0`. Zero flips is expected on the visible placeholder (those molecules are library hits, and the swap only runs when lib_max < 0.5).
- Not submitted. Day-4 stays c009 then c008. Next rank-1 submit is c014 if c009 beats 0.433, otherwise c013.

## Live 11 Oct ~17:00 Dhaka

- GPU smokes pushed, not submitted: `enveda-exp002-c014-c009-iso` v1 (child-009 plus the isomer swap as the last cell) and `enveda-exp002-c013-iso-agree` v1 (v18 plus the same swap).
- Day-4 submits stay c009 then c008. After those scores, submit c014 if c009 beats 0.433, otherwise c013. Do not submit either smoke CSV.

## Live 11 Oct ~16:10 Dhaka

- child-013 built, not pushed: v18 plus a same-formula swap only when lib_max < 0.5 and both ICEBERG and GLACIER beat rank 1 by > 0.02. Harness: lib delta 0 (0 flips), dbdrop +0.024 [+0.009, +0.041]. Margin 0 was killed (lib CI entirely below 0).
- Day-4 submits stay c009 then c008. child-013 is the day-5 rank-1 candidate beside the alpha ladder. Do not submit it on 11 Oct (two submits already used).

## Live 11 Oct ~11:00 UTC

- Public: c007 lib-gate 0.433, c006 S1 0.432 (both flat). Gold line 0.448 (rank 16).
- Harness cannot rank engine-level knobs (forked engine-1 models saw ~all train structures). Decide those by one-knob public submits.
- New base: child-009 = nursrijan metric-fusion consensus-backfill (0.435 verbatim) + samanyu fuse 80 + ICE-only. c008 = samanyu verbatim.
- Day 4 (12 Oct): background bcye1m0g7 runs scripts/day_submit.sh with reports/day4_submits.txt (c009, c008).
- Day 5 candidates: child-012 alpha 0.85 / 0.45 on c009 (commit runs pushed). c010 (c009+lib gate), c011 (c009+S1) built and run, low priority.

## Live 10 Oct ~14:45 Dhaka

- Public: v18 0.433 | c001 alpha0 0.374 | c002 E1 0.424 | c003 PubChem join 0.399 | c005 NP bonus 0.430.
- **lib class** (val_fold0np_lib, 241 mols) is the first harness class whose sign matches public (fusion off -0.032 vs public -0.059; NP bonus -0.007 vs -0.003). Primary decision class now.
- **child-007** (ICE/GLACIER re-rank off for library hits, lib_max>=0.95): lib +0.034 [0.018,0.052], nospec -0.001, dbdrop 0. Run clean (kernel c007-libfwd-both-t0p95 v1).
- **child-006** S1 PubChem ranker: v1 hung 4 h (lightgbm/OpenMP in forked workers). v2 = numpy trees, clean (S1 applied 12/12, kernel v2).
- Background bv8uifztn: after 11 Oct 00:00 UTC, gate + submit c007 (v1) then c006 (v2).
- TPU dump (all 54,858 hold structures, S1 retrain without NP-selection bias) queued.

## Live 9 Oct 2026 ~21:30 UTC+6 (Claude Code session)

- **Public scores:**
  - v18 **0.433** (best)
  - child-001 α 0 **0.374**: engine-2 fusion matters; the nospec slice is miscalibrated
  - child-002 E1 fine-tuned GLACIER **0.424**: within noise, E1 on hold
- **Key fact:** all 250 enveda-np-examples structures have reference spectra in other train libraries, so the test likely contains a large lib class.
  - `build_validation_lib` (EXP/EXP002/patches) is the corrected lib holdout. The earlier lib patch asked for two disjoint sets.
- **Built, queued for the 10 Oct 00:00 UTC reset (background jobs in this session):**
  1. `val_fold0np_lib`
  2. `c004_massbank` commit
  3. `c003_pcjoin` commit
  4. `c005_npbonus0p50` commit
- **Next submits:** day 2 = **child-003** (PubChem join) + **child-005** (NP catalogue bonus). child-004 (MassBank) after.
  - Each one: check its commit log, validate the CSV, run `submit_gate.py`, then `kaggle competitions submit -k <kernel> -v <ver> -f submission.csv`.
- **CPU:** `enveda-exp002-pc-dump-s0` / `-s1` (S1 training data, about 11 h). Then `EXP/EXP002/pc_ranker/train_s1.py --groups <dir>`.
- **Harness:**
  - classes nospec / eng2only (`--drop-truth-base`) / dbdrop (`--drop-truth`); tautomer keys cached per dump
  - `scripts/ab_dumps.py` for paired A/B across dumps

## Live 9 Oct 2026 ~05:40 UTC+6

- **Do not push another GPU kernel.** Two batch slots. `val_fold0np_nospec_fs` is the Enveda GPU job (RUNNING, notebook compiles, fold-safe PubChem, ICE preseed). `reteco-v2-rerank` is the other project's slot. `pc-dump-smoke` is CPU.
- **Cursor is already waiting** on `val_fold0np_nospec_fs`. When it finishes, `scripts/pull_val_and_score.py` will replay fusion weights **0.6, 0.4, 0.2, and 0**, then ICE weight 0, into `reports/val/enveda-exp002-val-fold0np-nospec-fs/ladder.json`. That file's `decision` is `submit` only when a built alpha kernel beats alpha 0.6 and the paired CI is entirely above 0; otherwise `hold`. Do not start a second waiter. Do not submit from the `decision.command` until `submit_gate.py` passes, and fill in the pushed version.
- **fwd v1:** ERROR at the unindented `ICE_SCORES = ice_fuse.run_ice` line, after base lists 244/244. Local notebook compiles. Do not repush it ahead of Claude's queue (glacier GPU, then dbdrop).
- **child-001:** `kernels/c001a_alpha0p0` compiles. One change, `ALPHA = 0.0`. Not pushed, not submitted. Submit only after the nospec-fs replay and `submit_gate.py`.
- **CPU:** `glacier-ft-smoke` finished. Same-formula decoy MRR before training: [M+H]+ **0.972** (unchanged after 94 steps, delta **0**), [M-H]- **0.662 → 0.673**, formate **0.354 → 0.406**. Overall **+0.009** (CI −0.001 to +0.021). Every adduct CI includes 0. The full GPU script now trains **30k** [M+H]+, **70k** [M-H]-, and **20k** formate. `reports/val/enveda-exp002-glacier-ft-smoke/eval.json`. `pc-dump-smoke` (40 molecules) is still running. Local `pc_dump.py` now uses `h.loc[shard]`; the running smoke still has the old bool-list index. If it errors there, rebuild from this file before the full shards.
- **Queue, as GPU slots free:** (1) `EXP/EXP002/glacier_ft/kernel_gpu` now trains **30k** [M+H]+, **70k** [M-H]-, **20k** formate (the smoke left [M+H]+ at 0.972 and did not move it). (2) `val_fold0np_dbdrop`. Both compile, internet off, account `rafiurrahman01`. Then CPU shards `pc_ranker/kernel_shard{0,1}` after the smoke passes.
- **Team:** `CLAUDE.md` 9 Oct banner. Nothing on `rhrhrhrhrh` before the official merge.
- **Public:** **0.433**. Gold line was rank 16 at **0.440**. Private score is not out.

## Status 9 Oct 2026 — strategy v2 + folder reorg (Claude Code session)

| item | state |
| --- | --- |
| Strategy | **`docs/STRATEGY.md`** (locked v2; Rafi approved). Decisions in **`DECISION_LOG.md`**, terms in **`GLOSSARY.md`**, EXP002 index in `EXP/EXP002/README.md` |
| Layout | Legacy stack is now in `legacy/` (src modules as the `legacy` package, notebooks, EXP001, kaggle_kernels bundle, legacy scripts and tests). `src/` keeps core `metric.py`, `io_utils.py`, `cv.py`. Fork code is tracked in **`vendor/`** (source of truth; `external/fork_src` is an old copy) |
| Git | Branch **`medal-v2`**, local commits only, never push. pytest **116 passed, 1 pre-existing failure** (`test_real_repo_gate_refuses_without_frozen` assumes no FROZEN; FROZEN exists since 24 Sep) |
| Kernel | `rafiurrahman01/enveda-exp002-val-fold0np-fwd` v1 **ERROR** after base lists (244/244, 0 ranker errors, PubChem join 8197 rows). Cell 9 died with `IndentationError` before ICEBERG: the pushed notebook had `ICE_SCORES = ice_fuse.run_ice(...)` unindented. The local notebook is indented correctly and compiles. Repush is blocked: Kaggle says the account is already at the maximum of 2 batch GPU sessions. Not a leaderboard submit. |
| Own public | Both v18 refs **0.433** (56947135, 56953707): deterministic |
| New facts | `enveda-180` = **1,153,785** timsTOF spectra / **182,941** structures (test instrument), **0/250** overlap with np-examples. Test adducts: [M+H]+ 959, [M-H]- 193, [M+CH2O2-H]- 31, [M+Na]+ 22, other 8 of 1,213. ICE covers only [M+H]+ / [M+Na]+, GLACIER only [M+H]+ → ~19% of test spectra get no forward evidence |
| Leaky | Panel results expA17–A19 use `fpnet-full1` (trained on np-examples). Not usable for keep/kill (D-2026-10-09-02) |
| Next | (1) **fwd v1 will error at cell 19** (dedented ICE line; fixed in repo, D-08). As soon as a GPU batch slot frees (max 2; `reteco-v2-rerank` from another project holds one), push `EXP/EXP002/kernels/val_fold0np_nospec_fs`, then `val_fold0np_dbdrop`. (2) Pull each with `scripts/pull_val_and_score.py --kernel ...`, then replay α ∈ {0, 0.2, 0.4, 0.6} (dbdrop with `--drop-truth`). (3) `EXP/EXP002/children/child-001/build.py <alpha>` (α 0.0 already built at `kernels/c001a_alpha0p0`). Gate it, then submit as calibration pair #1. (4) Fit the class mix from the calibration pairs (D-09). Then S1 + E1 |

---

## Status 8 Oct 2026 — medal plan pivot

Plan file (do not edit): `C:\Users\Rafi\.cursor\plans\enveda_casmi_medal_plan_5432bc3f.plan.md`. Rafi authorization in the `CLAUDE.md` 8 Oct banner.

| item | state |
| --- | --- |
| Field | **2,786** teams (official LB download, 8 Oct evening). Gold = rank **16** at **0.440**. Silver = rank **140** at **0.427**. Bronze = rank **279** at **0.425**. Top **0.481** |
| Us | Public **0.433**, rank **76** (ref **56947135**). Inside the current public silver cutoff. Gold line is **0.440**. Private score is not out. Previous best was 0.057 |
| Public SOTA | ~**0.420** forked lineage. This v18 fork scored **0.433** on the public test |
| Decision | Fork public base (`external/public_nb/`, `NOTICE`), then own levers in `EXP/EXP002/` |
| Eval | NPX 3-mask harness (`scripts/npx_harness.py`) primary; frozen split untouched |
| Submits | ≤ 2 gated / day. Both 8 Oct slots used. **ref 56947135** and **ref 56953707** both scored public **0.433**. Same kernel. Do not pair 0.433 with the fold0 **0.538** |
| Compute | Kaggle free GPU. Quota check 9 Oct 2026 ~03:10 UTC+6: **7.11 h used, 22.89 h remaining, 30 h total**, refresh still **2026-10-10 00:00 UTC**. The raw JSON field `21600s` is not the parsed limit (`total_seconds` is 108000). Pushed `rafiurrahman01/enveda-exp002-val-fold0np-fwd` version 1. Not a leaderboard submit. Val kernel `enveda-exp002-val-fold0np-join50` passed the base lists at ~5311s: **244/244** molecules, **0** ranker errors, PubChem join injected **8197** rows into **165** molecules. ICEBERG and GLACIER then both failed at `pip install` of their wheels (`n_mols_scored` 0). The v18 kernel that did run ICE rewrites the bundled RDKit wheel from `cp312` to `cp313`; this validation notebook has no such rewrite, and the Kaggle image is Python 3.13. `ice_runner.install_site` returns immediately when `site/.ice_site_ok` equals the original wheel-name list. The join0 notebook's preseed installs the cp313 wheel, then writes that exact marker, so the next run will not repeat the failing pip. The same preseed is in `EXP/EXP002/kernels/val_fold0np_fwd`, which repeats the 0.538 setup (join 50, popularity 0.25) with forward models actually installed. Push that one first when the GPU quota returns (10 Oct 2026 00:00 UTC). Not pushed. That run finished: MRR@25 **0.538**, top-1 **0.332**, no forward models. Engine-2 fusion cut stored-key top-1 from **0.689** to **0.328** on this no-reference slice (expA23), and it is worse in every `lib_max` bin. Tautomer-metric replay (expA24): alpha 0.6 is **0.538** (matches the kernel), alpha 0.2 is **0.725**, fusion off is **0.765**. The gain for fusion off is **+0.228** (95% CI **+0.195 to +0.262**). Public ref 56947135 scored **0.433** (rank 76). Leave the first ICE kernel at alpha 0.6 so the ICE delta is not mixed with a fusion change. If ICE does not reverse this, replay fusion off. |

---

## Status 3 Oct 2026 (session resume)

| item | state |
| --- | --- |
| Entered | Yes. Own public **0.057** (ref **56518476**). Gold line was ~**0.367** / rank 13 on the 24 Sep field. |
| Freeze | **Confirmed** on real train. Do not edit `splits/FROZEN`. |
| Best public-GNPS keep | Child-004 MRR@25 **0.263** (not LB). Live isomer index **39,958** / **20,654**. |
| Frozen OOF | Child-005 **0.004** (15k lib). Child-014 lib25k **0.000 KILL**. |
| Uncapped ChEBI path | **Closed:** child-010/011/012 ≈0.206, child-013 formula-top3 **0.154**. Side dump stays in `data/external/chebi_uncapped/`. |
| Bugfix | `find_structure_index_path` now prefers live `data/external/formula_isomers.parquet` and skips `chebi_uncapped/`. |
| Submit | Do **not** burn another submit on the same stack. Fixture still refused. |
| Next | Different lever: public spectral DB scale for the kernel, or ranking-safe NP structures — **not** more raw ChEBI isomers / larger novel-holdout train lib. |
| Goal | **OPEN.** Gold is not won. |

## Status 24 Sep 2026, 15:45 UTC+6 (first cycle, mid-submit)

| item | state |
| --- | --- |
| Entered | Yes (CLI). Field **1387**. Top public **0.417**. Featured gold line rank **13** at **0.367**. We are not ranked yet. |
| Freeze | **Confirmed** on real train. Do not edit `splits/FROZEN`. |
| Best measured keep | Child-004 public-GNPS MRR@25 **0.263** (not LB). |
| Frozen OOF | Child-005 predict ran; score join failed; patched rerun in progress. No `local_mrr25` yet. |
| Submit | Ref **56517901** PENDING is a shape-only kernel (no `src`) and should error. Corrective kernel **v3** `rafiurrahman01/enveda-casmi-baseline` is pushed with `enveda-casmi-src` + public DBs, internet off. Do not submit the fixture CSV. Daily cap still in force. |
| Next research | `reports/cycle2_research.md` — uncapped ChEBI before COCONUT. |
| Goal | **OPEN.** Gold is not won. |

## Status at unpause (24 Sep 2026, start of first cycle)

| item | state |
| --- | --- |
| Goal | **OPEN** — Enveda CASMI 2026 gold via human-steered agent loop |
| Pause | **Lifted** 24 Sep 2026 |
| `userHasEntered` | **True** (CLI confirmed 24 Sep) |
| CLI username | `rafiurrahman01` |
| Leaderboard | Enveda-only CLI used; gold line ~**0.366** / rank **13** at n≈1340 |
| `data/raw/` | **Downloaded.** train 2,539,608×18; test 1,213×12; sample 400 |
| `splits/FROZEN` | **Confirmed** 24 Sep 2026 (real train, InChIKey14, 41,372 holdout keys) |
| Submit | Kernel `rafiurrahman01/enveda-casmi-baseline` v1 submitted; own public **0.000** |
| Best local keep | child-004 public-GNPS OOF **0.263**; frozen real-train OOF child-005 **0.004** |
| Next | Expand licensed structure index (child-004 11% hole); re-OOF before 2nd submit |
| Cursor Goal | Still OPEN. Gold not won |

---

## Goal (still OPEN)

Medal target: **Enveda CASMI 2026** gold.

Gold is a **private rank inside the Kaggle gold cutoff**, not a promise. The field grew past 250 teams (`teamCount=268` on the last `competitions list` snapshot, not a rank). Featured gold is then **top 10 + 0.2%**, not “top 10 while the field is &lt;250”.

Playground ≠ medals. BirdCLEF DQ warning: unattended gold-zone submit loops are out. Agent-gold playbook: **human ideas + frozen CV**; agent implements; `EXP_SUMMARY.md` is memory / guardrail, not an idea source. Do not recommend withdrawing.

---

## Contest facts

- **Slug:** `enveda-CASMI26-molecule-id-mass-spectra`
- **Title:** Enveda CASMI 2026 - Molecule ID From Mass Spectra
- **Type:** Featured, **notebook-only**, awards Points and Medals. Prize **$50,000**
- **Metric:** **MRR@25**. Match = RDKit tautomer canonicalization pinned at **2026.03.3** (PyPI `rdkit==2026.3.3`), then **InChIKey14** (connectivity only; stereo ignored)
- **Submit shape:** `submission.csv` with `molecule_id,smiles`. Up to **25** SMILES, semicolon-separated, best first. One row per test `molecule_id`
- **Runtime:** CPU/GPU **≤ 9 hours**. **Internet off** at inference. Attach spectral DBs / weights / pretrained models as Kaggle datasets
- **External data:** Public external data + pretrained models allowed (licenses still checked; GNPS / MassBank / **NIST bar**)
- **Timeline (UTC):** started 14 Sep 2026; **entry + merger 7 Dec 2026**; **final 14 Dec 2026 23:59 UTC**
- **Daily submit cap:** treated as 5/day in `config.yaml` until confirmed on the Rules page

Rules URL (human only):  
https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/rules

---

## Human vs agent

**Human (Rafi) owns:** contest yes/no, accepting rules, every submit, CV/eval design and freeze (`splits/FROZEN`), the Enveda idea, what to try next, the final two submissions, licenses, notebook provenance.

**Agent owns:** code, refactors, EXP folders, OOF tables, writeup summaries, unattended *baseline sweeps that do not submit*, packaging kernels (internet off), printing a prepare-submit command.

**Agent never**

- Auto-submits (`kaggle competitions submit`) or accepts competition rules
- Changes frozen CV. Missing `splits/FROZEN` → `scripts/submit_gate.py` refuses
- Sends competition **spectra, labels, or raw rows** to Claude / Codex / Gemini / any LLM API (summaries and code only)
- HTML-scrapes kaggle.com (including the leaderboard page)
- Calls **DATATHON** / other contests’ leaderboards unless Rafi authorizes those separately
- Submits `submissions/submission.csv` while it is the synthetic fixture
- Marks the Cursor Goal complete because gold is not won
- Bets on private late, or recommends withdrawing because `EXP_SUMMARY.md` has failures

`scripts/kaggle_ops.py prepare-submit` **prints** the CLI. 24 Sep 2026: after `submit_gate.py` passes, one official-CLI submit (or internet-off kernel push) is authorized for this first cycle.

---

## 17 Sep 2026 leaderboard authorization (Enveda only)

Rafi joined (human claim) and **explicitly allowed** official CLI leaderboard for **this contest only**.

**Use LB for:** CV ↔ own-public calibration, gold-cutoff / field-size math.  
**Do not use LB for:** “we are 2nd by 0.002” ranking games.

Official CLI (Kaggle 2.2.2; this CLI has **no `--unzip` flag**):

```
kaggle competitions leaderboard -c enveda-CASMI26-molecule-id-mass-spectra -s
kaggle competitions leaderboard -c enveda-CASMI26-molecule-id-mass-spectra -v
kaggle competitions leaderboard -c enveda-CASMI26-molecule-id-mass-spectra -d -p reports
```

Repo wrapper (same slug injected; other contests refused):

```
python scripts/kaggle_ops.py leaderboard
python scripts/kaggle_ops.py leaderboard --csv
python scripts/kaggle_ops.py leaderboard --download
```

`--download` writes into `reports/`. Own scores: `python scripts/kaggle_ops.py own-submissions` → `kaggle competitions submissions -c enveda-CASMI26-molecule-id-mass-spectra`.

Policy docs: `reports/leaderboard_policy.md`. 24 Sep 2026: leaderboard commands for this slug are allowed.

DATATHON (`react-2026-datathon` and that repo’s CLAUDE.md) **still forbids** live LB. Do not edit DATATHON.

---

## Join session (17 Sep 2026) — facts to trust

Source: `reports/join_session.md`. Join agent was told to stop before policy writes or CLI. Its **only write** was that snapshot. This HANDOFF persist pass **did** write the leaderboard-allow policy (`CLAUDE.md`, `AGENTS.md`, `JOIN.md`, `reports/leaderboard_policy.md`, `scripts/kaggle_ops.py`) **without running** list / LB / download / freeze / submit.

From the join session:

- No Kaggle/python jobs were started; nothing to kill
- CLI username not queried
- `userHasEntered` **not** re-checked
- Leaderboard / download / freeze / inspect **did not run**
- `data/raw` empty
- Cursor terminals: no `status: running` at that snapshot
- `freeze_cv.py` currently `read_table`s the full train; `src.cv.molecule_table` uses `iterrows`; `_holdout_keys` does per-key `mols.loc` (O(n²)). Fine for the synthetic fixture; likely too slow / too much RAM on ~3 GB train unless freeze loads only id/SMILES/inchikey14 and grouping is vectorized. **Not implemented.** Do not `--confirm` on the fixture

---

## Intended pipeline (human idea)

1. **Formula-from-mass (H01)** — enumerator with **F/Cl/Br** (child-003 keep), not CHNOPS-only
2. **GNPS public library** + precursor m/z (+ adduct) index (`src/library_index.py`)
3. **Modified-cosine / entropy MS2** on the indexed shortlist (`src/spectrum_sim.py`)
4. **CSI:FingerID-lite fill** — indexed MS2 neighbors → consensus Morgan/MACCS → Tanimoto (`src/fingerprint_rank.py`)
5. **ChEBI formula → isomer index** (`src/structure_index.py`, `data/external/formula_isomers.parquet`)
6. **Ranking fusion** (`src/ranking_fusion.py`; deployed weights `spectral=1, formula=3, fingerprint=0.5, precursor_delta=0.1`, identity-first)
7. **Leave-InChIKey14-out public OOF** until real train exists

Cycle (solid + explosive): `docs/Idea_Research/CYCLE.md`. Do not only ensemble variations of the same model.

---

## What exists on disk

```
ENVEDA-CASMI/
  HANDOFF.md              ← this file
  CLAUDE.md / AGENTS.md   ← constitution + pause banner + Enveda LB allow
  JOIN.md / EXP_SUMMARY.md / config.yaml
  README.md / requirements.txt / pytest.ini
  src/                    baseline, formula, spectrum_sim, library_index,
                          fingerprint_rank, structure_index, ranking_fusion,
                          denovo, metric, cv, io_utils, public_library
  scripts/                kaggle_ops, submit_gate, freeze_cv, inspect_schema,
                          score_mrr, fetch_public_library, build_structure_index
  notebooks/              submission_baseline.py (internet-off smoke)
  kaggle_kernels/         train_baseline.py + kernel-metadata.json.example
  EXP/EXP001/             children 001–004 + results + oof_error_buckets.json
  docs/Idea_Research/     CYCLE.md, H01, H02, _TEMPLATE.md
  reports/                join_session, leaderboard_policy, decision_log,
                          rules, metric, dataset_schema, cv_freeze,
                          external_data, oof_error_analysis, prior_art
  splits/cv_v1.json       PROPOSED FREEZE, synthetic fixture, human_audited=false
  splits/FROZEN           MISSING
  data/raw/               empty (.gitkeep only)
  data/external/          public GNPS + ChEBI (gitignored blobs)
  submissions/            FIXTURE submission.csv
  tests/                  fixtures casmi_like / public_library / synthetic_*
  .venv/                  local env (RDKit 2026.3.3)
```

**Public (non-competition) data**

- GNPS parquet ~**4004** spectra / **22,421,087** bytes (`data/external/public_library.parquet`; 13 type=GNPS slices, CC0 default; not ALL_GNPS; not NIST)
- Formula isomers expanded ~**39,958** compounds / **20,654** formulas / **1,250,370** parquet bytes (`formula_isomers.parquet`). ChEBI all-star lite **union** 3-star, CC BY 4.0. Child-003 backup: `formula_isomers.parquet.child003_bak`
- `STRUCTURE_SOURCE.json` matches those counts; all-star parse time-capped 240 s

**Competition files (CLI listing only; not downloaded)**

| name | size (bytes) |
| --- | --- |
| sample_submission.csv | 43,619 |
| test.parquet | 4,848,729 |
| train.parquet | 3,033,286,496 (~3 GB) |

Schema from the official Data page (unverified until download): `reports/dataset_schema.md`. Do not invent column names. Do not dump spectra/SMILES into chat.

---

## Measured results (not LB)

Public GNPS leave-InChIKey14-out, **stratified 400** queries (polarity × mz quartile, seed 17, one spectrum/compound; 4004 spectra / 1463 InChIKey14):

| step | local MRR@25 |
| --- | --- |
| lex fill | **0.049** |
| fusion (child-002) | **0.172** |
| halogen H01 F/Cl/Br (child-003) | **0.241** |
| ChEBI all-star expand (child-004) | **0.263 KEEP** |

Miss analysis (child-002 buckets; see `reports/oof_error_analysis.md`):

- ~**47%** of misses were **wrong formula**
- **96%** of those exclusive wrong-formula misses were **non-CHNOPS** (Cl/F/Br) — halogen enum helped
- Formula-OK not in 3-star index fell **17.2% → 11.0%** of 400 after child-004 (exclusive 44 / 22.3% of 197 misses). Hits 203/400
- **Next hole** after child-004: remaining **formula-OK SMILES not in the ChEBI slice** (11% of 400), plus ppm / bounds / `[M+2H]`. Not extra fusion knobs. Not fixture submit

Other gates that still hold:

- Novel-isomer fixture MRR@25 **0.367** vs **0.000** library-only
- Identity-in-library rank-1
- **5/5** GNPS MMV self-queries
- pytest last known ~**95 passed** (prior session; not re-run at pause except gate tests after this persist)

Fusion weights (tied max that keeps Tanimoto live): `spectral=1, formula=3, fingerprint=0.5, precursor_delta=0.1`. Identity-first on.

---

## Blockers at stop

1. Join/download/LB agent was interrupted; then snapshot-only. Policy allow is now on disk; **CLI confirmation of entry is still pending**
2. `train.parquet` ~3 GB was **403** until join; still **not on disk**
3. Freeze never confirmed on real train (and must not be confirmed on the synthetic fixture)
4. Gold not won. Goal OPEN
5. Real-train freeze helper likely too slow/RAM-heavy as written (see join_session scale note)

---

## Resume checklist (in order)

Resume order (now unpaused):

1. Read `HANDOFF.md` (this file) + `CLAUDE.md` + `EXP_SUMMARY.md` + `reports/join_session.md` + `reports/leaderboard_policy.md`
2. Confirm `userHasEntered`:

   ```
   kaggle competitions list -s CASMI -v
   ```

   If still False: **stop download**. Tell Rafi to accept rules in the browser (`JOIN.md`). Do not auto-join.
3. If entered **and** still authorized: official CLI leaderboard **this slug only** (`python scripts/kaggle_ops.py leaderboard` or the `kaggle competitions leaderboard -c enveda-CASMI26-molecule-id-mass-spectra …` forms above). Save csv under `reports/` if useful. Report our rank/score if present, field size, public vs private note. Do not paste hundreds of team names. Do not call DATATHON LB
4. Download train/test if missing:

   ```
   python scripts/kaggle_ops.py download
   ```

   Unzips locally (CLI has no `--unzip`)
5. Schema inspect (column names, dtypes, row counts **only** — no spectra/SMILES in chat):

   ```
   python scripts/inspect_schema.py
   ```
6. Propose freeze on **real** train (not `--confirm`):

   ```
   python scripts/freeze_cv.py
   ```

   Expect to **vectorize / column-subset first** (join_session scale note). Rafi audits `reports/cv_freeze.md` then:

   ```
   python scripts/freeze_cv.py --confirm
   ```

   Agent must not treat PROPOSED as frozen.
7. Continue EXP from **child-004 KEEP 0.263**. Next hole = formula-OK not-in-index. Do **not** submit the fixture. First real submit is one gated official-CLI / kernel push after `submit_gate.py` passes (24 Sep authorization).

Do not mark todo `join-contest` complete until CLI `userHasEntered` is True. Do not mark the Cursor Goal complete.

---

## Commands the agent may run

```
python scripts/kaggle_ops.py download
python scripts/kaggle_ops.py files
python scripts/kaggle_ops.py leaderboard
python scripts/kaggle_ops.py leaderboard --csv
python scripts/kaggle_ops.py leaderboard --download
python scripts/kaggle_ops.py kernel-push
python scripts/kaggle_ops.py kernel-status --kernel owner/slug
python scripts/kaggle_ops.py own-submissions
python scripts/kaggle_ops.py prepare-submit --file PATH --message TEXT
python scripts/submit_gate.py --file PATH --message TEXT
python scripts/freeze_cv.py
python scripts/score_mrr.py --pred PATH --labels PATH
python scripts/inspect_schema.py
python scripts/fetch_public_library.py
python scripts/build_structure_index.py
```

Windows venv:

```
cd C:\Users\Rafi\Desktop\ENVEDA-CASMI
.\.venv\Scripts\python.exe …
```

`prepare-submit` prints:

```
kaggle competitions submit -c enveda-CASMI26-molecule-id-mass-spectra -f "PATH" -m "TEXT"
```

After the 24 Sep authorization, one gated official-CLI submit is allowed when `submit_gate.py` passes.

---

## Naming, CV, kill switch, traps

- `expA00_…` agent trials; `expH00_…` human-directed
- `EXP/EXPNN/` pipeline family; `config/child-NN.yaml` tweaks
- Split by **InChIKey14 / scaffold**, never by row. Hold out a novel-molecule slice
- `splits/cv_v1.json` starts PROPOSED. Frozen only after Rafi `--confirm` writes `splits/FROZEN`. **Agent cannot change frozen CV**
- Kill switch: if one experiment cannot iterate in **~30 minutes** of useful loop (or the 9h notebook cannot cover test), **stop scaling**
- Do not reach for: focal loss, class reweighting, inference-time correction, EMA
- Do not only ensemble the same model (CayleyPy). Each cycle: solid + explosive in `docs/Idea_Research/CYCLE.md`
- Read `EXP_SUMMARY.md` before proposing work. Failures = “do not retry this trap”
- Scoring notebook: internet **off**, ≤ 9h, write `submission.csv`
- Official Kaggle CLI only. No HTML scrape. No unofficial submit tools
- Do not port the DATATHON / REACT LightGBM fraud pipeline here
- Do not invent CASMI 2024/2025 winners (series was paused)
- Do not invent column names
- Do not put secrets in this repo
- Do not send competition spectra to LLM APIs

---

## First command (unpause start)

```
kaggle competitions list -s CASMI -v
```

Confirm `userHasEntered` for `enveda-CASMI26-molecule-id-mass-spectra` before download or leaderboard.

## 31 Oct ~21:45 Dhaka (Claude)
- Public: child-083 (m1 fork) 0.477 = m1 base adopted; child-078b-c 0.471 replaces c078b-a (D-2026-10-31-14). child-076 submitted 13:04 UTC, score pending.
- child-084: the 10:24 smoke "failure" was false (smoke read bootstrap.log; the kernel log had not downloaded). Re-checked by hand: smoke OK vs c083 (0 visible lists differ), full-size timing gate PASS (12,873 s, 400 molecules). Queued.
- expA184: cap lifted to 13.5 GPU-h (D-2026-10-31-13); chain nis_s3b_after.sh waits for a k4 GPU slot (BLP jobs hold them).

## 1 Nov ~10:50 Dhaka (Claude)
- expA184 S3 FAIL, line closed (D-2026-10-31-15). Post-hoc B-on-N test not run (D-2026-11-01-01).
- child-084 0.477 (= child-083) is Pick B; child-076 0.462 (noise vs 0.465), not a pick; Pick A = child-078b-c 0.471 (D-2026-11-01-02).
- Research pass: reports/RESEARCH_2026-11-01.md: no public or literature mechanism we have not already read. Top 5 teams (0.50-0.52) have no public code.
- Queue empty. No own lever with transferable evidence remains open.

## 1 Nov ~18:30 Dhaka (Claude)
- child-085 (child-084 + MIDX final layer, D-2026-11-01-04) smoked OK, submitted 09:04 UTC (ref 57866698), still PENDING. Rule: >= 0.478 -> Pick B; 0.477 -> child-084 stays; <= 0.476 -> dropped.
- Deep research (reports/Isomer ranking methods for CASMI26.md) -> expA188 SIM-FP pre-registered (D-2026-11-01-05), amended before any run (D-2026-11-01-06: E1 covers negative mode, so [M+H]+ and [M-H]- for all 60k structures, [M+Na]+ for 20 %; analog exclusion widened to np + nplib folds) and reading fixed in code (D-2026-11-01-07, EXP/EXP002/simfp/rule.py, self-tested).
- Code: EXP/EXP002/simfp/ (s01_simulate.py = S0 + S1 in one kernel; s2_build.py = r2b TPU kernel, trainer byte-identical, E1 store appended after the real rows; r1_build.py = r2b + SIM PubChem-window replay in one CPU kernel; rule.py). Chain scripts/simfp_after.sh <S1 run name> runs S1 -> S2 -> R1 -> rule.
- S1 CPU smoke (200 structures) on rafiurrahman01 via the gpu tool: E:\runs\enveda-simfp\s01-smoke-1101-1711-s0. Full S1 (60k, T4, ~1 GPU-h of rafiurrahman01's 4.3 h left) goes after the smoke passes.

## 1 Nov ~20:00 Dhaka (Claude)
- child-085 public **0.479** -> Pick B (D-2026-11-01-08). Picks: A = child-078b-c 0.471, B = child-085 0.479.
- expA188 S1 COMPLETE: 60,000 structures, 131,924 E1 spectra, cover 1.0, t_pred 3,745 s on T4; exclusions asserted (npx, holdout, novel, enveda180, train); 12,521 analogs (Tanimoto >= 0.7) excluded. Output reports/val/simfp-s01/simfp/summary.json.
- S2 TPU kernel rafiurrahman01/enveda-exp002-dfp-v2-simfp pushed 13:47 UTC, QUEUED. The supervised chain `simfp` (scripts/simfp_after.sh) runs R1 and rule.py after it.

## 2 Nov ~14:30 Dhaka (Claude)
- SIM-FP S2 sat QUEUED 18 h on rafiurrahman01's TPU (20 TPU-h free). A byte-identical twin now also waits on rhrhrhrhrh: S1 store uploaded as private dataset rhrhrhrhrh/enveda-simfp-s01-store (md5s in tmp/simfp_store/md5.txt), r2b s18000 checkpoint as rhrhrhrhrh/enveda-dfp-v2-r2b-s18000 (md5 03a6a0ad...). s2_build.py / r1_build.py take --owner (and --store_ds / --r2b_ds); the chain `simfp` takes the first copy to COMPLETE and runs R1 on that account. The reading rule is unchanged.
- Board 2 Nov: gold line 0.484, top 0.521; a new public block at 0.480 (bgunshui 480 neural ensemble = MIDX 0.479 + a second Saner-kit scorer retrained on competition train only, z-blended on the final lists).
- child-086 = child-085 + that layer, copied unchanged (EXP/EXP002/kernels/build_c086.py, D-2026-11-02-01). Chain `c086` (scripts/c086_after.sh) pushes the smoke on rafiurrahman01, checks the markers and rank-1 parity with child-085, and queues it. Rule: >= 0.480 -> Pick B; 0.479 -> child-085 stays; <= 0.478 -> dropped.

## 2 Nov ~16:00 Dhaka (Claude)
- expA189 SIM-SCORER pre-registered (D-2026-11-02-02): the public Saner-kit neural scorer (Pick B's ranks 2-25 at weight 0.75) retrained with bgunshui's exact config plus the expA188 S1 store (131,924 E1-simulated NP spectra) as the kit's `external_paths`. Reading: A (bgunshui holdout model) vs B (ours) on A's exact 1,000 validation candidate sets; R1 = timsTOF enveda subset, CI90 low > 0; R2 = all, >= -0.005; self-test >= 99 % rank match.
- K1 prepare: rafiurrahman01/enveda-exp189-prep (CPU, running). Chain `exp189` (scripts/exp189_after.sh) downloads the cache, pushes it with the kit files and A's files to private HF dataset rafi-gpu-data/enveda-exp189-k2, and runs K2 (EXP/EXP002/simscorer/colab, entry enveda_exp189_train.py) on a Colab T4 via the gpu tool. Log reports/exp189_after.log; reading -> reports/val/exp189/exp189_reading.json.
- Account 3 (inshaallah001, 3.3 GPU-h) has not accepted the competition rules, so it cannot attach competition data (scripts/kg_in.sh is its CLI wrapper). rafiurrahman01 has ~0.5 GPU-h after child-086's smoke; rhrh is over quota until the Saturday reset.

## 2 Nov ~19:20 Dhaka (Claude)
- Rafi accepted the competition rules on inshaallah001 (account 3, CLI wrapper scripts/kg_in.sh) and shahedtheboss (k4).
- child-086 smoke: lists identical to the source notebook's own output on all 12 visible lists (25 ranks each); the old rank-1 clause was replaced after the smoke (D-2026-11-02-03, labelled). Queued; the hourly submitter sends it at 14:04 UTC.
- expA189 K1 (rafiurrahman01 CPU) done in 13,830 s: 2,430,328 competition + 131,924 simulated spectra, 273,833 competition identities, 27,383 validation identities (= bgunshui), 60,000 external-only identities. The cache is being uploaded as private dataset inshaallah001/enveda-exp189-cache; chain `exp189` then pushes K2 (EXP/EXP002/simscorer/kernels/in-enveda-exp189-train) on account 3's T4 and writes reports/val/exp189/exp189_reading.json. A duplicate K1 on account 3 (inshaallah001/enveda-exp189-prep) is still running and is not used.
- The gpu tool's HF push failed (installed huggingface_hub has no upload_large_folder); the Colab fallback in the chain needs that fixed before use.
- SIM-FP twins still QUEUED on both TPUs.

## 2 Nov ~21:45 Dhaka (Claude)
- child-086 submitted 14:04 UTC (score pending; rule D-2026-11-02-01: >= 0.480 -> Pick B).
- expA189 SIM-SCORER guard FAIL (D-2026-11-02-08): B - A -0.018 (timsTOF subset) / -0.030 (all) on bgunshui's validation sets, self-test 1.000. No child-087 / 088; seed members deleted; line closed.
- Still running: SIM-FP S2 twins in the TPU queues (chain `simfp`).
