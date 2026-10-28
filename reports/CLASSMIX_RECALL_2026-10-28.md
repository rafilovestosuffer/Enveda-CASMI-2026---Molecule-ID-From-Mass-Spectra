# Class mix + PC_N1 recall (28 Oct)

## Class mix

The class-3 share cannot be pinned down from our probes. The probes do bound it from above, they reject the 28/20/52 prior, and gold is reachable within classes 1-2 under every realistic case.

**Method.** I used a linear program over molecule counts per class on the c027 list (the only list with both a top-1-only reading, 0.417, and a full-list reading, 0.450). N = 127. Scores are treated as truncated: a displayed s means the true score is in [s, s+0.001). Per class k, the unknowns are the number of molecules, rank-1 hits, rank-2-25 hits and the tail reciprocal-rank (RR) mass. I minimised and maximised the class-3 count as constraint tiers were added. A second script solves the top-1 and tail equations for fixed per-class rates taken from the panels.

**Class definitions** (reports/competition_pages/data-description.txt):
- Class 1: has public spectra. Assumed to be in train, so in engine 1's pool (train ∪ COCONUT, HANDOFF:567).
- Class 2: in PubChem or COCONUT, no public spectra.
- Class 3: not in PubChem. Only generated candidates can hit it.

**Probes that bind the fit:**
- final-c027 and c027 full.
- pcdemote: at least 4.95 rank-1 hits are PubChem-only, so class 2.
- Cap on class-3 rank-1 hits of 2 or fewer: genlock +1, G1G 0.9, G1UD 0, F1UD.
- Cap on class-3 tail mass of 1.52 RR or less: gensub-c027 0.011.
- F1G 0.188 (24 gated rank-1 hits), in tiers T5 and T7 only.

**Probes checked but not binding:** poolsub 0.354 (this only gives s1+s2 ≥ 0.354), e2sub, pcsub, lean-DSWAP 0.042, pcdis/pcdisF, e2dis, pclock, e2swap, c080, lean-NET, lean-ALLR and lean-ALLRM.

**1. Share of class 3 (s3):**

| Tier | Adds | s3 range |
|---|---|---|
| T0 (hard) | definitions and probe arithmetic only | [0, 0.558] |
| T1–T4 | panel rate caps (class-1 top-1 ≤ 0.94; class-2 top-1 ≤ 0.516; class-2 recall@25 ≥ 0.60) | [0, 0.539] |
| T6 | T4 + list shape (each tail hit has mean RR ≥ 0.204) | [0.027, 0.539] |
| T7 | T6 + F1G read as "class-1 rank-1 hits are ungated" | [0.027, 0.436] |

