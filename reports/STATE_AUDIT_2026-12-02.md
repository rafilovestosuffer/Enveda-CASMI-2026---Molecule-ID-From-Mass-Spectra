# Enveda CASMI 2026: state audit, 2 Dec 2026

Lead-analyst merge of six verified audits: eval-transfer, public-composition, frontier, replication, ops and external. Two extra checks were run for this report (official CLI, 2 Dec):
- `kaggle kernels status`: child-144 (`rafiurrahman01/enveda-exp002-c144-icegl514-g2m`) and P144B (`rafiurrahman01/enveda-exp002-p144b-icegl514`) are both COMPLETE.
- kernel-metadata.json in the production worktree `EXP/EXP002/kernels/`:
  - child-146 and child-144 attach both `ishankarnick/casmi-scorer-x1full` and `ishankarnick/casmi26-vtlp`.
  - child-137 (Pick B) attaches `casmi-scorer-x1full`, `casmi26-vt0` and `casmi26-vtpid`, but not vtlp.

This was read-only. Nothing was submitted, pushed or edited outside this scratch folder.

## Bottom line

1. **On public we are outside every medal.**
   - Board 2 Dec 10:57 UTC (scratchpad `wf1/lb/new/...T10_57_11.csv`): 6,517 teams. Gold (rank 23) is 0.531. Silver (rank 325) and bronze (rank 651) are both 0.514.
   - Our team: 0.513, rank 737.
   - The 0.514 block is 385 teams. There are 117 teams at 0.515, 38 at 0.516, 30 at 0.517 and 20 at 0.518.
   - None of our final-pick candidates (child-116 0.513, child-138 0.512, child-146 0.512, child-137 0.509) contains the layers that public notebooks use to get 0.515-0.518.
2. **There is no evidenced gold path.**
   - Gold needs about +0.018 to +0.023 public: 2.3 to 3.0 rank-1 molecules at 0.00787 each, with N = 127 under truncation (`wf1/nfit2.py`).
   - In 48 offline-to-public pairs, none of the 11 full-list moves of one molecule or more went our way (0 of 11; `wf1v/build_transfer.py`).
   - Gold is a side bet of at most one slot a day. The real objective is to hold a silver or bronze floor.
3. **The two biggest mistakes are both in the final-pick portfolio, not in the modelling:**
   - (a) Pick A is anchored on old lines and ignores the 0.515-0.518 frontier.
   - (b) The "eligibility hedge" Pick B is not clean: it still reads x1full, whose public code is gone.
4. **The process mistakes are already costing points:**
   - Offline panels approve rank-1 levers.
   - Pre-registered gates get relaxed before their reading.
   - Decisions are made on public moves smaller than one molecule.
   - On 2 Dec this cost -0.033 (child-149) in a slot that the team's own staged gate would have blocked.

---

## Ranked problems (by effect on the private-LB medal outcome by 15 Dec)

### 1. The final picks sit below the public medal block, and the frontier scan missed the 0.515-0.518 lines for two days

**Merges:** frontier A3-P1/P2/P3, public-composition P1, external P3.

**Evidence**
- Board CSVs:
  - `wf1/lb/new/...T10_57_11.csv`: rank 737 at 0.513.
  - `wf1/lb_a3/...09_37_47.csv`: rank a new entry would get: 0.514 -> 272, 0.515 -> 159, 0.516 -> 125.
  - `tmp/lb_1201c`: we were rank 396 at 14:40 UTC on 1 Dec, when bronze was still 0.512.
