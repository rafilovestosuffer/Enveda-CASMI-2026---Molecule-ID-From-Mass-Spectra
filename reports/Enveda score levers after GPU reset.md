# Port the 0.477 recipe, then bet small

From the 31 Oct reset to 14 Dec, the team should use GPU first to reach parity with the public clump, and second for a few small own bets, each behind a gate. **The highest-value GPU run left is a ~0.5 GPU-h port of the public 0.477 recipe onto our child-078b-c base.** The recipe is busyaprime's fragment-check merge on the leader-safe 0.75 neural order. **Both public medal lines below gold now sit inside one block of 414 teams at 0.477** (silver rank 218, bronze rank 436; V). Our 0.466, at rank 808 of 4,366 (V), is 0.011 below that block, about 1.4 reciprocal-rank (RR) units on the 127-molecule public set (I). At the reset, all three armed chains should run with their scripts unedited. Three rules change in DECISION_LOG before 00:00 UTC:

- **expA184 S1** gets its two registered epochs (cap 2.0 GPU-h; a projected shortfall counts as "no reading"). The current 0.5 h cap could cut training short, because nobody has measured the T4 step rate.
- **child-078b-c's reading** no longer promotes it to slot 2 or closes anything. The 0.472 block it was built to match is now below bronze, and its −0.002 closure line would close the port on noise.
- **child-082** becomes the base only after a CPU displacement check. Its gain on the NP hold panel comes from 25 new PubChem-lead promotions caused by z re-normalisation, while the recall-only arm gains +0.0003 (V\*). That mechanism family lost 0.086 top-1 on public (V).

The own bets are small. child-082 and child-076 are each worth less than about one molecule in expectation (L). expA184 (FRAGX-PB, ≤ 12 k4 GPU-h) is the only own line that targets the dominant error, the rank-1 choice among same-formula isomers, and has a public precedent. Its authors put its chance of adding a public molecule at about one in ten (L). The final picks are **A = the child-078b-a lineage plus every own lever that clears its logged gate, and B = the same stack plus the port**. The two differ only on the public recipe, so the better of them stays level with the block whichever way that recipe holds up on private. Candidates freeze on Sat 5 Dec, both scoring reruns finish by Fri 11 Dec, and the picks are logged and selected by Sun 13 Dec. The plan uses about 50 of the ~420 reliable GPU-h on rhrhrhrhrh and shahedtheboss (I) and keeps the rest in reserve. The reason: every public gain since 13 Oct came from ports, and four offline gains turned into public losses (L/V). The binding constraint is evidence, not GPU. Gold needs roughly +2–4 private molecules above the block (I), and nothing in the evidence supports that. Silver or bronze depends on reaching parity plus small real gains from our own levers.

*Labels follow the notes:*
- *(V): verified by the note author in a results file, CLI record, notebook or source code.*
- *(V\*): recomputed read-only from stored outputs.*
- *(L): logged by an agent in DECISION_LOG, HANDOFF or a report, without the results file being opened.*
- *(C): a claim inside another team's public notebook, read verbatim through the official CLI and not reproduced.*
- *(I): inference.*

*Literature numbers are (V), copied from the primary source. One public molecule is 0.0079 (N = 127), and the private set is about 273 molecules (L).*

## A 414-team block at 0.477 now holds both medal lines

The board has moved since our last submission:

- **Field and lines.** The leaderboard CSV taken on 30 Oct at 09:23 UTC lists **4,366 ranked teams. Rank 1 is 0.517, the gold line (rank 18) is 0.482, and the single score 0.477 covers 414 teams at ranks 48–461** (all V). The repo's medal formula therefore puts both silver (rank 218) and bronze (rank 436) inside that block ([LB CSV](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/research_notes/Enveda%20score%20levers%20after%20GPU%20reset/evidence/enveda-CASMI26-molecule-id-mass-spectra-publicleaderboard-2026-10-30T09_23_02.csv); [analysis](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/research_notes/Enveda%20score%20levers%20after%20GPU%20reset/evidence/lb_analysis.txt)).
- **How the block grew.** It held 2 teams on 27 Oct and 72 on 28 Oct (V). It grew after busyaprime's "Two 0.472 Fixes, Merged the Right Way" was first read at 0.477 on 28 Oct (C) ([busyaprime](https://www.kaggle.com/code/busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way)).
- **Our position.** We have not submitted since 28 Oct 07:48 UTC and have slid from rank 636 to 808 at 0.466 (V). We are 0.011 below the block and 0.016 below gold, about 1.4 and 2.0 RR units (I).
- **Tie order.** The block is mostly ordered by arrival: in 1,338 of 23,805 early/late pairs (5.6%), the later arrival ranks higher (V). If ties go to the earlier submission, a team that reaches 0.477 now lands near rank 460, below the public bronze rank (I). This tie-break rule is a participant's claim that the CLI cannot verify.

**Parity is therefore necessary but not sufficient.** Inside the block, small real differences on the private set decide the medal.

**Our own record explains why the plan rests on a port.** Every public gain since 13 Oct came from ports of public-lineage changes (all V, CLI, [submissions](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/tmp/subs_1028.csv)):

| Port | Public gain |
|---|---:|
| rel > 150 | +0.004 |
| CC BY engine-2 set | +0.005 |
| E2R2 | +0.002 |
| PubChemLite | +0.004 |
| gluzdov v19 rebase | +0.010 |
| sanpier's neural RRF | +0.001 |