- **Lower bound.** No hit-probe can give one, because every miss could be a class-2 molecule lost at the PubChem shortlist. With T6/T7, the lower bound rises to 0.131 if class-2 recall@25 ≥ 0.672 (the HOLD-180 value), 0.286 if ≥ 0.80, and 0.157 if tail-hit mean RR ≥ 0.383.
- **Point fits.** 24 of 36 rate sets give a valid mix: s3 from 0.17 to 0.53, median 0.44. The 15 that also satisfy pcdemote give s3 0.17 to 0.53, median 0.40, with s1 0.26–0.47 and s2 0.09–0.56. The common panel-rate cases give s3 0.37–0.51.
- **Best supported answer:** class 3 is about 0.40–0.44 of the public set. The range that holds without any rate assumption is 0 to 0.56.
- **The 28/20/52 prior is rejected from T3 on.** To reach top-1 = 0.417 under that mix, class 2 would need a rank-1 rate of at least 0.61 even with class 1 perfect (0.69 at the panel's 0.94). The panels give 0.516 for dbdrop (fame-inflated) and 0.248 for HOLD-180. It is feasible only at T0–T2, and there it needs class 1+2 recall of about 93% or more with almost every tail truth at rank 2.

**2. Maximum MRR with no class-3 hit** (equal to s1+s2, i.e. 1 − s3):
- At least 0.442 under hard bounds and at least 0.461 from T3 on.
- At least 0.564 under the T7 assumption.
- Point-fit median about 0.56 (0.60 for the pcdemote-consistent fits).

Perfect re-ranking of the c027 list alone, with generated allowances, would give at least 0.485 under the dbdrop shape, 0.518 under HOLD-180 and 0.533 under the class-3 shape. Without the generated allowance these are 0.504, 0.555 and 0.579. In the extreme case where all 4.19 tail units sit at rank 2, it is at least 0.472–0.483.

**3. Can classes 1-2 alone reach the targets?**
- **Gold 0.477** needs s3 ≤ 0.523 and 60.6 RR units, which is +1.4 over 0.466. That holds in every tier at or below T7, and in 23 of 24 point fits. It fails only at the hard corner (tail all at rank 2 plus maximum generated allowance), or in 1 of 24 point fits (s3 0.533).
  - **By re-ranking existing lists:** yes under every panel shape.
  - **Share of the c027-list reservoir needed** (+3.4 RR over c027's 57.2): about 50% under the dbdrop shape, 26% under HOLD-180, 21% under the class-3 shape.
  - **Verdict:** gold is a class 1-2 target.
- **0.50** needs s3 ≤ 0.50 and 63.5 RR units (+4.3 over 0.466).
  - **Re-ranking alone** works under the HOLD-180 and class-3 shapes (38–47% of the reservoir). Under the dbdrop shape it is not guaranteed: about 93% of the reservoir, and below the ceiling once generated hits are allowed for.
  - **Re-ranking plus recall within classes 1-2** works whenever s3 ≤ 0.50. That covers 22 of 24 point fits and all of T7, but not the T0 or T6 upper corners.
  - **Verdict:** likely, not certain.

**Pending probes will tighten this.** Today's R2, R3P and SWAP12 on c064b r3 (submitted 28 Oct, no score yet in the CLI) fix the list shape:
- Compute n2 = 127·R2 and n1 = 127(0.465 − R3P) − n2/2.
- Then the in-list class 1-2 count is at least n1 + n2 + 3·127·R3P − 3.5.
- So s3 ≤ 1 − that/127.

**Stories A and B.** Two readings fit all the probes, and F1G cannot tell them apart without knowing how often the gate fires on class-1 molecules:
- **A:** many class-1 rank-1 hits are gated, i.e. low library cosine on timsTOF. Then s1 ≈ 0.36–0.49, s2 ≈ 0.08–0.20, s3 ≈ 0.42–0.50. The expA106 gate study weakly supports this: nospece2 is gated for 208/250 molecules (reports/val/gen_gate_c027_study_genD.json). That is a different gate, and whether that panel is a true class-1 analogue is unverified.
- **B:** the 24 gated hits are class 2. Then s2 ≥ 0.30, s1 ≤ 0.35, s3 ≤ 0.44.

**Compute and side effects.** All compute was local and took under 2 seconds. No Kaggle kernel was needed. No tracked files were edited, nothing was committed, submitted or pushed. The only network call was the official CLI submissions listing.

## PC_N1

The 283 figure checks out, but it doesn't carry over to NP-like molecules, and the "about 4 molecules" estimate looks about 10x too high. Raising PC_N1 can move public by roughly 0.01–0.5 RR units, with 1.76 as the hard ceiling. That is below one public molecule and far below the 3-molecule noise floor. It is affordable in runtime. Its main risk is not more decoys but a shift in the S promotion gate.

**1. Verifying the 283.** I re-ran tmp/rootcause/h180.py and got n 1200, truth in window 1166, in shortlist 883. So 283 truths are lost between window and shortlist (23.6% of all, 24.3% of in-window), 34 are lost at the window, and 58 are in the shortlist but outside the top 25. Two caveats:
- HOLD-180 is 0/1200 NP. On the NP hold panel that already exists (reports/val/pc_dump_all, 2,818 molecules, same pc_dump.py, PC_N1 5000), only 57 of 2,361 in-window truths are lost (2.4%), because NP windows are smaller (median 4,754 vs 12,808). Losses are also lower at the same window size: windows of 10k–15.2k lose 24/417 on NP vs 294/1,483 on the 4/40 HOLD shards. Script: tmp/classmix/np_short.py.
- The "about 4 molecules, range 2–9" in ROOT_CAUSE has no script behind it. h180.py prints only the counts.

**2. Where PC_N1 is set and what ranks the 5,000.**
- It is set in c078b-a (EXP/EXP002/kernels/c078ba_c064b_nrr/*.ipynb), cell 33, in the embedded CORE string: `PC_N1 = 5000`, `PPM = 10.0`, `K = 25`. The lineage note in cell 25 says v4i raised it 1000 -> 5000.
- The shortlist is pass 1: a cheap partial f.z, where every window SMILES is parsed with RDKit and scored on the ECFP4 4096-bit block of the selected bits. The top PC_N1 is kept, plus the top 200 by popularity (`POP_LAM, POP_UNION = 0.15, 200`).
- Pass 2 computes the full 7-family raw_fingerprint and full f.z on the shortlist only. Ordering is then `sc = zf + 0.15*pop`, with zf z-scored over the shortlist, pool keys skipped, top 25 kept.
- Only channel ranks 1–5 reach the final list (merge into slots [2,4,6,8,10] or [4,8,12,16,20]), or rank 1 when promoted by `(S>6 and top_pop>=5) or rel>150`.
- The channel runs as a blocking subprocess with 4 workers and `timeout=4*3600`. Any exception there silently gives "base lists only".

**3. Runtime cost.**
- Measured: the PubChem stage took 2,795 s for 400 molecules (80 s logits, 2,715 s probing), from reports/val/k4-timing/enveda-exp002-t-c063b-r3-full-k4 log lines 69/86.
- Laptop benchmark (tmp/classmix/bench_fp.py): pass 1 costs 1.40 ms per structure, pass 2 raw_fingerprint 16.8 ms (12.05x), score_key 43 ms.
- Modelled stage time (tmp/classmix/runtime_model.py), using NP and HOLD window distributions as stand-ins for the test windows:
  - PC_N1 = 15,000: x1.68–2.06, i.e. 4,554–5,584 s (+1,839 to +2,869 s).
  - Full window: x1.79–2.40, i.e. 4,850–6,503 s (+2,135 to +3,788 s).
- Full runs today take 9,518–12,858 s, so they would become about 11.4k–16.6k s. That is under 32,400 s, and the stage stays under the 14,400 s subprocess timeout.

**4. Smallest leak-free test (built, not pushed or logged).** Proposed as expA182; the id is not used yet in DECISION_LOG, HANDOFF or EXP_SUMMARY.
- Four Kaggle CPU script kernels, internet off, 0 GPU-h: k_H0, k_H1, k_N0, k_N1. They are built from pc_dump.py with the same datasets, the same fold-safe fold0 z, the same spectra (SEED 0, MAX_SPEC 6) and the truth dropped from the pool (dbdrop).
- Panels:
  - H = the 1,200 HOLD-180 molecules.
  - N = the NP hold panel. Only its 1,383 molecules with window > 5,000 are run; the other 1,435 cannot change and count as delta 0.
- Each molecule gets one full-window pass 2, and every arm is a subset of it:

| Arm | Shortlist | zf normalised over |
|---|---|---|
| A0 | production: top 5,000 + top 200 by popularity | its own shortlist |
| A1 | PC_N1 15,000 | its own shortlist |
| A2 | whole window | the whole window |
| A1c | PC_N1 15,000 | A0's mean/std |
| A2c | whole window | A0's mean/std |

- Scoring per arm reproduces the c078b-a popularity formula and computes fz_top, S and top_pop.
- Estimated about 24 worker-h per panel, about 3–3.5 h wall per kernel. That is a modelled number, not a measured one.
- A synthetic smoke of the arm logic ran clean (tmp/classmix/kernel_pcn1/smoke_arms.py), and the eval script ran end-to-end on synthetic outputs. No real result exists yet.

**5. Pre-registered rule** (full text in tmp/classmix/kernel_pcn1/RULE_expA182.txt, implemented in eval_pcn1.py):
- **Metric:** a final-slot proxy of the reciprocal rank. Channel rank r ≤ 5 maps to slot r of the aggressive set if rel > 600, otherwise the gentle set; rank 1 maps to position 1 if promoted; lib_max < 0.9 is assumed. Delta vs A0 over the full panel (1,200 / 2,818), paired bootstrap with 10,000 resamples, seed 0, 95% CI.
- **Gate 0, no reading unless met:** A0 shortlist parity with the stored truth_in_short ≥ 99%, window parity ≥ 99%, and ≥ 98% of molecules returned.
- **Early close:** if fewer than 10 NP truths newly reach channel top-5 under A2, PC_N1 is closed.
- **Pass for an arm,** tried in the order A1c > A2c > A1 > A2:
  - N delta ≥ +0.002 with CI lower > 0;
  - H delta > 0 with CI lower > −0.001;
  - on each panel, new promotions whose rank 1 is not the truth ≤ 0.5%, and rank-1 losses ≤ rank-1 gains.
- **Runtime gate after a pass:** projected stage ≤ 7,200 s and total kernel ≤ 20,000 s.
- **Outcome:** a pass means one child (c078b-a plus that arm, production z) and one slot. Fail closes PC_N1: no other N1 values, no retuning.

**6. Expected gain and risk** (tmp/classmix/pcn1_expect.py). The anchor is pcsub: the PubChem-only list alone scored about 5.5 RR units on public (D-2026-10-22-04).
- If recovered truths ranked as well as the ones already kept, the gain is at most 0.14 RR units at the NP loss rate (57/2,304) or 1.76 at the HOLD-180 rate (283/883).
- Recovered truths had low pass-1 scores, so they will likely rank much worse. If they keep 10–30% of that value, the gain is 0.01–0.04 (NP) to 0.18–0.53 (HOLD) RR units.
- Only channel ranks 1–5 reach the final list, which shrinks this further. Expected public effect: about 0–0.5 molecules.
- The main risk is that zf is normalised over the shortlist. Adding thousands of low-scoring structures changes the mean and std, so S rises. S and fz_top drive rank-1 promotion and slot choice, which were calibrated at N1 = 5000. That gives more PubChem-lead promotions, the pclock failure mode (−0.086 top-1). The synthetic smoke shows this direction (A0 S 2.51, A1 3.00, A2 3.14; A1c stays 2.51), which is why the calibrated arms come first.
- Extra decoys in the 25-list matter little, because only 5 channel items get in.

Proposed rule: expA182 (proposed, PRE-REGISTER before any push). Four Kaggle CPU kernels, internet off, 0 GPU-h, built from pc_dump.py: same datasets, fold-safe fold0 z, SEED 0, MAX_SPEC 6, truth dropped from the pool. Panels: H = the 1,200 HOLD-180 molecules; N = the NP hold panel (pc_dump_all, 2,818 molecules; only the 1,383 with window > 5,000 are run, the rest count as delta 0). Arms come from one full-window pass 2. A0 = top 5,000 partial-ECFP4 + top 200 by production popularity. A1 = PC_N1 15,000. A2 = whole window. A1c/A2c = the same shortlists with zf normalised by A0's mean/std. Scoring per arm = c078b-a's: sc = zf + 0.15 pop (ls + lp + 0.5 src + 1.0 np + 0.5 lotus + 0.5 syn), pool keys skipped, top 25, gate quantities fz_top, S, top_pop. Preference order A1c > A2c > A1 > A2; no other arms. Metric: final-slot proxy RR. Channel rank r ≤ 5 goes to aggressive slot r if fz_top − best_pool_fz > 600, otherwise gentle slot r; position 1 if promoted ((S > 6 and top_pop ≥ 5) or rel > 150) and r = 1; lib_max < 0.9 assumed. Delta vs A0 over the full panel; paired bootstrap with 10,000 resamples, seed 0, 95% percentile CI. Gate 0 (else NO READING): A0 dump-union shortlist parity with stored truth_in_short ≥ 99%, truth_in_window parity ≥ 99%, and ≥ 98% of molecules returned, on both panels. Early CLOSE: fewer than 10 N-panel truths newly in channel top-5 under A2. PASS for an arm requires all of: N delta ≥ +0.002 with CI lower > 0; H delta > 0 with CI lower > −0.001; on each panel, new promotions with a non-truth rank 1 ≤ 0.5% of the panel, and rank-1 losses ≤ rank-1 gains. Runtime gate: projected PubChem stage (2,715 s × arm/A0 work, from kernel per-molecule seconds) ≤ 7,200 s and total kernel ≤ 20,000 s. PASS means one child (c078b-a + that arm, production z), a smoke, one slot; the public reading is below noise and does not decide adoption. FAIL means PC_N1 is closed: no other N1 values, no retuning, no rerun. Full text: tmp/classmix/kernel_pcn1/RULE_expA182.txt; the evaluator implements it exactly: tmp/classmix/kernel_pcn1/eval_pcn1.py.

## Skeptic

{
 "answer": "I re-ran the computations behind both analyses and got the same numbers. The errors are in the conclusions drawn from them. Kernel cost was re-estimated rather than re-run, and the PC_N1 per-structure benchmark could not be re-run because rdkit is not installed in this Python.\n\nCLASS MIX: what survives\n- My copy of fit_classmix.py gives output identical to fit_classmix.out (diff is empty).\n- The probe values match the official CLI: final-c027 0.417, child-027 0.450, pcdemote 0.377, gensub-c027 0.011, genlock 0.401 vs final-c028 0.393, F1G 0.188, G1G 0.007, F1UD 0.007, G1UD 0.000.\n- The point fits reproduce: 24 of 36 valid, s3 0.172–0.533. The 15 pcdemote-consistent fits have median 0.395.\n- The bounds hold: s3 is in [0, 0.558] at T0 and [0, 0.539] at T3–T6. The class-3 share cannot be identified from these probes.\n\nCLASS MIX: errors\n1. \"The 52% class-3 prior is rejected\" is wrong. Only the 28% class-1 share is rejected.\n   - Mixes 0.36/0.12/0.52 and 0.40/0.08/0.52 are feasible at T3, T4 and T6.\n   - The minimum class-1 share compatible with s3 ≥ 0.52 is 0.362. That is 2.5 SD above 0.28 under 127-of-400 sampling (SD 0.033).\n   - s3 = 0.52 is excluded only at T5/T7, i.e. if story B holds, and the author says story B is undecided.\n2. \"Gold needs s3 ≤ 0.523, which holds in every tier at or below T7\" is wrong. Max s3 is 0.558 (T0–T2) and 0.539 (T3, T4, T6). It is guaranteed only at T5/T7 (0.436). The worst-case miss is about 2 molecules of share, so \"likely\" is the honest word, not \"every case\".\n3. \"Best supported s3 ≈ 0.40–0.44\" is the median of an arbitrary grid of panel rates that the author calls fame- or leak-biased. It is not an estimate; only the bounds survive.\n4. The proposed R2/R3P rule subtracts too little for generated hits.\n   - It uses in-list ≥ n1 + n2 + 3·127·R3P − 3.5.\n   - Under the same caps (generated rank-1 ≤ 2, generated tail ≤ 1.5 RR), the worst case puts the 1.5 RR at ranks ≥ 3. That removes up to 3 × 1.5 = 4.5 tail molecules, so the subtraction must be 2 + 4.5 = 6.5.\n   - c064b r3 also has a SWAP product at rank 3, so the c027-era caps may not apply to it.\n   - Effect: s3_max is understated by about 0.024, which makes the \"s3_max ≤ 0.50 → close class 3 forever\" trigger fire too easily.\n   - Display truncation of S and R3P adds about ±0.25 molecules.\n5. The pcdemote constraint needs class-1 structures to be in train. Dropping it raises max s3 at T3/T6 from 0.539 to 0.558; T7 is unchanged.\n   - The same assumption contradicts ROOT_CAUSE action 4, the provenance prior that demotes train structures on gated molecules. If class 1 is in train and about 0.36–0.49 of public (story A), action 4 demotes class-1 tail truths.\n   - The two analyses cannot both be right. Do not run action 4 until this is settled.\n6. ROOT_CAUSE's \"our 59.2 RR bound class 3 at about 41% or less\" does not reproduce. The hard bound is 0.558, and 0.494–0.510 even under HOLD or class-3 list shapes with the generated allowance.\n\nCLASS MIX: conclusion that survives\n- Gold is plausibly reachable within classes 1–2 by re-ranking. A perfect re-rank of c027's own list gives at least 0.485 under every panel shape, with the generated allowance.\n- But the class mix does not decide where to work. The binding constraint is converting reservoirs, not their ceilings:\n  - the in-list tail is 4.19 RR (c027);\n  - the generated reservoir is 5.3 RR (lean-DSWAP);\n  - both have converted to about 0 on public.\n- The class-3 line stays closed because 27 submissions captured about +0.001, not because of the fit.\n\nPC_N1: verified\n- h180.py: n 1200, in window 1166, in shortlist 883; 283 lost between window and shortlist, 34 at the window, 58 in the shortlist but outside the top 25.\n- NP panel: 57 of 2,361 in-window truths lost at the shortlist (2.4%). HOLD 4/40 shards: 883 of 4,984 (17.7%).\n- Expected gain: 0.14 RR units (NP rate) to 1.76 RR (HOLD rate). Pass 2 covers the top 5,000 by partial score plus the top 200 by popularity (c078ba_c33_CORE.py).\n- Runtime model: 4,554–5,584 s for PC_N1 15,000; 4,850–6,503 s for the full window.\n- Kernel cost reproduces at 26.6 worker-h (H) and 25.7 (N), 3.3 / 3.2 h per 2-shard kernel. This rests on a Kaggle/laptop factor of 0.319, which holds only because pc_dump.py:120–125 calls score_key on every shortlist entry, while probe_arms breaks after 25 keys. My first estimate, without score_key, said 3x more; that was my error and I withdrew it.\n- \"About 4 molecules, range 2–9\" has no script anywhere in tmp/rootcause/*.py, so the correction to \"below 1 molecule expected\" stands.\n\nPC_N1: missed fact that strengthens the verdict\n- On the NP panel, more truths are lost at the window (457/2,818 = 16.2%; their median window is 1,295, so they are absent from the tier store; they are probably COCONUT or pool structures, unverified) than at the shortlist (57 = 2.0%).\n- Of the 2,304 NP truths in the shortlist, only 1,185 (51%) reach f.z top-25.\n- So within the PubChem route, NP loss from ranking (1,119 molecules) is about 20x the loss at the shortlist cut. PC_N1 stays at the bottom of the queue; the pre-registered expA182 is sound but low value.\n\nRECOMMENDATION (one, for 28 Oct–4 Nov): build a learned same-formula isomer scorer first.\n- **What:** a model that scores spectrum against candidate structure, trained listwise on train.parquet molecules with same-formula decoys from the engine pool.\n  - Its training set is InChIKey14-disjoint from HOLD-180, the NP panels and the reranker-frozen candidates, as in expA181.\n  - It takes no popularity, provenance or E1 input.\n  - It reorders only within same-formula groups at final ranks 1–5 of c078b-a, on lists without an engine-1 library hit ≥ 0.9.\n- **Before any training, pre-register:**\n  - the H plus NP-dbdrop rule, with the shrinkage factor;\n  - a kill line of 10 GPU-h without a leak-free pass;\n  - accounts limited to rafiurrahman01 and rhrh, since k4 and account \"3\" are not cleared (ROOT_CAUSE 3.1).\n- **Day-1 gate:** read R2 / R3P / SWAP12 with the corrected −6.5 allowance.\n  - If n2 ≥ 10, train only a rank-1 vs rank-2 arbiter.\n  - If n2/2 + 127·T ≤ 3, stop re-ranking work: neither re-ranking nor PC_N1 can then reach gold.\n- **Why this:**\n  - (a) The verified reservoir is in the list: 4.19 RR on c027, against a gold gap of about 1.4 RR. PC_N1 is capped at 1.76 RR and is likely about 0.1.\n  - (b) 98% of database-route errors are same-formula isomers (743254), and HANDOFF:615 has 178 of 185.\n  - (c) The failures so far share one cause:\n    - untrained fragment scoring: expA178, −0.0012;\n    - hand features: expA181, about 0;\n    - fixed-weight neural RRF: about +0.001 public;\n    - meanwhile learned fusion carries signal (expA179, +0.028 on HOLD without E1).\n    - What is missing is learned discrimination of same-formula isomers, which is the reported top-team mechanism (Heliosli overlay, 748524 +0.03–0.04; both unverified as causes).\n  - (d) Leaving out popularity and provenance inputs avoids the bias that caused the four robust wrong-sign misses (Cause 2).\n- **Not a build, does not compete for effort:** the 1-slot strict-mode c078b-a check (ROOT_CAUSE 2a) to protect the parity final pick.",
 "numbers": [
  "fit_classmix.py rerun output identical to fit_classmix.out (diff empty; tmp/classmix/skeptic/fit_rerun.out)",
  "CLI (tmp/classmix/skeptic/subs_all.csv, kaggle competitions submissions --csv --page-size 200): final-c027 0.417 (ref 57330530), child-027 0.450 (57298381), pcdemote 0.377 (57501767), gensub-c027 0.011 (57413802), genlock 0.401 (57298215) vs final c028 0.393 (57298200), F1G 0.188, G1G 0.007, F1UD 0.007, G1UD 0.0, poolsub 0.354, e2sub 0.361, pcsub 0.043, c078b-a 0.466",
  "SWAP12 / R2 / R3P (refs 57729596 / 57729617 / 57729642) still PENDING at the pull of 28 Oct (tmp/classmix/subs_cli_skeptic.csv)",
  "s3 = 0.52 feasible at T3/T4/T6 for mixes 0.36/0.12/0.52 and 0.40/0.08/0.52; infeasible only at T7 (tmp/classmix/skeptic/checks.out)",
  "min s1 given s3 >= 0.52: 0.362 at T3/T4/T6; hypergeometric SD of s1 around 0.28 (127 of 400) = 0.033 = 4.2 mols (checks.py)",
  "max s3 by tier: T0–T2 0.558, T3/T4/T6 0.539, T5/T7 0.436 -> gold (s3 <= 0.523) guaranteed only at T5/T7 (checks.py)",
  "Without pcdemote (class 1 not in train): T3/T6 s3 max 0.558, T7 0.436 (checks.py)",
  "R2/R3P rule generated subtraction: worst case 2 + 3 x 1.5 = 6.5, not 3.5 (checks.py)",
  "Point fits: 24/36 valid, s3 0.172–0.533, median 0.438; 15 pcdemote-consistent, median 0.395 (tmp/classmix/point_fit.out)",
  "HOLD-180: n 1200, window 1166, shortlist 883, lost window->shortlist 283, lost at window 34, shortlist->outside top25 58 (python tmp/rootcause/h180.py)",
  "NP panel: in window 2361/2818, lost at window 457 (16.2%, median n_window 1295), lost window->shortlist 57 (2.4% of in-window), in-short truths in f.z top25 1185/2304 = 51% (np_short.py + inline check)",
  "HOLD 4/40 shards: lost 883/4984 = 17.7% (np_short.py)",
  "PC_N1 gain bounds: NP 0.14 RR, HOLD 1.76 RR; channel top-5 share NP 0.249, HOLD 0.651 (pcn1_expect.py, rerun)",
  "Runtime: NP x1.68/x1.79, HOLD-180 x2.06/x2.40 -> stage +1,839 to +3,788 s (runtime_model.py, rerun)",
  "expA182 cost: Kaggle/laptop factor 0.319 (pc_dump 292 laptop-s/mol vs 93.3 Kaggle worker-s/mol); H 26.6 worker-h, N 25.7 worker-h, 3.3 / 3.2 h per 2-shard kernel (tmp/classmix/skeptic/kcost2.out)",
  "No script in tmp/rootcause/*.py produces the ROOT_CAUSE 'about 4 molecules, range 2–9' (grep for 283 / PC_N1 found nothing)"
 ],
 "survives": [
  "N = 127, c027 tail 4.19 RR, and the 0.454 -> 0.450 correction (CLI-verified)",
  "s3 bounds [0, 0.558] hard and [0, 0.539] at T3–T6; class mix not identifiable",
  "class-1 share 0.28 rejected from T3 on (needs class-2 top-1 >= 0.61)",
  "perfect re-rank of c027's list >= 0.485 under every panel shape with the generated allowance",
  "PC_N1 expected public effect well under 1 molecule; expA182 design and cost estimate",
  "class-3 / generated line stays closed, on conversion evidence (27 subs, about +0.001), not on the class mix"
 ],
 "does_not_survive": [
  "'52% class-3 prior rejected': only the 28% class-1 share is rejected; s3 = 0.52 is feasible through T6",
  "'gold within classes 1-2 in every tier at or below T7': true only at T5/T7",
  "'best supported s3 0.40-0.44': median of an assumed rate grid, not an estimate",
  "R2/R3P s3_max formula's -3.5 generated allowance (should be -6.5)",
  "ROOT_CAUSE 'class 3 <= about 41%' (not reproducible; hard bound 0.558)",
  "ROOT_CAUSE Cause 5 'about 4 molecules, range 2-9' (no script; bounds give 0.14-1.76 RR)",
  "ROOT_CAUSE action 4 (provenance prior) is inconsistent with the class-1-in-train assumption the class-mix fit needs; hold it"
 ],
 "recommendation": "Next 7 days: build a learned same-formula isomer scorer (spectrum x candidate structure, listwise-trained on train.parquet with same-formula engine-pool decoys, InChIKey14-disjoint from HOLD-180 and NP panels, no popularity / provenance / E1 inputs), deployed as a ranks 1-5 same-formula overlay on c078b-a for lists without a library hit >= 0.9. First pre-register the rule and the kill line, on rafiurrahman01 and rhrh only. Day-1 gate from R2 / R3P / SWAP12 using the corrected -6.5 allowance: n2 >= 10 -> rank-1/2 arbiter only; n2/2 + 127T <= 3 -> stop re-ranking work. PC_N1 (expA182) only on spare CPU afterwards; class 3 stays closed.",
 "files": [
  "C:\\Users\\Rafi\\Desktop\\ENVEDA-CASMI\\tmp\\classmix\\skeptic\\fit_rerun.py",
  "C:\\Users\\Rafi\\Desktop\\ENVEDA-CASMI\\tmp\\classmix\\skeptic\\fit_rerun.out",
  "C:\\Users\\Rafi\\Desktop\\ENVEDA-CASMI\\tmp\\classmix\\skeptic\\checks.py",
  "C:\\Users\\Rafi\\Desktop\\ENVEDA-CASMI\\tmp\\classmix\\skeptic\\checks.out",
  "C:\\Users\\Rafi\\Desktop\\ENVEDA-CASMI\\tmp\\classmix\\skeptic\\kcost2.py",
  "C:\\Users\\Rafi\\Desktop\\ENVEDA-CASMI\\tmp\\classmix\\skeptic\\kcost2.out",
  "C:\\Users\\Rafi\\Desktop\\ENVEDA-CASMI\\tmp\\classmix\\skeptic\\subs_all.csv",
  "C:\\Users\\Rafi\\Desktop\\ENVEDA-CASMI\\tmp\\classmix\\subs_cli_skeptic.csv",
  "C:\\Users\\Rafi\\Desktop\\ENVEDA-CASMI\\EXP\\EXP002\\pc_ranker\\pc_dump.py",
  "C:\\Users\\Rafi\\Desktop\\ENVEDA-CASMI\\tmp\\classmix\\kernel_pcn1\\probe_arms.py"
 ],
 "unverified": [
  "bench_fp.py per-structure costs (1.396 / 16.82 / 43.2 ms) not re-run: no rdkit in this Python; the kernel-cost check depends on them",
  "NP-panel 'loss by window size' table (10k-15.2k: 24/417 vs 294/1483) not recomputed",
  "Whether the 457 NP window-lost truths are in the engine-1 pool (COCONUT / train), which would make that loss harmless",
  "Whether class-1 structures are in train.parquet. data-description.txt says class 1 'may be found by similarity to the training spectra', which supports it but does not prove it",
  "Whether a learned isomer scorer transfers to public: the Heliosli and 748524 gains are not verified as caused by such a model",
  "SWAP12 / R2 / R3P had no public score at the time of the pull"
 ],
 "side_effects": "Read-only on tracked files; only scratch written, under tmp/classmix/skeptic/ plus tmp/classmix/subs_cli_skeptic.csv. The only network calls were two official CLI submission listings. No commits, submits or kernel pushes. The 2 modified tracked files in git status were already modified at session start."
}