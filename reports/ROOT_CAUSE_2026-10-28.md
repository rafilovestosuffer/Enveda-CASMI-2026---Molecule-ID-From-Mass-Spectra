# Root cause: why we are at 0.466 — 28 Oct 2026

## 1. Answer

The cause is not bad luck, a broken kernel or too few submissions. Our score is the public lineage's score: c060b, c078b-a and the other forks we took from the clump. All of our own work together added +0.001. That comes from c064b r3, which is below the one-molecule noise floor.

We have no ranking component of our own. The top teams do. Most of them have a trained, structure-aware way to order same-formula isomers, and some have a whole pipeline of their own fused with the public one. On the real test, about 4.2 RR units (0.033) sit at ranks 2–25 of our lists. The gap to gold is about 1.4 molecules, and the gap to 0.513 is about 6.

We never attacked that reservoir, for two reasons:
- We did not have a meter that could see it. No offline panel has ever predicted a public gain.
- From 17 to 26 Oct the effort went to the class-3, generated-candidate and networking line, which every team reports as flat.

Rank 484 is a position in a tie. We were #97 with 0.455 on 19 Oct and #125 with 0.465 on 24 Oct. We dropped because about 450 teams copied the same 0.466–0.472 notebooks.

## 2. Evidence by cause, largest first

**N_public = 127 (verified).** Eleven one-answer probes fit only N = 127, 254 or 381 under display truncation. Examples: 0.417 = 53/127, 0.188 = 24/127 (rounding would give 0.189), 0.015 = 2/127. N = 267 fails. Source: CLI submissions list, re-checked here. So 1 molecule = 0.0079, and private is about 273 molecules. Every "127 or 267" note in the repo is out of date.

### Cause 1: no ranking component of our own (about 3–6 molecules)

- **Where the points are.** The c027 top-1-only probe read 0.417 and the full list of the same c027 read 0.450 (CLI, 17–18 Oct). Ranks 2–25 therefore hold 4.19 RR units.
- **A correction.** DIAGNOSIS_2026-10-26.md:11 pairs 0.417 with 0.454. But 0.454 is c027 plus PubChemLite, a different list. That pairing inflates the tail to 4.70 units.
- **Recall.** With the corrected tail, our lists hold the truth for 0.503 / 0.555 / 0.579 of the public set, depending on the rank shape (dbdrop / HOLD / class-3; tmp/rootcause/bounds_skeptic.py). That means 53–63 molecules are absent, not "about 69" (D-2026-10-22-04 counted RR units as molecules).
  - Perfect re-ranking would give 0.503–0.579.
  - Gold (0.477) can be reached by re-ranking under every shape.
  - Under the dbdrop shape, 0.509 and 0.513 cannot be reached by re-ranking alone.
- **The misses are same-formula isomers.** 178 of 185 NPX dbdrop top-1 errors with the truth in the list are same-formula (HANDOFF.md:615). Discussion 743254 says about 98%; 745468 says formula is right more than 95% of the time.
- **What top teams do (partly visible).**
  - Heliosli built a trained GNN+transformer isomer overlay on the 0.468 notebook (pulled notebook, cell 26). It skips lists with lib ≥ 0.9 and freezes train candidates. Their team went from 0.464 to 0.483 (unverified that the overlay is the cause).
  - In 748524, LambdaRank with 1–2-bond fragment features gave +0.03 to +0.04 on the leaderboard.
  - Untrained MetFrag-lite did not transfer to the leaderboard (743254 reply), which matches our expA178.
- **Independent pipelines exist.** pikachu was at 0.481 on 7 Oct and MarvinTMB at 0.484 on 8 Oct (16 submissions, none since), before any public notebook passed 0.44 (reports/lb_2026-10-08/09). Savko went from 0.452 to 0.498 in 3 days after the public 0.464 appeared. That is +0.034, more than one isomer overlay explains, and fits fusing an independent engine with the public one. We have nothing of our own to fuse.
- **Open question: the class mix.** D-2026-10-19-09 uses 28/20/52 (class 1/2/3; DECISION_LOG.md:107). If that mix were right, the ceiling without any class-3 hit would be about 0.48, and Savko would need class-3 points. Our own 59.2 RR units bound class 3 at about 41% or less. The mix has never been fitted from the probes we already have. Until it is, "gold is a re-ranking problem" is the best-supported hypothesis, not a measurement.

### Cause 2: our offline meters are biased the same way, so we picked the wrong ideas

- **Four robust wrong-sign misses** (public loss of 2 molecules or more):

  | Change | Offline | Public |
  |---|---|---|
  | c001 alpha 0 | nospec +0.192 | −0.059 |
  | c016 learned gate | fold0 dbdrop +0.024 | −0.024 |
  | pclock | NPX dbdrop +0.118 | top-1 −0.086 |
  | c066 | dummy end-to-end +0.0063 | −0.050 |

  Sources: EXP_SUMMARY:50, 108, 133, 204, 214; CLI.
