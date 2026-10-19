# Private-leaderboard policy — 16 October 2026

Gold is decided on the **private** leaderboard only. This note fixes how we judge changes and how we will pick the two
final submissions, so that public-board noise does not drive decisions. Goal remains OPEN.

## Official facts (competition pages via the official CLI, saved in `reports/competition_pages/`)

- "The potential winner(s) are determined solely by the leaderboard ranking on the Private Leaderboard." The public board
  is "a representative sample of the test data". The public share is not published on any page; our working estimate
  is about one third (~130 of ~400 molecules), unverified.
- Up to **2 Final Submissions**; if we select none, Kaggle selects automatically. 5 submissions/day allowed (our own
  rule keeps 2/day, gated).
- Hidden test: ~400 molecules, ~1,500 timsTOF spectra, three novelty classes with a hidden mix:
  1. structure has public library spectra (findable by spectral similarity) — our proxy: NPX lib;
  2. known structure (PubChem or COCONUT), no public spectra — proxies: nospece2 (in pool), NPX dbdrop (PubChem only);
  3. not in PubChem at all, "must be predicted de novo" — proxy: class-3 simulation (expA75).

## What the numbers say

**Public noise for changes like ours** (`harness/split_sim.py`, `reports/val/split_sim.json`: per-molecule panel deltas,
400-molecule synthetic tests, public share 1/3, three class mixes). Panels are proxies, so read orders of magnitude.

| Change | Full-test delta | Public SD | P(public <= 0) | P(public and private same sign) |
| --- | ---: | ---: | ---: | ---: |
| e1all_lock vs c027 (child-028) | +0.005 to +0.011 | 0.012-0.013 | 0.19-0.35 | 0.56-0.75 |
| e1gap vs c027 | +0.003 to +0.005 | 0.008 | 0.24-0.35 | 0.56-0.68 |

Winner's curse with zero-effect variants of this size: the best of 5 by public score shows +0.013 public, best of 10
+0.018, best of 20 +0.022 — and about 0.000 private in every case. Teams near the public gold line have ~100
submissions each; our own c026 (0.450) is the best of about eight calibrations. Expect regression on private for
public-picked variants, ours included.

**Class 3 is where the shared public stack is weakest** (`harness/class3_study.py`, expA75: NPX dbdrop with the truth also
removed from PubChem). Engine 1's generator recovers the truth for 89/250 and ranks it first before fusion for 55; after
fusion and overlays only 16 stay first. Class-3-simulation MRR 0.143 (c027 stack), 0.152 (child-028).

**Protecting the generated top-1** (`harness/gen_study.py`, expA76, pre-registered reading):

| Change on top of child-028 | NPX lib | fold0 lib | fold0 nospec | NPX dbdrop | Class-3 sim | Reading |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| generated top-1 -> rank 2 (child-029) | 0 | -0.0007 | -0.0003 | +0.0099 [+0.004,+0.017] | +0.0239 [+0.015,+0.034] | candidate |
| generated top-1 -> rank 1 (child-030) | 0 | -0.0131 [-0.024,-0.004] | -0.0003 | +0.0419 [+0.022,+0.065] | +0.0939 [+0.065,+0.124] | not a candidate (class-1 harm) |

The lock has the bigger upside whenever class 3 or PubChem-only molecules are a real share of the hidden test, and costs
class-1 molecules where engine 1 wrongly ranks a derivative first. Its public effect is large relative to noise (expected
+0.015 to +0.03 under mixed class shares, about -0.004 if class 3 is absent), so a gated public submit of child-030 is an
informative calibration of the hidden class mix, and child-030 is the natural diverse partner for the final pick.

## Rules

1. **Adopt changes on class-matched validation**, with a rule written before the numbers (as for expA72/73/76). The
   public result of a gated calibration submit is a sanity check: a drop of >= 0.010 blocks a change; smaller public
   moves neither confirm nor reject it.
