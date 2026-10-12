# Enveda CASMI 2026 — STRATEGY v3 (PROPOSAL, 12 Oct 2026; not locked until Rafi approves and DECISION_LOG has it)

Supersedes the priority order in `docs/STRATEGY.md` (v2) if approved. Hard stops in `CLAUDE.md` unchanged.

## 1. Where we stand (official CLI, 12 Oct 2026 16:03 UTC)

| item | value |
| --- | --- |
| Field | 3,143 teams |
| Own best public | **0.439** (child-009, ref 57103398), rank ~400 |
| Public gold line (rank 16) | **0.450** |
| Public silver line (top 5%, rank 157) | **0.440** |
| Public bronze line (top 10%, rank 314) | **0.440** |
| Copy cluster | **290 teams at exactly 0.440** (E006 "window 40 + ICE fallback"); 100 at 0.438 |
| Top | 0.491 |
| Public LB size | **~130 molecules** (aryan / probe comment; hidden test ~400). One rank-1 change = **~0.008 public** |

Consequences:
- On public we are **outside every medal line by one molecule**. That is noise, not a gap.
- On private (~270 molecules) the 290 cluster teams get one shared score X. Silver needs private > X **and** ahead
  of most of the ~120 teams above the cluster. Only a real gain of **≥ +0.015 private (≈ 4 molecules)** does that.
- No public notebook measures above 0.440 (diff of 8 newest forks: all are recombinations of the same two engines).
  Knob ladders on c009 (alpha, KRR, S_TAU, FUSE_N) move at most 1 public molecule each: **public cannot rank them**.

## 2. Where the points are (measured on our fold-safe dumps, 244 NP molecules)

| measurement | value |
| --- | --- |
| Pool-absent class: truth in PubChem top-25 / top-1 | **52% / 12.7%**; 17 of 25 candidates share the true formula |
| Same, PubChem list reordered by z(f.z)+z(ICE)+z(GLACIER) (cross-formula) | top-1 **22.5%**, PC-list MRR 0.221 → **0.313** (+0.092, CI +0.064..+0.121) |
| Full pipeline, that reorder | dbdrop +0.011 [+0.004,+0.022], lib +0.002, nospec −0.0007 (production already reorders *within* formula) |
| Pipeline on pool-absent | **0.084–0.094** vs PC list alone 0.31 → the **gate** (where PubChem candidates enter) loses most of it |
| Estimated pool-absent share of the hidden test | ~40–50% (our 0.433 decomposition; gnshx; aryan's 18% does not add up) |

Leak caveats (must be fixed before trusting any forward-model number):
- ICEBERG / GLACIER are MassSpecGym **msg_all** checkpoints; MassSpecGym is 99.7% inside train. The 250 np-examples
  have spectra in riken/gnps/mona/massbank, so our harness truths were probably **seen by the forward models**.
- E1 (timsTOF GLACIER fine-tune) eval used **train structures as decoys** that E1 was fine-tuned on → memorised decoys
  score low → truth rank inflated. Public: −0.009.

## 3. Strategy in one line

Stop tuning on a 130-molecule public board. Build **HOLD-180**: a leak-free, instrument-matched validation and
training set from the **36,169 hold structures that exist only in enveda-180** (never in a public library, so never in
MassSpecGym; never seen by the fold-safe FPNet). Decide every ordering / gating / forward-model lever there, then
ship one structural change: a **learned final ranker over pool + PubChem candidates** (rank 1 is where the score is).

## 4. Phases

**P1 (13–19 Oct) — HOLD-180 forward scores (≈1–2 GPU h).**
- Inputs: the running `pc-dump-hold{0..3}of40` CPU shards (PubChem groups, fold-safe FPNet f.z, truth flag).
- New GPU kernel `fwd-hold`: for ~1,000 enveda-180-only molecules, ICEBERG + GLACIER (pretrained) + GLACIER-E1 on the
  PubChem top-25 (both truth and decoys unseen by every model). Output per-candidate scores.
- Decisions it settles: (a) cross-formula PubChem reorder weights; (b) whether E1 helps on honest decoys;
  (c) negative-mode coverage value (E1 covers [M-H]-, formate; pretrained does not).

**P2 (15–31 Oct) — gate on expected MRR.** With calibrated P(truth at PubChem #1) and P(truth at pool #1), the
MRR-optimal list is "sort by probability". Fit both on HOLD-180 (absent = dbdrop simulation, present = pool kept) and
replace the hand gate (LIB_TAU / REL_TH / S_TAU / slots). Check on the fold0_np three classes as a do-no-harm test.

**P3 (Nov) — unified final ranker (LTR).** Candidates = c009 final top-25 ∪ PubChem top-25. Features: fold-safe FPNet
f.z, pool ranker score/rank, ICE, GLACIER, E1, fragment-explanation (MetFrag-lite), formula rank, popularity, source
flags, lib_max. LightGBM lambdarank trained on HOLD-180 groups (present + absent), GroupKFold by structure, ≥ 3 seeds.
Production: final cell on top of c009, per-molecule fallback to the c009 list. Teammate GPU after the official merge.

**P4 (1–14 Dec) — select.** Pick A = c009 lineage (cluster-equivalent safety). Pick B = c009 + final ranker, only if
HOLD-180 gain is ≥ +0.015 mix-weighted with CI > 0 and fold0_np classes show no harm. No new ideas in the last 3 days.

## 5. Submit policy (proposed change)
- Use public submits only to (a) catch breakage of structural changes and (b) detect effects ≥ 0.02. Not for knob ladders.
- The queued child-012 ladder (alpha 0.85/0.45, KRR, S_TAU, FUSE_N, REL_PROMO) stays queued only until a P1/P2 child
  is ready; then those children go to the front. Each ladder result is ±1 molecule: record it, never act on it alone.

## 6. Do not
- Popularity-weight tuning on np-examples (aryan: +0.50 offline, +0.075 LB).
- More PubChem promotion to rank 1 without the P2 probability model (dmitrii v20 −0.012; c003 join −0.034).
- MassBank promotion dataset (CC BY-NC-SA warning) until Rafi clears the licence.
- De novo generation (no measured gain anywhere).