- **The gate was never met.** D-2026-10-09-04 requires at least 5 pairs with at least 80% sign agreement. calibration_pairs.json still says "not calibrated". The earlier "35 pairs, 35% agreement" figure counts near-duplicates (c038 and c040) and 1-molecule readings, so do not quote it.
- **A shared bias that no panel can detect.** On every panel the truth is a train.parquet structure (HOLD-180: GOLD_PLAN F11). Hidden class-2 and class-3 truths have no public spectra (data-description.txt:19-21). Our final lists are about half train structures: 49.9% of rank 2–5 slots and 47.0% of rank 6–25 slots (tmp/rootcause/skeptic/trainfrac.py, dummy output). So any signal that favours train-like or famous structures gains offline and loses on public:
  - popularity
  - E1
  - pool membership
  - encoders trained on train structures

  This matches the one-way errors (memory notes enveda-fame-bias, enveda-harness-leak).
- **HOLD-180 is not an NP panel.** is_np is False for 1,200 of 1,200 molecules (mols.parquet; pc_dump.py:205,343). In 748524, an S2-like held-out panel overstated the leaderboard gain by about 3–4x.
- **Top-1-only probes were read as MRR.** c028 lost 3 rank-1 molecules (0.393 vs 0.417), yet its MRR was 0.454 vs 0.454 (D-2026-10-22-09). The expA180 kill (D-2026-10-27-01) partly rests on that misreading.

### Cause 3: effort went to a line with a low ceiling

- **Class-3 / generated / networking line:** about 27 of 72 submissions and about 35–40 GPU-h, for a net public effect of about +0.001. Its measured ceiling was about 5.3 molecules (lean-DSWAP 0.042, D-2026-10-22-09). One +1-molecule probe (genlock, D-2026-10-17-04) kept it alive for 10 days.
- **GPU (lower bound):** 163.2 GPU-h in total (tmp/rootcause/gpuh_rows.json):
  - 65.0 h (40%) on panels
  - 25.2 h on E1 (public −0.009 / 0.000)
  - 23.2 h on k4 timing
- **Isomer ranking:** 0 submissions and CPU only until 26 Oct, although the 0.417 vs 0.450 reading had been available since 18 Oct.
- **Children and ports:** 0 of 27 own children gained a molecule; 8 lost at least one (CLI; tmp/rootcause/subs_class2.py). Submission volume is not the gap: we have 74, against a top-30 median of 67 (tmp/lb1028).

### Cause 4: clump identicality (rank, not score)

- **Board shape:** 555 teams are at ≥ 0.466, and we sit in a 76-team tie at ranks 480–555. 121 teams are at ≥ 0.472, but only 33 are strictly above it. Only 17 are above 0.476.
- **Thresholds for a new submission today:** top-100 needs ≥ 0.473 (+0.007) and gold needs ≥ 0.477 (+0.011, about 1.4 molecules).
- **The line moves:** gold went from 0.451 to 0.476 in 15 days (CLAUDE.md 13 Oct; GOLD_PLAN_2026-10-28:7).
- **Private:** teams with near-identical submissions move together on private. Only a lever the clump lacks can lift a private rank.

### Cause 5: recall lost at the PubChem shortlist (about 4 molecules, range 2–9; NP transfer unverified)

- On HOLD-180, 283 of 1,200 truths (23.6%) are lost at the PC_N1 = 5,000 shortlist; the window itself loses 34 (tmp/rootcause/h180.py).
- pcdeep only re-ordered the same shortlist. PC_N1 itself has never been tested.

### Ruled out as causes

- **Formula or adduct.** No timsTOF molecule out of 179,693 has median error above 10 ppm; the maximum is 7.1 ppm (tmp/rootcause/ppm.py).
- **Timeouts.** Six full-size reruns took 9,518–12,858 s out of 32,400 s, with 400/400 rows each.
- **Duplicates or short lists.** None found (dupcheck.py, 60 rows).
- **Seed noise.** c001 scored 0.433 on two separate runs.
- **Submission count.**
- **Missing databases.** COCONUT is 96.6% inside the engine-1 pool.

### Unverified risks

- **c078b-a's neural stage may never run on the hidden test.** Cell 57 sets `_n78_strict = not IS_RERUN`, so on the scoring rerun any exception silently restores c064b. ICE, GL and N1 have the same try/except fallback (cell 42 lines 109–129). The health print is also unreliable: it said "ICE NOT RUN" in a run where ICE scored 371/371.
- **Two other gaps.** The hidden adduct mix is unknown, and the hidden-run wall time has never been measured.

## 3. What this changes in the plan (47 days)

1. **Decide account compliance before anything else (Rafi only; 0 compute).**
   - rules.txt:9 forbids signing up to Kaggle from multiple accounts, and private sharing outside a team is not permitted.
   - k4 (shahedtheboss) accepted the rules and ran team code on competition data (memory note enveda-extra-accounts; reports/val/k4-timing). Account "3" is configured too. Neither is a team member.
   - Your own rule is "one account only; never use another person's account".
   - A disqualification costs more than the whole 1.4-molecule gap. Until you rule on it, stop using k4 and account 3. Only rafiurrahman01 and teammate rhrh are clearly inside the rules.