2. **No public-tuned knobs.** We do not sweep thresholds or weights on the public board, and we treat public-sweep levers
   from other notebooks (rel>150, E2R2, FragGap) as unvalidated until a class-matched panel supports them.
3. **Final picks** (decided in the last week, logged in DECISION_LOG before 14 Dec 23:59 UTC; never left to Kaggle's
   automatic choice):
   - Pick A: the best-validated full stack (every class panel at or above its do-no-harm threshold).
   - Pick B: the strongest candidate whose per-molecule lists differ most from A (a different decision on the
     largest uncertain lever), so that max(private A, private B) has the best expected value. Two near-identical
     lists are never both picked.
   - Both must be committed kernels whose scoring rerun completed (a public score exists), so neither can fail at
     private scoring for runtime or packaging reasons.
4. **Prioritise private-only value.** Work that the public board cannot show well (class 3, rare adducts, isomer
   discrimination under exposure-free validation) is not deprioritised because its public delta is small.
5. **Current reading for the picks** (to be revisited with nospece2, E1-big, the child-028/029/030 public results and
   an independent class-3 panel): Pick A candidate = child-029 lineage (c028 + rank-2 generated insert, all panels at or
   above threshold); Pick B candidate = child-030 lineage (rank-1 lock) if its public calibration does not drop by
   >= 0.010 against child-028, else the best stack without E1 (c026 lineage) as the diverse partner.

## Probes and the private board (D-2026-10-16-04, private-risk tiers D-2026-10-16-05)

A probe measures a rule on the ~130 public molecules; the same rule then acts on the ~270 private molecules. What matters
is P(private net effect > 0). Monte Carlo (per-change win rate ~ Beta(1+w, 1+l), private change count scaled 270/130),
by k = public molecules where the rule's head and our final top-1 differ and one is right, and d = net public molecules
(probe minus probe_final, times N_public):

| k | d = +2 (public +0.015) | d = +4 (+0.031) | d = +6 (+0.046) |
| ---: | ---: | ---: | ---: |
| 4 | 0.72 | 0.91 | - |
| 8 | 0.68 | 0.84 | 0.94 |
| 12 | 0.65 | 0.80 | 0.90 |
| 20 | 0.62 | 0.75 | 0.85 |

Tiers (the approved reading, split by pick):
- **Pick A (robust)** may carry a rank-1 rule only if the probe shows d >= +4 (public >= +0.03) AND no class-matched panel
  contradicts it (every class-1 panel >= -0.003); P(private gain) about 0.8 or better.
- **Pick B (bold)** may carry a rank-1 rule at d >= +2 (public >= +0.015); the max of the two picks protects the downside.
- 0 < d < 2 -> rank-2 hedge only (the final top-1 stays; the downside is bounded). d <= 0 -> no change for that head.

## Two-pick portfolio for private gold

Only the better of the two final submissions counts. So the picks share every change that has strong evidence and differ
only on the uncertain levers (rank-1 locks, engine-2 trust, generated or PubChem heads): A takes the low-variance
version (hedges), B the high-upside version (locks). Whichever world the hidden class mix turns out to be, one of them is
positioned for it. Two lists that differ on few molecules waste the second pick. Every report states the expected
private effect of a change, not only its public delta.

## Next work that serves the private board

- nospece2 panel (both pools hold the truth): first evidence for engine-2 levers (E2R2, fusion weight) and the cost side
  of the generated-top-1 rules; gates child-028/029/030.
- Independent class-3 panel: an in-kernel mask that purges the truth from the pool, engine 2, DreaMS **and** the PubChem
  tier before generation, on a second population, to confirm expA75/76 outside the 250 documented NPX molecules.
- Generator recall: more analog parents, three-step combinations and extra natural-product transformations in
  engine 1's `derive`, judged on the class-3 panels with class-1 do-no-harm.
- E1-big (expA74) for isomer discrimination; its decision is on leak-free HOLD-180 PubChem candidates.