Over the same period, "0 of 27 own children gained a molecule", and all own work together added +0.001 (L) ([ROOT_CAUSE](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/ROOT_CAUSE_2026-10-28.md)). **Four offline gains became public losses** (L offline, V public):

| Change | Offline gain | Public result |
|---|---:|---:|
| child-001 | +0.192 | −0.059 |
| child-016 | +0.024 | −0.024 |
| pclock | +0.118 | −0.086 top-1 |
| child-066 | +0.0063 | −0.050 |

No offline meter has met the D-2026-10-09-04 calibration gate, and `calibration_pairs.json` has read "not calibrated" since 11 Oct (V). Public noise is large. The standard error of a difference is about 0.016, i.e. two molecules (L). In the project's split simulation, the best of 5, 10 or 20 zero-effect variants reads +0.013, +0.018 or +0.022 on public and about 0.000 on private (L) ([PRIVATE_LB_POLICY](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/PRIVATE_LB_POLICY_2026-10-16.md)). The same winner's curse applies to the 0.477 recipe, which survived hundreds of public trials across the field (I). The port is therefore a parity hedge, not progress to be booked.

**The error that remains is a same-formula rank-1 choice:**

- **Rank profile on public.** child-064b r3 has the truth at rank 1 for about 55 of 127 molecules and at rank 2 for about 4. Ranks 3–25 hold about 2 RR units (L, arithmetic on V probes) ([DECISION_LOG](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md)).
- **The absent count is not identified.** Codex showed that 2 RR units can be anything from 6 to 50 hits in the tail (I) ([CODEX_SCORE_AUDIT](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/CODEX_SCORE_AUDIT_2026-10-28.md)).
- **Isomers dominate the errors.** Same-formula isomers are 178 of 185 head errors on NPX dbdrop (L) ([EXP_SUMMARY](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/EXP_SUMMARY.md)).
- **Class 3 has paid little.** On the real test it has contributed at most about 2 molecule-equivalents, and the generated top-1 is right for less than one molecule (V CLI).
- **The literature agrees on where the signal is.** On the formula-matched MassSpecGym track, fragment-level forward models reach 36–50% HR@1, depending on the test subset. Fingerprint and contrastive models reach 10–23% (V) ([GLACIER](https://arxiv.org/html/2606.29161v2); [MSG leaderboard](https://raw.githubusercontent.com/pluskal-lab/MassSpecGym/main/results/simulation_bonus.csv); [MSG in the Wild](https://arxiv.org/html/2606.19624v2)). Spectrum-blind PubChem order puts 49.98% of public-library truths first, but only 61.04% in the top 20 (V).
- **The public frontier's last step is exactly this kind of decision.** It is a gated swap of a same-formula contender from ranks 2–6 into rank 1 (C).
- **The class mix stays unidentified.** The class-3 share is bounded only to 0–0.558 (L) ([CLASSMIX](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/CLASSMIX_RECALL_2026-10-28.md)).

## Keep the three chains, change three rules before 00:00 UTC

Three chains wait under the supervisor, one copy each (V) ([managed chains](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/tmp/chains/managed.txt); [push log](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/post_reset_push.log)):

- **c076c078bc** on rhrhrhrhrh: child-078b-c, then the t-c076 code-path test, then child-076.
- **c082** on rhrhrhrhrh: child-082.
- **nis** on shahedtheboss (k4): expA184's S1 GPU pilot, then the S2 seeds.

Every Kaggle account is at or over 30 GPU-h until the 31 Oct 00:00 UTC refresh. The 24 Oct precedent shows that the overdraft is forgiven at the refresh (V) ([HANDOFF](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md)). The first push attempts come at about 00:13 UTC for child-078b-c and child-082 and at 00:19 UTC for S1. The four rhrh kernels together cost about 2.0 GPU-h (I). Editing a running chain script risks duplicate pushes and orphan processes (L) ([memory](file:///C:/Users/Rafi/.claude/projects/C--Users-Rafi-Desktop-ENVEDA-CASMI/memory/taskstop-leaves-orphans.md)). The script mechanics therefore stay as they are, and the changes go into DECISION_LOG and one kernel argument.

| Chain and kernel | Decision | Change before it runs | Reason |
|---|---|---|---|
| c082: child-082 = child-078b-a with PC_N1 5,000 → 15,000 (rhrh, ~0.4 GPU-h; I) | **Keep the push** | Before the reading, log two extra conditions on the switch to base: a public drop of ≥ 0.010 (a score ≤ 0.456) blocks it, and the CPU displacement check below must pass. Until both clear, build new children on child-078b-a or child-078b-c. | Its NP gain comes from promotions created by re-normalisation. The pre-registered panel removes the truth from the pool, so it never scores a promotion that displaces a correct base leader. |
| c076c078bc: child-078b-c (rhrh, ~0.4) | **Keep the push; the reading decides nothing** | Amend D-2026-10-28-08: no slot-2 replacement and no closure of w_mid > 0.25. Read its Gate B count by hand before the port reuses its recipe. | The 0.472 block (119 teams, ranks 496–614) is now below bronze (V). Both of its thresholds are under half a molecule. |
| c076c078bc: t-c076, then child-076 (rhrh, ~1.2) | **Keep; D-2026-10-28-06 unchanged** | Commit Codex's working-tree fixes, without changing them, so that the submitted code is reproducible. | This is the most test-like own evidence (+1.5 molecules on lean probes, V). The expected effect is under one molecule (L). |
| nis: expA184 S1 pilot (k4) | **Change compute only** | Log the change: 2 epochs are binding, the wall cap is 2.0 GPU-h from boot, and a projected shortfall after 200 steps is "no reading". Set `--max-hours 2.0` in the pilot kernel before 00:19 UTC. The KILL line, the S2/S3 gates, the 12 GPU-h line cap and the Wed 4 Nov review stay unchanged. | 7,498 steps in 0.5 h needs about 5–6 steps/s (I). No GPU step rate exists, and the TPU host ran at 6.4 s/step (V). |

### The child-082 normalisation risk and the check that settles it

**What expA182 showed.**

- **The risk was flagged before any run.** expA182 was pre-registered with the preference order A1c > A2c > A1 > A2 because CLASSMIX had warned in advance about the normalisation. Widening the shortlist changes the mean and standard deviation of zf, raises S and so yields "more PubChem-lead promotions, the pclock failure mode". A synthetic smoke showed S at 2.51 for A0, 3.00 for A1 and 2.51 for A1c (L) ([CLASSMIX](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/CLASSMIX_RECALL_2026-10-28.md)).
- **The calibrated arms failed and A1 passed.** The calibrated arms failed the NP gate at +0.0003. A1 passed (points V\*, intervals L) ([D-2026-10-29-08](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md); [pcn1 outputs](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/val/pcn1/)):
  - **N (NP hold panel): +0.0076 [+0.0051, +0.0105], with rank-1 +25 / −0 and one new wrong promotion.**
  - **H (HOLD-180): +0.0215 [+0.0177, +0.0255], with rank-1 +0 / −0.**
- **The NP gain is almost entirely promotions.** The read-only recomputation shows the N gain is almost all those 25 promotions. The recall-only arm adds only +0.0003 (V\*).

**Why that matters for the hidden test.**

- **The panel cannot see displacement.** It removes the truth from the pool and assumes lib_max < 0.9, so it can never score a promotion that displaces a correct base leader (L).
- **On the real test, displacement is the documented failure.** Where the PubChem lead disagreed with the fused top-1, the lead was right 0 times and the fused list 13 times. Forcing PubChem leads to rank 1 cost 0.086 top-1 (V CLI).
- **The recall half of the lever is small on NP-like molecules.** The NP panel loses only 2.4% of in-window truths at the shortlist (L), and CLASSMIX bounds the public effect at about 0–0.5 molecules (L).

**The check costs 0 GPU-h.**

- **Setup.** Rerun expA182's two N-panel CPU kernels on rafiurrahman01 (about 3–3.5 h wall each; L). Keep the truth in the pool, run only arms A0 and A1, and use the same targets and seeds.
- **Why this geometry isolates the risk.** The channel skips pool keys (L), so in this setup every new A1 promotion can only displace the base leader.
- **Pass rule.** **Pass if new A1 promotions are ≤ 0.5% of the panel (≤ 14 of 2,818).** This is the registered wrong-promotion bound, applied to the geometry the original rule could not see.
- **Fail rule.** A fail keeps PC_N1 out of both picks, with no A1c and no retuning, as the registered FAIL clause requires.

Logging the ≥ 0.010 block now also removes a live conflict. D-2026-10-29-08 lets only a hidden-run failure stop the switch. PRIVATE_LB_POLICY rule 1 blocks any change whose public reading drops by ≥ 0.010 (L) ([PRIVATE_LB_POLICY](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/PRIVATE_LB_POLICY_2026-10-16.md)).

### Why child-078b-c runs but decides nothing, and why S1 needs its epochs

**child-078b-c.**

- **What it is.** It is alexchilton's leader-safe 0.472 recipe on child-064b r3: rank 1 comes from RRF with weight 0.25 and offset 3, and ranks 2–25 from w_mid 0.75 (L).
- **What its logged rule says.** At d ≥ +0.003 it becomes the slot-2 clump-parity candidate. At d ≤ −0.002 it closes w_mid > 0.25 for our lineage (L) ([D-2026-10-28-08](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md)).
- **Why that rule no longer fits.** The block it was meant to match is now below bronze. The port below uses the same 0.75 order, so a chance reading of −0.002, a quarter of a molecule, would close the port too.
- **Our panels cannot judge it.** Our post-hoc panels read w_mid 0.75 at H −0.0042 and N_dbdrop −0.0132 (L). But sanpier's model saw every panel molecule in training (L).
- **Why it still runs.** It earns its 0.4 GPU-h as the parent reading of the port. Its smoke also supplies Gate B, the count of top-1 changes outside the leader-safe condition.
- **Gate B needs a person.** The chain queues child-078b-c whenever its markers pass and only logs the Gate B count (V) ([chain script](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/c076_c078bc_after.sh)). Someone must read that count before the port is built on this code.

**S1.**

- **What D-2026-10-30-01 says.** It restored 2 epochs under a 0.5 GPU-h cap. It wrote its "projected < 2 epochs = no reading" clause for the 2-vCPU Colab VM, adding that S1 then "waits for a Kaggle T4". On Kaggle, the run "is read exactly as registered" (V, DECISION_LOG text) ([DECISION_LOG](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md)).
- **Why the cap is the problem.** After boot and the 2× dev-pass reserve, only 20–25 min of training remain (I). If the cap cuts training short, the under-trained weights meet the KILL line (dev top-1 < 0.6731; L). The only open own-model line would then end on a compute artefact.
- **What the amendment keeps.** It keeps every gate and fits inside the 12 GPU-h line cap: 2.0 + 3 × 3.0 + 0.5 = 11.5 (I).

### Queue and smoke risks at the reset

- **c082 smoke failure ends the chain silently.** The c082 chain exits on any smoke failure; run_chain.sh then writes `.done`, and the supervisor never retries (V) ([c082_after.sh](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/c082_after.sh)). Transient download failures have already failed three healthy smokes: child-064b and child-066 on 24 Oct, and child-078b-a on 26 Oct (V). If the c082 chain ends that way, re-run smoke_check.sh by hand and append the queue line, as was done on 26 Oct.
- **A t-c076 failure needs a manual restart.** A failed t-c076 smoke ends the c076c078bc chain. child-076 then needs a manual restart once the cause is fixed (V).
- **Session order is harmless.** The chain writes child-078b-c's queue line only after t-c076's push succeeds. child-082 will probably take rhrh's second session at about 00:14 UTC, pushing t-c076 to about 00:44–01:14 UTC (I). Neither delay matters.
- **Other projects are the larger session risk.** gpu.cmd tries rafiurrahman01 first and rhrhrhrhrh second. Three 3.5 h mmcqa GPU jobs were `not_started` on 30 Oct, with no automatic retry (V). On 31 Oct–1 Nov, pin any re-run of them to accounts 1 and 3.
- **The laptop must stay awake.** The reset falls at 06:00 Dhaka. The laptop was off for about 7 h on 26 Oct and 1.5 h on 30 Oct (L/V). Keep it awake and on power from 23:30 to 03:00 UTC.
- **The supervisor note in HANDOFF is out of date.** The live supervisor is pid 1066, launched by EnvedaWatchdog, not the session process that HANDOFF still names (V). The chains run under nohup (I).
- **Check the hourly submitter.** Its 07:04 UTC run on 30 Oct is missing from its log (V). Confirm that the 01:04 UTC run fires.
- **Leave the stale k4 copy alone.** The pre-fix k4 copy of t-c076 is not armed and should stay unarmed (V).
- **Keep our own rerun detection in the port.** youyouwou's 0.477 copy forces IS_RERUN=True because its ID-hash guard produced two 0.000 scores: the rerun's test.parquet carries the same 400 spectrum_ids as the visible file (C) ([youyouwou](https://www.kaggle.com/code/youyouwou/casmi26-v120rel150)).

## One port outranks every new model line per GPU-hour

Three new runs clear the bar. They are ranked by expected private gain per GPU-hour. Every expected value below is an inference. GPU-hours assume 1 quota-hour per wall-hour of a session, which is the project's convention; how a T4 × 2 session is billed is unverified (L).

| Rank | Run | Evidence | GPU-h and account (I) | Gate to log first | Kill rule |
|---|---|---|---|---|---|
| 1 | **Port child**: child-078b-c plus busyaprime m1's fragment check on the V2 order and its merge cell, copied unchanged | m1 scored 0.477 against 0.472 for the plain stack e1. m2, m4, m6 and alexchilton's w_top 0.15 variant also scored 0.477 (C). 414 teams sit at 0.477 (V). Our six earlier ports each gained +0.001 to +0.010 on our base (V). The rule moves rank 1 only for a same-formula contender in ranks 2–6, and only on lists whose leader has lib_max < 0.87 and ≥ 3 spectra (C). | ~0.5 for the smoke on rhrh; ~4 for a full-size health run on k4 | Rafi logs a clump-parity exception for Pick B only. It amends, for slot 2, D-2026-10-16-05's rank-1 tiers and PRIVATE_LB_POLICY rule 2. Terms: labelled public-tuned and post-hoc; licence check and NOTICE attribution; our own rerun detection; strict mode on the rerun; only datasets the run reads; no knob changes. A reading ≥ 0.468 makes it the Pick B base. | A reading ≤ 0.467 (a drop of ≥ 0.010 against the recipe), or a hidden-run error after one fix, triggers the fallback. The fallback is an unchanged, attributed fork of busyaprime m1 (~0.5 rhrh GPU-h), submitted as the Pick B base instead. |
| 2 | **expA184 child**, only after S3 PASS: Pick A's base plus the FRAGX-PB overlay on lists without a library hit ≥ 0.9, with FREEZE | The only public learned isomer overlay with a positive reading uses this design: heliosli rr3 → rr4 moved the page score from 0.475 to 0.478, and the team best is 0.486 (C/V). expA181's failure note says a gain "needs a learned peak-to-fragment / graph model" (L). The authors estimate P(pass) ≈ 25%, P(≥ +1 public molecule if it passes) ≈ 35%, and an expected gain of about +0.2 public molecule (L). | ~0.3 for the K6 smoke on rhrh; ~4 for the K7 full-size run (≤ 25,000 s) on k4 | D-2026-10-28-05 stays unchanged except for two points. The base is Pick A's base at build time. Code and weights stay in a private rhrh dataset until 14 Dec and ship with the solution (Rafi). | Registered rule: ≤ −0.016 against its base kills it. A reading in (−0.016, +0.008) keeps it in Pick A only. ≥ +0.008 makes it a candidate base after a second non-negative reading. |
| 3 | **Final stacks A and B** with their k4 full-size health runs (only if at least one own lever passes) | Each lever that could pass is worth under one molecule (L). Hidden-run wall time was never measured, and stages fall back silently. One health print said "ICE NOT RUN" while ICE had scored 371 molecules (V log) ([t-c073 log](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/val/enveda-exp002-t-c073-d2-full-k4/enveda-exp002-t-c073-d2-full-k4.log)). | ~0.5 per stack on rhrh; ~3.5–4.3 per full-size run on k4 | A = child-078b-a plus every lever that cleared its logged gate. That means PC_N1 after the displacement check, the lab v12 + R2 insert after d ≥ +1.0, and the expA184 overlay per its rule. B = A with RRF recipe (a) replaced by the port. Both run in strict mode on the rerun. The k4 full-size run must finish in ≤ 25,000 s with every stage marker present. | A hidden-run error or time-out reverts to the previous version. A public drop of ≥ 0.010 against the parent removes the newest lever. |

**Why this order:**

- **The port** buys about 1.4 public RR units of parity for half an rhrh GPU-hour. Its private value is uncertain, but the same recipe is held by the 414 teams that set the medal lines. That shared exposure is what makes it the hedge (I).
- **The expA184 child** is worth about +0.8 public molecule in expectation if S3 passes, for ~4.3 GPU-h. That figure is the authors' +0.2 divided by their 25% pass rate (I).
- **The stacks** carry at most about one molecule of combined own levers, plus insurance against a pick that degrades silently (I).

The training line behind run 2 is already armed (section 2) and costs ≤ 11.5 k4 GPU-h. Apart from health runs, k4's quota has no other Enveda use, so this line costs little else (I).

**The literature's first pick is not funded, because our own record contradicts it.** The literature note's top recommendation was an in-domain GLACIER with contrastive fine-tuning (CF) on enveda-180 (I). Fragment-level forward models do lead the isomer benchmarks: GLACIER with CF reaches 49.88% HR@1 on the MassSpecGym formula track (V) ([GLACIER](https://arxiv.org/html/2606.29161v2)). Three facts cut against a new line:

- **The CF gain on structure-disjoint data is small.** The CF stage moves the structure-disjoint MassSpecGym result only from 48.49 to 49.88, +1.4 points (V). The headline +13.5 points is on NIST20's random split.
- **We already have this class of model, and it read flat on public.** Our pipeline carries ICEBERG, GLACIER and E1, an in-domain all-adduct GLACIER fine-tune. On public, E1 read 0.000 in the PubChem reorder, cost 3 rank-1 molecules in the final list, and gave +0.001 on the adduct gap (V CLI) ([EXP_SUMMARY](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/EXP_SUMMARY.md)).
- **There is no clean in-house test of CF.** The one contrastive E1 pilot was stopped on a saturated eval (E1 at 0.928) that "cannot rank this recipe either way" (L) ([D-2026-10-16-01](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/DECISION_LOG.md)). Building a clean test would take the remaining weeks.

**The same objections apply to FLARE, JESTR, MVP or MIST-4M-aug as new features:**

- The MassSpecGym weights are positive-mode Orbitrap/QTOF, and no timsTOF evaluation exists (V).
- The public FLARE hybrid's author stayed at a team best of 0.472 (V/C) ([theomainetucker](https://www.kaggle.com/code/theomainetucker/casmi-2026-flagship-hybrid-sota)).
- Our own fingerprint upgrades, r2b and MS2DeepScore, were positive offline and flat or negative on public (V CLI).

**What the literature does support is the expA184 direction.** Learned fragment-level models beat enumerative scorers: FraGNNet 31.93, ICEBERG 45.95 and GLACIER 49.88 HR@1 (V) ([MSG leaderboard](https://raw.githubusercontent.com/pluskal-lab/MassSpecGym/main/results/simulation_bonus.csv)). That fits the failures of our untrained and hand-feature scorers (MetFrag-lite, FIORA, hand fragments) and leaves a learned peak-to-fragment overlay as the last open own line (I).

**The recall literature adds no GPU line either:**

- **Our NP loss sits in ranking, not in the shortlist.** Only 2.4% of in-window truths are lost at the shortlist, while just 51% of shortlisted truths reach f.z top-25 (L) ([CLASSMIX](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/CLASSMIX_RECALL_2026-10-28.md)).
- **De novo generation recovers little at rank 1 when the truth is absent.** FOAM, with the truth removed from its PubChem seeds, gets 1.50% top-1 and 10.28% top-10 on MassSpecGym (V) ([FOAM](https://arxiv.org/html/2602.07709v1)). The audited FRIGID gets 9.05% top-1 (V) ([FRIGID README](https://raw.githubusercontent.com/coleygroup/FRIGID/main/README.md)).

## Seven resets, two accounts, picks frozen on 5 December

**Budget and accounts:**

- **Resets.** Seven resets remain (31 Oct; 7, 14, 21 and 28 Nov; 5 and 12 Dec; V calendar). Each account should restart at 30 GPU-h and 20 TPU-h (I, from the 24 Oct precedent), with at most 2 concurrent GPU sessions (L).
- **The reliable Enveda pool** is about 60 GPU-h a week, or ~420 GPU-h in total (I):
  - rhrhrhrhrh: a team account that submits.
  - shahedtheboss (k4): compute only, never submits, under D-2026-10-28-04.
- **rafiurrahman01's GPU** is shared with other projects and stood at 38 of 30 h on 30 Oct (V). Use it for Kaggle CPU kernels only.
- **Accounts left out.** IN SHA ALLAH001 is not wired for Enveda, and abrarbangladesh's key is rejected (V/L). Wiring either would mean entering the competition from yet another account.
- **Colab** is not a fallback here: uploads over 10 MB fail on this connection and sessions are reclaimed (L).
- **TPU stays unused.** The scoring pipeline asserts a T4, and the TPU host ran S1 at 6.4 s/step (V).

Deadlines below come from HANDOFF (entry/merger 7 Dec, final 14 Dec 23:59 UTC; L) and were not re-checked on the competition page.

| Week (UTC) | rhrhrhrhrh (team; submits) | shahedtheboss / k4 (compute only) | rafiurrahman01 CPU and admin | Decisions due | GPU-h rhrh / k4 (I) |
|---|---|---|---|---|---|
| Fri 30 Oct, before 00:00 | — | Set `--max-hours 2.0` in the S1 pilot | Log the S1, child-078b-c and child-082 entries; commit Codex's fixes; pin other projects to accounts 1/3; keep the laptop awake | Three rule changes locked | 0 / 0 |
| Sat 31 Oct – Fri 6 Nov | 00:13: child-078b-c and child-082. Then t-c076 → child-076. Sun 1 Nov: port child (after the Gate B check). The m1 fork only if the port reads ≤ 0.467. | S1 (≤ 2.0) → S2 seeds 0 and 1 (≤ 3.0 each) → seed 2 if seed 0 passes → S3 eval (~0.5). Port full-size health run after S2. | N-panel displacement kernels; record every reading in calibration_pairs.json | Sat ~06:00–08:00: child-082, child-078b-c and child-076 readings. Displacement check. Port reading. S3 by the Wed 4 Nov review (not extended by default). | ~3 / ≤ 15.5 |
| Sat 7 – Fri 13 Nov | A-stack and B-stack smokes, one slot each (only if a lever passed). expA184 child K6 smoke and slot if S3 passed. | K7 full-size run for the expA184 child; health runs for the stacks | Publishable builders for r2b, lab v12/R2 and FRAGX-PB (751373) | Band for the expA184 child. Stack readings block only on drops of ≥ 0.010. | ~1.5 / 8–12 |
| Sat 14 – Fri 20 Nov | B-stack + overlay as the second reading if the expA184 child read ≥ +0.008; fixes | Re-time any changed version | — | expA184's candidate-base status | ~1 / ~4 |
| Sat 21 – Fri 27 Nov | None planned | Health runs for any untimed final version of A and B | Refresh the pick rules in DECISION_LOG, replacing GOLD_PLAN §3. Compliance audit of every weight in A and B (742265, 750612, 751373, the prvsiyan engine-2 gap). | Final code paths frozen | ~0.5 / up to 8 |
| Sat 28 Nov – Fri 4 Dec | Re-commit A and B only if a dataset version changed | Final re-timing if needed | Merger decision by Tue 1 Dec (Rafi); compliance audit closed by Fri 4 Dec | No new mechanism after Sat 5 Dec 00:00 | ~1 / ~4 |
| Sat 5 – Fri 11 Dec | Submit the final A and B versions by Wed 9 Dec so that both reruns (~4.7 h each; L) finish by Fri 11 Dec | — | Mon 7 Dec: entry/merger deadline | Both picks have a completed scoring rerun | ~1 / 0 |
| Sat 12 – Mon 14 Dec | No submissions | — | Log the picks in DECISION_LOG and select both on Kaggle by Sun 13 Dec; Rafi re-checks the selection on Mon 14 Dec before 12:00 UTC | Picks final | 0 / 0 |

**The final picks:**

- **Pick A** = the child-078b-a lineage plus every own lever that passed its logged gate.
- **Pick B** = the same stack with the port in place of RRF recipe (a). If the port fails its reading, Pick B is the attributed fork of busyaprime m1.

This follows PRIVATE_LB_POLICY's portfolio rule: the picks "share every change that has strong evidence and differ only on the uncertain levers" (L), and the largest uncertain lever is now the public recipe. If that recipe's gain is real on private, B stays with the block. If it is a public-split artefact, A stands ahead of it. Either way, a real own gain lifts both. Both picks must be committed kernels whose scoring rerun completed. Kaggle's auto-pick is never used, and a single public reading under one molecule never changes a pick (L) ([GOLD_PLAN](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/GOLD_PLAN_2026-10-28.md)).

**The reserve is deliberate.** The plan uses about 8 rhrh and 45 k4 GPU-h, roughly an eighth of the reliable pool (I). The remainder covers re-runs after failures and re-timing. This departs from the CLAUDE.md instruction to use every weekly hour on every account. Two facts support the departure: Rafi's later frugality rule of 17 Oct (L) ([memory](file:///C:/Users/Rafi/.claude/projects/C--Users-Rafi-Desktop-ENVEDA-CASMI/memory/enveda-gpu-frugal.md)), and the class-3 line, which took about 27 of 72 submissions and 35–40 GPU-h for a net public effect of about +0.001 (L) ([ROOT_CAUSE](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/ROOT_CAUSE_2026-10-28.md)).

## What not to run, and the evidence against it

| Do not | Evidence |
|---|---|
| Tune the 0.477 recipe on the board (w_mid or w_top ladders, looser fragment gates, LIB_TAU 1.1, k14 dedup, tolerance tweaks) | w_mid 0.50 / 0.75 / 1.00 read 0.468 / 0.472 / 0.470. busyaprime's m5 and m7 lost 0.004. Every variant built on the 0.477 base left its author's team best at ≤ 0.477 (C/V) ([alexchilton](https://www.kaggle.com/code/alexchilton/casmi26-lb-0-477-0-472-weights-fragment-check); [kunaldesale](https://www.kaggle.com/code/kunaldesale2408/enveda-casmi-2026-mid)). F10 found 0 duplicate slots in 10,000 (L). "No w_mid ladder" is already logged (L). |
| Replace sanpier's model or the FPNets with our own retrains | gluzdov v27 scored 0.459 against 0.465 without it. The long-trained sanpier copy lost 0.019. alexchilton's seven FPNet swaps scored 0.418–0.443 (all C) ([gluzdov](https://www.kaggle.com/code/dmitriigluzdov/casmi-26-the-data-behind-spectra-to-structures)). Our own NRR, expA176, failed (L). |
| Attach the NX isomer model, heliosli's rr3/rr4 packs, the FLARE checkpoint or the FP soup | NX read −0.058 and −0.008 (C). heliosli's packs are private, and FLARE ships weights without training code; both fail 742265/750612 (V metadata, L rulings). The soup is fine-tuned on the 250 NP standards that our NPX harness scores (V) ([soup metadata](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/research_notes/Enveda%20score%20levers%20after%20GPU%20reset/evidence/cosmorin__casmi26-fp-models-v2-soup.dataset-metadata.json)). |
| Use NIST-trained or NIST-derived weights | Host ruling 744470 disqualifies them. CLAUDE.md's 17 Oct banner is superseded by D-2026-10-18-01 (L) ([compliance audit](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/COMPLIANCE_AUDIT_2026-10-18.md)). |
| Add PubChem-lead promotions, gates or ordering priors | child-016 lost 0.024 and pclock lost 0.086 top-1. Where the PubChem lead and the fused top-1 disagreed, the lead was right 0 times against 13 for the fused list. child-056, child-054-d2 and child-062b each lost 0.001 (V CLI). In CASMI 2017's NP set, popularity metadata cut top-5 from 59% to 53% (V) ([McEachran 2020](https://doi.org/10.3390/metabo10060260)). |
| Expand class-3 generation or place generated candidates at rank 1–2 | The class-3 line took ~27 submissions and ~35–40 GPU-h for about +0.001 (L). child-066 lost 0.050, child-068 lost 0.033 and child-080 lost 0.005 (V CLI). The generated top-1 is right for ~0.9 public molecules (V CLI). |
| Revive test-set networking | lean-NET read 0.001, and child-070/071 lost 0.003 (V CLI). The legality question, 752297, is still unanswered (L). |
| Train a new forward model, or put E1 back into the final list | E1 read 0.000 in the PubChem reorder, cost 3 rank-1 molecules in the final list and gave +0.001 on the adduct gap (V CLI). CF's structure-disjoint gain is +1.4 HR@1 points (V). These are closed in DL:139 and DL:87 (L). |
| Add FLARE, JESTR, MVP or MIST-4M-aug scorers | Their weights are positive-mode Orbitrap/QTOF and untested on timsTOF (V). r2b and MS2DeepScore were positive offline and flat or negative on public (V CLI). |
| Retry hand fragment features, MetFrag-lite for all, FIORA, provenance demotion or hard-negative DreamsFP | expA181 H was about 0 on all seeds. expA178 lost 0.0338 on N_lib, expA185 lost 0.0030 on H, and expA187 lost 0.193 on N_dbdrop. r3hp, r3hk and r3x all failed against r2b (V files) ([eval_prov.json](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/val/prov/eval_prov.json); [eval_rrf.json](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/val/rrf/eval_rrf.json)). |
| Build the reduced test-like meter now | Its fold-safe retraining cost is unmeasured, and ~400 molecules cannot resolve +2 private molecules (L, ROOT_CAUSE 3.5). Every production model it would replay has seen the HOLD truths (L). |
| Probe the hidden test with rank ladders, or chase the 0.478–0.517 band | ROOT_CAUSE and Codex both advise measuring on held-out populations instead (L). No public notebook exists above 0.477 except heliosli's page, which depends on private weights (V/C). The rise of 28 teams in 40 h fits best-of-many selection (I). |
| Use Colab, wire IN SHA ALLAH001, or submit from k4 | Uploads over 10 MB fail and sessions are reclaimed (L). rules.txt:9 bars entering from multiple accounts (V) ([rules](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/competition_pages/rules.txt)). Submissions stay on the two team accounts (L). |
| Publish a passing expA184 model before 14 Dec | The 0.477 recipe spread from 2 to 414 teams in three days (V). Ruling 749209 lets an offline dataset stay private during the competition if it ships with the solution (L). Applying that to weights is an inference that Rafi must confirm (I). |

## Where the notes disagree and which source the plan follows

| Conflict | Sources | Plan follows |
|---|---|---|
| Size of the public set | ROOT_CAUSE: 11 one-answer probes fit only N = 127. EXP_SUMMARY and the harness-leak memory still say "127 or 267". | 127, as both the probes and the brief state |
| Can RRF recipe (a) change rank 1? | GOLD_PLAN F4 says no, since 1/2 > 1/3 + 0.25/2, and the smoke changed 0 of 12. The child-078 builder docstring and D-2026-10-26-04 say it can. | GOLD_PLAN F4 (the arithmetic checks out) |
| Is the RR mass in the tail a count of hits? | HANDOFF:85 says "ordering can add at most ~4", and D-2026-10-28-08 counts "~66 absent". Codex: 2 RR units can be 6–50 hits. | Codex. Rafi already reopened expA184 on this basis (D-2026-10-29-03). |
| Pairing of top-1-only and full-list scores | DIAGNOSIS pairs 0.417 with 0.454, which is a different list. ROOT_CAUSE pairs it with 0.450. | ROOT_CAUSE (same list): 4.19 RR units at ranks 2–25 |
| Class-3 share | CLASSMIX's main text rejects the 52% prior, and ROOT_CAUSE puts class 3 at ≤ ~41%. CLASSMIX's skeptic: only the 28% class-1 share is rejected, and s3 is bounded to 0–0.558. | The skeptic: the class mix is unidentified |
| Size of the PC_N1 recall loss | ROOT_CAUSE: "~4 molecules" (no script behind it). CLASSMIX: ~0–0.5 molecules. | CLASSMIX, which matches A1c's +0.0003 on N |
| Adoption of child-082 | D-2026-10-29-08: the public reading never decides. PRIVATE_LB_POLICY rule 1: a drop of ≥ 0.010 blocks. ROOT_CAUSE: kill at ≥ 2 molecules. | Log the ≥ 0.010 block plus the displacement check before the reading |
| Pick rules | GOLD_PLAN §3 (A = child-078b-a; B from expA181, child-078b-c or child-064b r3; condition P4). DECISION_LOG: P4 was never logged, expA181 failed, child-082 is the base candidate. | DECISION_LOG, refreshed in week 4 with this plan's A/B rule |
| Rank-1 rules in picks | D-2026-10-16-05: Pick B needs d ≥ +2 public molecules. D-2026-10-28-08 already made a slot-2 exception for a public-tuned recipe. | A logged slot-2 exception for the port; Pick A carries no public-tuned rank-1 rule |
| NIST-trained weights | CLAUDE.md's 17 Oct banner allows them. Host ruling 744470 and D-2026-10-18-01 forbid them. | The host ruling |
| Licence of sanpier's model | D-2026-10-25-03 says "unknown". The 30 Oct dataset metadata says Apache-2.0, with training code included. | The 30 Oct metadata |
| The literature's first GPU pick | The literature note recommends in-domain contrastive GLACIER. Our record: E1 was flat or negative on public, and E1-v3 was stopped on a saturated eval. | Our record, together with the literature's own +1.4-point structure-disjoint CF gain |
| FRAGX-PB's prospects | The literature note: the enumerative-fragment family is unlikely to beat CF-GLACIER. Against that: heliosli's public overlay, and S3(B), which tests the gain over the existing forward-model composite. | Keep expA184 to its registered gates |
| expA184's expected size | ROOT_CAUSE: "+1 to +3 public molecules". NEURAL_ISOMER_PLAN: about +0.2 expected. | NEURAL_ISOMER_PLAN (probability-weighted) ([plan](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/NEURAL_ISOMER_PLAN_2026-10-28.md)) |
| Scope of the S1 abort clause | The budget note read it as Colab-only. The D-2026-10-30-01 text confirms this. | Amend it before the push |
| Who runs the supervisor | HANDOFF: session pid 15704. The live process tree: pid 1066, launched by EnvedaWatchdog. | The live process tree |
| MIST trained with simulated spectra | MassSpecGym in the Wild v1: 53.76% HR@1. v2: 40.31% leakage-free (47.01% with test-structure augmentation). | v2, which is newer and corrected |
| Medal lines | The 27, 28 and 30 Oct snapshots differ. GOLD_PLAN's Monte Carlo for P(gold) uses the 28 Oct board. | The 30 Oct 09:23 UTC CSV; the Monte Carlo is out of date |

## Conclusion

The GPU question for the last six weeks is answered mostly by the board and by the record, not by compute. About an eighth of the reliable quota covers every run the evidence supports. The rest would buy readings that public noise cannot resolve (two molecules per difference) and that uncalibrated panels have already misread four times. Private medals will be decided inside and just above a dense block that runs one public recipe. The two picks are therefore built around that recipe: one carries it and one does not. B moves with the block if the recipe's gain is real. A stands ahead of the block if the gain is an artefact of the public split. Every own lever is shared by both picks, so a real own gain lifts us above the block in either case.

**The single open result that can change the medal tier is expA184's S3 reading.** It is the only own mechanism aimed at the rank-1 choice among same-formula isomers that also has a public precedent. If it passes, keeping it private until the deadline matters as much as the gain itself: the last public lever spread from 2 to 414 teams in three days. The largest remaining risk is not a modelling one. ROOT_CAUSE judged that a disqualification for multiple accounts would cost more than the whole 1.4-molecule gap. The plan's use of k4 rests entirely on Rafi's ruling D-2026-10-28-04 (L), and wiring no further accounts keeps that exposure from growing.