2. **Cheap checks before building more (1 slot plus CPU, this week).**
   - (a) Submit c078b-a once with strict mode on the rerun. An ERROR result means a stage fails on hidden data; a normal score confirms the neural, ICE, GL and N1 stages run.
   - (b) Fit the class mix jointly on CPU from the probes we already have (poolsub, e2sub, pcsub, gensub, F1G, G1G, top-1 vs full, pcdemote). If class 3 is ≤ 41%, gold is a re-ranking target. If it is near 52%, 0.48 is the ceiling without class-3 hits.
   - (c) Correct the logs: 0.454 → 0.450 for the same-list full score, 4.19 RR units, about 53–63 absent molecules, N = 127.
3. **Main bet: a trained isomer reranker (at least 60% of effort).**
   - Finish expA181 to its pre-registered rule.
   - If it fails, build a neural peak-to-fragment model in the Heliosli / 748524 style, not more hand-tuned features.
   - Expected effect: +1 to +3 public molecules, the size of the Heliosli and 748524 gains. That is enough for top-100 and possibly gold; it is not enough for 0.50+.
   - Ship the weights, training code and data date in a public dataset (751373).
4. **Provenance-prior probe (1 slot).** For gated molecules only, move train-structure candidates below non-train ones from rank 2 onward, with rank 1 unchanged.
   - No panel can test this, because every panel truth is a train structure.
   - romantamrazov (0.472) and Heliosli use this signal in some form.
   - Unverified: that hidden structures are disjoint from train. Confirm compliance first; it uses only train.parquet and the published class definitions.
5. **Test-like validation: build a reduced version, not the full 1,200–4,600-molecule meter.**
   - Resolving +2 private molecules (ΔMRR 0.0073) needs about 1,200–4,600 molecules (σ 0.10–0.20). That is more than one account can run.
   - Build instead:
     - an NP-matched HOLD-180 subsample of about 400 molecules
     - own spectra removed from every library
     - final-cell variants replayed on CPU from stage dumps
     - a 0.25–0.3 shrinkage factor applied to every gain
   - Fix the calibration rule before any number. It must reproduce the sign of the class-2 losses (c001, c016, pclock), not c066/c068: a panel with truths kept in PubChem has almost no class-3 molecules.
   - Cost: about 3–4 GPU-h for the base run, plus fold-safe retraining whose cost is not measured.
   - Use it as a veto and direction meter only. A pass means "worth a slot", not "expected gain".
6. **Secondary: PC_N1.** Score the whole ±10 ppm window, or raise PC_N1 to 15,000, on HOLD-180 on CPU, with the rule pre-registered. Expected effect 0.5–3 RR units if it transfers to NP molecules (unverified).

Final picks, private first:
- one clump-parity pick: c078b-a or c064b r3, depending on result (2a)
- one independent-mechanism pick, only if item 3 passes

Treat the romanrozen rebase (0.468 / 0.472) as parity tuning. Do not count it as evidence, whatever expA177 said.

## 4. Process changes

- **Public readings.** A reading under 3 molecules (0.024) is noise. Adopting a change needs two independent readings. Killing one needs a loss of at least 2 molecules or a leak-free offline failure.
- **Top-1-only probes.** They are not MRR readings. Never use one to kill an MRR-level mechanism.
- **Calibration gate.** Make D-2026-10-09-04 a hard precondition for every meter. After each public score, record the pair against every panel in calibration_pairs.json.
- **Panel types.**
  - NPX / fold0np / famous-molecule panels: do-no-harm checks on plumbing changes only.
  - Panels whose truths are train structures: never used for popularity, provenance or train-trained-encoder levers.
- **Kernels.** Strict mode on the rerun. Fix the health print so it reports success as well as failure.
- **Probes.** At most 1 per day, and only when its answer changes what the main bet builds next.
- **GPU ledger.** Weekly, per line of work. Kill a line after 10 GPU-h without at least +1 molecule on the calibrated meter. Run timing once per kernel version, not per child.
- **Ports.** Port public levers within 24 h, but book them as keeping parity, not progress.
- **Class-3 / generated / networking.** Stays closed unless the class-mix fit (2b) shows class 3 is where the top teams score.
- **Merger.** Your call by about 1 Dec. It only helps with a team that has an independent ranker (the 8–12 Oct early group). The yves mouaha offer (750572) is public-lineage, so it adds no diversity.

**Not verified in this pass:**
- what Savko, Parfionov, pikachu and CHU1PC actually run
- whether Heliosli's 0.483 comes from the overlay
- the hidden class mix
- whether c078b-a's stages ran on the hidden test
- NP transfer of the HOLD-180 numbers
- who wrote the 752297 and 751373 answers (CLI authorName is blank)
- the per-account split of GPU hours

Scratch scripts are in C:\Users\Rafi\Desktop\ENVEDA-CASMI\tmp\rootcause\ and its skeptic\ subfolder.