- josepedrosolano has had a team best of 0.518 since 30 Nov 17:27 UTC (`tmp/lb_1130*`, rank 62). shalukumari456 is at 0.516 and dennis6886 at 0.515.
- `kaggle kernels list --sort-by scoreDescending` (`wf1/kl/score.csv`) order: josepedrosolano/casmi26-v66ag, casmi26-jcag, shalukumari456/casmi26-exp375-parent512-0516-h1n1, dennis6886.
- Production HANDOFF.md line 61 (1 Dec): "No public notebook above 0.515". There is no mention of v66ag, exp375 or josepedrosolano in HANDOFF.md or DECISION_LOG.md.
- Cell diff (`wf1/scripts/celldiff.py`):
  - Our pinned base `EXP/EXP002/kernels/ps512_src` (child-138's base) equals exp375 in every cell except cell 21 (NPX_LAM 0.35 vs 0.38) and exp375's added cells: 30 (NLC), 32 (bounded shortlist rerankers) and 33 (ICE/GL v2 guarded fusion).
  - So exp375 is our own Pick A base plus three third-party layers. We never tested that combination.
- Pick A fallback per `reports/val/read_1202.json`: child-138 / child-116. Neither has ICE/GL.

**Why it matters for private**
- About 660 teams are at 0.514 or better on public. Many of them share a byte-identical block file, so they will share one private score.
- A later byte-equal fork loses the tie on submission time (memory `enveda-block-tie.md`).
- An off-block pick (no ICE/GL) has to beat that shared private score with a list that is 0.001-0.002 lower on public. That is close to a coin flip with a slightly negative mean. The private bronze line (rank 651) most likely sits inside or just below that cluster.

**Fix (agent can do)**
1. Pull and diff, read-only: `kaggle kernels pull shalukumari456/casmi26-exp375-parent512-0516-h1n1 -p tmp/pull_1202_exp375 -m`. Do the same for josepedrosolano/casmi26-v66ag, casmi26-jcag, casmi26-p518ag and dennis6886's 2 Dec version. Diff against `ps512_src` and `tmp/nb1201b`.
2. Licence and input check on any dataset that is new relative to child-138 / child-146.
3. Build **F1 = exp375 + our g2m cell**, placed where child-138 has it (before ICE/GL). It is not byte-equal to exp375 or to the block, so the time tie cannot bite.
4. Build **F0 = exp375 unchanged** as a same-day control on our account. F0 is never a final pick.
5. Daily, before the queue is fixed: `kaggle kernels list --competition enveda-CASMI26-molecule-id-mass-spectra --sort-by scoreDescending` joined to the leaderboard CSV (`wf1/scripts/authors.py`). Any author whose team best is above ours gets pulled and diffed.

**Expected effect**
- If exp375's 0.516 reproduces, F1 is expected at about 0.515-0.516 public: rank 125-159 on today's board, inside public silver.
- On private, F1's edge over the block comes from layers that read zero or positive on two bases:
  - NLC + shortlist: +0.001 on the block (dennis6886 0.515).
  - NLC + shortlist + ICE/GL: +0.004 on parent512 (exp375).
- All of this is below one molecule, so the expected private edge is small but not negative. Nothing else in hand moves the medal floor.

### 2. The eligibility hedge is broken: Pick B still reads x1full, and every candidate pick and the block itself read x1full and vtlp

**Merges:** ops P2, public-composition P6, replication P4.

**Evidence**
- child-137 kernel-metadata lists `ishankarnick/casmi-scorer-x1full` (checked today).
- HANDOFF line ~427: the x1full public notebook returns 403, and "An own x1full retrain closes it".
- Forum 762314 (questions on x1full, vtlp and medals) has no host answer (HANDOFF lines 185, 419-427, 463-468).
- Memory `enveda-compliance-rulings.md`: on 22 Nov the host said eligibility filters the leaderboard, and weights must be reproducible.
- The x1own K2 retrain (D-2026-11-29-02, about 1.5 GPU h) was gated on a premise that went stale once child-137 became Pick B (D-2026-11-30-07). Nobody revisited it.
- child-146 and child-144 also read both x1full and vtlp (checked today). By extension so does the 0.514 block, which child-146 forks unchanged plus g2m.
- What the hedge costs: own-prior twins are 6 of 6 negative, mean about -0.0035 (`wf1/subs200.csv`):
  - c119-c116 -0.006
  - c137-c136 -0.002
  - c142-c141 -0.002
  - c145-c146 -0.006
  - c148-c147 -0.003
  - c120-c121 -0.002

  They share bases, so they amount to about 3 independent families, all negative.

**Why it matters for private**
- If the host filters out vtlp/x1full submissions, most of the 0.514 block disappears. A clean pick at about 0.507-0.509 public could then be in the medals.
- That is the biggest single swing available, and today we cannot collect it, because Pick B is not clean.
- If the host does not filter, Pick B costs about 1 private molecule (0.0035 x about 273) and adds little.

**Fix**
- Agent:
  - Push x1own K2 today: `rafiurrahman01/enveda-x1own-train`, recipe D-2026-11-29-02, account 1 (20.5 GPU h left at 18:30 UTC 1 Dec, HANDOFF line 29; re-read live quota first).
  - Build a child-137 twin with x1own in place of x1full. Commit, gate, queue.
  - If K2 fails its sanity gate, log a D-entry choosing child-113 (0.507: no tier, no x1full) as Pick B. First check child-113's metadata for any other unreproducible input.
- Rafi: bump forum 762314 for a host answer on vtlp / vtpid / x1full.

**Expected effect:** about 0 on public. It converts Pick B from a nominal hedge into a real one in the enforcement scenario. Cost: about 1.5 GPU h and 1 slot.

### 3. Offline panels approve rank-1 levers, and pre-registered gates are relaxed before their reading

**Merges:** eval-transfer P1/P2/P5/P6, public-composition P2/P3, ops P3, external P1.

**Evidence**
- 48 unique full-list offline-to-public pairs (`wf1v/build_transfer.py`): public 8 up, 26 down, 14 zero; mean -0.0066; one-sided sign test p = 0.0015. All 11 moves of one molecule or more went against the offline sign.
- Spearman "anti-correlation" is NOT the defensible claim (HOLD rho -0.79 depends on the E1 trio). The defensible claim is direction: levers that passed offline lost on public on average.
- Panel losses:

  | Lever | Panel reading | Public |
  |---|---|---|
  | W30 (child-149) | HOLD +0.061 [+0.052, +0.071] | -0.033 vs c147 |
  | E5 (child-147) | +0.047 | -0.005 vs c146 |
  | ICESWAP | MassBank replay net +6 of 213 | -0.035 |
  | Vendor prior K3 | +0.069 | -0.024 |
  | PubChem-lead gate | +0.024 | -0.024 |
  | alpha 0 | +0.192 | -0.059 |

  Sources: `reports/val/read_1202.json`, D-2026-11-24-01, D-2026-11-17-02, EXP_SUMMARY expA52 / expA32.
- HOLD-180 has 0 natural products in 1,200 molecules (`reports/CLASSMIX_RECALL_2026-10-28.md` line 70). Its base top-1 is 0.298 (`reports/expA237/metrics.json`), against R1 0.456 measured on child-106.
- D-2026-12-01-15/-16 allowed child-149 only if D147 >= 0. D-2026-12-01-17 removed that gate before any number. D147 read -0.005, so the original rule would never have submitted child-149.
- D-2026-12-02-03 (00:50 Dhaka) still called expA237 "prior evidence FOR W30".
- The 2 Dec reading that closed E1 is in `read_1202.json` (E1_line_alive false, W15 not pushed) but is not in DECISION_LOG (newest entry is D-2026-12-02-03).

**Why it matters for private:** a rank-1 lever chosen this way has a public expectation of about -0.8 molecules. One W30-sized error in a final pick is about -9 private molecules, which is a drop from the block to well below bronze. E1 is contained today; the habit is not.

**Fix:** the orchestrator writes one binding D-entry:
- (a) Offline panels (HOLD-180, hold, h180, NPX, MassBank replay, enveda-180) may only veto, never approve.
- (b) Any lever that changes rank 1 or 2 needs a one-candidate public probe first, and a likelihood ratio of at least about 6.6 for swap rules (59 molecules at rank 1 vs 9 at rank 2 on the public cut list, `wf1/decomp.out`).
- (c) Pre-registered staging gates cannot be relaxed before their reading.
- (d) No more grid-edge weight searches. A knob reaches public only as the smallest step from the base.
- (e) Log the 2 Dec reading: E1-in-fusion closed at all weights; child-150, -151 and -152 are never queued.

**Expected effect:** avoids repeats worth -0.005 to -0.035 per slot and protects the finals. 0 days to do.

### 4. Pick A is undetermined, and the pick rules decide on public moves below one molecule

**Merges:** eval-transfer P3/P4, replication P1, ops P4, public-composition P8/P9.

**Evidence**
- 46 of 60 public readings are smaller than one rank-1 molecule (`wf1v`).
- D-2026-10-16-03 already says moves below 0.010 are no evidence. Later rules still decide at +-0.002 or 0.003:
  - D-2026-12-01-17 (>= -0.003)
  - D-2026-12-01-11 (Pick A iff D146 >= 0.000)
  - D-2026-12-01-10 (0.510 vs 0.509)
  - D-2026-11-30-07 (adopted at sum 0.000)
  - D-2026-10-31-14 (+0.005)
- Near-identical children have SD 0.003. The best of about 200 by public is about +0.008 (D-2026-11-29-06). Reruns vary by about +-0.002 (D-2026-11-21-05).
- D-2026-12-01-11's chain (child-146 -> child-144 -> child-138/116) stops at child-144, which was never submitted. Its commit is COMPLETE (checked today).
- The D146 reference is another team's published 0.514, not our own run (D-2026-12-01-17).
- The fallback is "child-138 / child-116", i.e. two lines. That contradicts D-2026-12-01-09 (1): Pick A must be the block plus a non-negative own delta.
- Stale constants: about 130 public molecules, 61 at rank 1, and bronze 0.512 (HANDOFF update 9/14, GAP_ANALYSIS). Correct values are N = 127 with truncation, 59 at rank 1, 9 at rank 2, and bronze 0.514 (`wf1/nfit2.py`, board CSV).

**Fix (orchestrator D-entry)**
- **One band, in molecule units.** |d| < 0.008 against a same-day own control is no information. In that case, pick by composition: the line that contains the multi-author consensus layers (ICE/GL, NLC, shortlist) and the fewest layers with negative own evidence.
- **Thresholds.** A lever touching only ranks 2 and below needs at least +0.008. A lever that can change rank 1 needs at least +0.016. Pool repeated pairs before deciding.
- **Pick A ladder:**
  1. F1 (exp375 + g2m), if its reading is at least F0 - 0.008 and its commit and gate pass.
  2. Otherwise child-146 (block + g2m; its -0.002 is no information).
  3. Never child-116 / child-138: they are off-block, with no ICE/GL.
- **child-144.** Submit it once on 3 Dec, because it is a ready, block-different file. It is not a decision input: a 0.514 reading cannot tell "fine" from "g2m skipped, byte-equal" (D-2026-12-01-11 (2)).
- **P144B** is not needed: the base replicates (replication P3).

**Expected effect:** Pick A becomes a block-or-frontier list instead of an off-block one, and choices stop following noise. 0 days.

### 5. No own layer has positive expected value, so every pick wins or loses the private tie by luck

**Merges:** public-composition P5, replication P2.

**Evidence**
- g2m public deltas: +0.002 (c113), +0.004 (c116 on the kmax-10 0.509 base), +0.001 (c126), 0.000 (c138), -0.002 (c146). The three kmax-1 pairs sum to -0.001 (`wf1/subs_all.csv`).
- G1TMF (the g2m pick alone) is 0.007, about 1 molecule.
- The own prior is negative (problem 2). E1 is closed. i1 analogue inserts read 0 / 0 / 0 (D-2026-12-01-03).
- Inserts at rank 3 and below have been neutral; inserts at ranks 1-2 have been negative.

**Why it matters:** g2m is still worth keeping, but only as a tie-breaker that makes our file differ from a big block. It is not a score gain. Don't spend slots on g2m position variants (child-144 vs -146 vs after-fusion). One reading resolves at most about 0.0026 against +-0.0005 rounding.

**Fix:**
- Log "g2m = 0 on kmax-1 bases; kept only as a differentiator".
- Any new own layer goes in at rank 3 or below and must read at least +0.008 against a same-day parent before it counts.

**Expected effect:** frees slots and GPU for problem 1. 0 days.

### 6. The final-selection procedure is not locked, and the Kaggle auto-select fallback would pick two non-hedged lines

**Source:** ops P5.

**Evidence**
- No D-entry names the final submission refs, the selector or the date.
- The deadline is 14 Dec 23:59 UTC (15 Dec 05:59 Dhaka).
- If nothing is selected, Kaggle's usual auto-select takes the best public scores: child-116 (0.513, ref 58858820) plus a 0.512 line. Both read vtlp and x1full. That auto-select behaviour is UNVERIFIED for this competition, and it is UNVERIFIED whether the CLI can select.

**Fix:** a D-entry fixing the two refs once problems 1 and 2 resolve:
- Selection on 13 Dec, done by Rafi in the web UI. **Needs Rafi.**
- A fallback rule if eligibility news arrives.
- A reminder in the Grok deadlines sheet.

**Expected effect:** removes a last-day failure mode that could cost the medal outright.

### 7. Ops fragility: the live submit gate is uncommitted in a stale checkout, final-pick evidence is uncommitted, and continuity files are stale

**Source:** ops P6/P7/P9.

**Evidence**
- The main checkout `main` is at becaeac, 234 commits behind origin/main 0f0608c, with 413 dirty entries.
- The local `scripts/submit_gate.py` falls back to 2 a day (origin has 5) and has a manifest check that is not on origin.
- The production worktree has untracked `reports/val/c145..c150n` and `read_1202.json`.
- Production HANDOFF.md is 2,989 lines.
- The main checkout's HANDOFF is dated 25 Nov and its DECISION_LOG ends at D-2026-11-20-19. Its CLAUDE.md banner still says best public is 0.439 and refers to account "k 4" (retired).

**Fix (agent):**
- Commit the four modified gate/config files on a branch, review, merge, then fast-forward main after backing up `reports/`.
- Commit and push `reports/val/c145..c150n` and `read_1202.json`.
- Write a lean current-state HANDOFF.
- Do not prune worktrees before 15 Dec.

**Rafi:** OK to mark the stale CLAUDE.md banners superseded.

**Expected effect:** protects the submit path and the evidence behind the picks. About 0.2 day.

### 8. A third-party analog ranker would be a disqualification risk if it reaches a final pick

**Source:** frontier A3-P4/P5.

**Evidence**
- `wf1/a3_analog/analog_core.py` has no training code (no lgb.train, no LGBMRanker).
- `analog_ranker3.txt` is a lambdarank model with 19 features, shipped in v66ag from an unnamed private dataset.
- Host rulings require reproducible weights (memory `enveda-compliance-rulings.md`).
- The same concept as rank-3 analogue inserts (i1) read 0.000 three times (D-2026-12-01-03).
- v66ag's +0.005 over parent512 rests on dennis6886's claim (UNVERIFIED) and is in any case below one molecule.

**Fix:**
- At most one public test: F1 + v66ag cells 30/32, with cell 32 right after the VT cell.
- Adopt it only if it reads at least +0.008 over F1 on the same day.
- Retrain the ranker with our own code (Kaggle CPU kernel) only after that. Otherwise close the line.

**Expected effect:** about 0 to +0.004. Low priority.

### 9. Lower-impact items

- **Misdiagnosed gold reservoir (public-composition P7).**
  - D-2026-12-01-04 assumes "most of the gap is class-2 rank 1" from numbers that do not measure class shares.
  - 28-55 of 127 public truths are absent from the top 25 of the 0.509 cut list (`wf1/decomp.out`). That is the only reservoir large enough for gold, and nothing in hand converts it.
  - Any gold attempt must come from a candidate-only probe that resolves at least 2 units (0.016).
- **Hidden-rerun timings are never logged (replication P5).** Write per-cell start/end times and the ICE/GL budgets actually granted to `/kaggle/working` in every final-pick candidate. F1 must still fit 9 h with NLC, shortlist and ICE/GL. ICE/GL clipping is silent.
- **CLI hiccups near 00:00 UTC (ops P8).** On 13-14 Dec, pause other projects' local chains and check submissions by hand at about 00:30 UTC.
- **31 Enveda scheduled tasks, 29 of them October leftovers (ops P10).** Disable them after the finals or with Rafi's OK.
- **Ruled out (no action):**
  - Replication drift: unchanged forks reproduce their sources (replication P3).
  - Duplicate metric keys: 0 of 400 in child-106 and child-146 (`wf1/verify/dup.py`).
  - Heavy de novo methods: MS2Forge, MS-GPT and FRIGID are already closed.

---

## 13-day plan (3-14 Dec, 5 slots/day, about 60 slots)

### Decision rule (applies to every reading)

- The unit is one public rank-1 molecule = 0.00787 (N = 127, truncated display).
- **Pairing:** every reading is paired with a same-day own control where one exists.
- **Thresholds:**
  - |d| < 0.008: no information.
  - A lever touching only ranks 2 and below needs d >= +0.008.
  - A lever that can change rank 1 needs d >= +0.016, plus a one-candidate probe first.
- **No-information default:** the list closest to the multi-author consensus (block / exp375 layers) with the fewest own-negative layers.
- **Offline panels** can only veto.
- **Gates:** a pre-registered gate is never relaxed before its reading.
- **Final picks** are chosen by these composition rules, never by maximum public score. Picking the best of 60 readings adds about +0.008 of pure selection noise (D-2026-11-29-06).

### 3 Dec (queue empty now: fill it before 00:00 UTC 3 Dec; the hourly submitter can take later additions during the UTC day)

1. **child-144** (`rafiurrahman01/enveda-exp002-c144-icegl514-g2m`, COMPLETE, gate PASS per D-2026-12-01-11). Ready now and block-different. It is not a decision input.
2. **F0** = shalukumari456 exp375 unchanged, a control on our account. Never a final pick. Needs a commit run today.
3. **F1** = exp375 + our g2m. Pick A candidate. Needs a commit run today. Pre-register: F1 >= F0 - 0.008 -> Pick A = F1.
4. **x1own twin of child-137.** Push K2 now. Queue the twin only if K2 passes its sanity gate and the twin's commit passes `submit_gate.py`. If it is not ready on 3 Dec, it moves to 4 Dec.
5. Leave the slot empty unless a frontier pull turns up a verified line that is not yet tested. An empty slot costs nothing; a noise slot pushes choices toward noise.

**Same day, no slot:**
- Log the D-entries for problems 3, 4 and 5 (rules, Pick A ladder, 2 Dec reading).
- Commit the evidence and gate files (problem 7).
- Rafi: bump forum 762314.

### 4-5 Dec

- Read F0, F1, child-144 and the x1own twin.
  - If F0 does not reproduce about 0.516 (more than 0.008 low), the claimed frontier is not real on our account. Pick A falls back to child-146.
  - If F1 passes, Pick A = F1.
  - If the x1own twin is within 0.008 of child-137, Pick B = that twin. Otherwise Pick B = child-113, after a metadata check.
- One slot: **F2** = F1 + v66ag analog/agree (cells 30/32, agree right after VT). It is a probe only, judged against F1 on the same day; adopt at >= +0.008, otherwise close. Check the runtime under 9 h, since the analog stage has a 6.5 h cap.
- One slot, optional: the dennis6886 0.515 or jcag line unchanged, if the diff shows a layer that is not in exp375.
- Pick B should also get the frontier layers if they are licence-clean and free of x1full/vtlp. Build **B2** = x1own child-137 + NLC + shortlist + ICE/GL. Read it against the x1own twin.

### 6-12 Dec (steady state)

- Daily frontier scan, scripted: kernels list sorted by score, plus the leaderboard join. Any new verified line above our best gets one fork plus control (2 slots) and is adopted only under the rule above.
- **At most 1 slot a day on a gold side bet,** and only as a candidate-only probe that resolves at least 2 units (0.016). Target: absent-truth recall (28-55 of 127 public truths not in the top 25), e.g. PubChem channel ranks 6-25 into final slots 11-25. Recall-only probe answer mass does not count; the full-list child needs >= +0.008.
- Unused slots stay unused. Repeat submissions of the same file give no information.
- Every final-pick candidate logs its cell timings in the hidden rerun.

### 13 Dec

- Final D-entry: Pick A = F1 (or child-146), Pick B = clean eligibility line (x1own twin / B2 / child-113). The rationale is composition and eligibility, not public rank.
- Rafi selects both in the web UI and confirms in chat. Grok deadlines-sheet reminder.

### 14 Dec

- No new levers.
- Pause other local chains and check submissions by hand at about 00:30 UTC.
- Verify that both selections show in the UI.

---

## Build first / stop

**Build first, in order:**
1. F0 + F1 (exp375 lineage + g2m).
2. x1own K2 and the clean Pick B twin.
3. D-entries for the decision rule, the Pick A ladder and the 2 Dec reading.
4. Commit evidence and gate files.
5. B2 (frontier layers on the clean line).
6. F2 analog probe.
7. Final-selection D-entry.

**Stop now:**
- E1 at any weight; child-150, -151 and -152.
- W15 / W30.
- ICESWAP, arbiter and forward-model rank-1 rules.
- Own tier prior anywhere except the eligibility line.
- g2m position variants.
- P144B replication probes.
- Tier-order probes that resolve less than 2 units.
- Offline grid searches on HOLD-180 / hold.
- Two-step transform libraries.
- De novo generators (FRIGID, MS-GPT, MS2Forge).
- Panel-based class-share targeting.

## Needs Rafi

- Forum 762314 host answer (vtlp / vtpid / x1full eligibility).
- Final selection in the web UI on 13 Dec.
- OK to mark the stale main CLAUDE.md banners superseded.

## Unverified

- The exact public scores of v66ag, jcag and exp375. The API gives no score; the team bests 0.518 / 0.516 are verified.
- Kaggle auto-select behaviour, and CLI selection, for this competition.
- child-113's full input eligibility.
- Live GPU quota on account 1 since 18:30 UTC 1 Dec.
- The current block's real rank-1 rate (R1 0.456 was measured on child-106).
- Whether the private bronze line falls inside the block's private cluster. This is inferred from public structure.
