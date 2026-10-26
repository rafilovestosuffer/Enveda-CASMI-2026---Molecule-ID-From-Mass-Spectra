# Why the score is stuck at 0.465 — diagnosis from real-test probes (26 Oct 2026)

All numbers are public-leaderboard scores of our own probe submissions (one molecule = 0.008 if the public set is 127
molecules). Probes submit one source of candidates and 'CCO' elsewhere, so each score is that source's share of the score.

## 1. Where the 0.465 comes from

| probe | public | reading |
| --- | --- | --- |
| final list, top-1 only (c027 lineage) | 0.417 | ~42 % of molecules are right at rank 1 |
| full final list (same lineage) | 0.454 | ranks 2-25 add only ~0.037 |
| engine 1 database candidates alone | 0.354 | fusion of the two engines is worth ~+0.10 |
| engine 2 list alone | 0.361 | |
| PubChem-only extras | 0.043 | |
| PubChem lead where it differs from our top-1 | 0.000 (ours 0.102) | the fusion is right to ignore it |
| engine 2 lead where it differs | 0.015 | |

**The score is essentially top-1 accuracy, and our top-1 is already the best of every single source.**

## 2. Where the missing points are

About half of the molecules have no right answer anywhere in our 25 candidates: they are new structures that no database
holds. The only real-test source that contains some of them is engine 1's **generated** candidates:

| probe | public |
| --- | --- |
| generated, engine 1's generator (config D) | 0.011-0.018 |
| generated, config D + SWAP products, engine 1's order | **0.042 (~5.3 molecules)** |
| same candidates, ordered by our DreamsFP-v2 r2b | 0.022 |
| engine 1's generated top-1, gated molecules | 0.007 |
| engine 1's generated top-1, ungated subset | 0.000 |
| our fused top-1 on gated molecules | **0.188 (~24 molecules)** |

So: the novel truths sit **below rank 1** of engine 1's generated list (mostly SWAP products), while our fused rank 1 is
right for many of the "hard" (gated) molecules too.

## 3. Why our attempts failed

| attempt | what it broke | public |
| --- | --- | --- |
| child-066: SWAP products inside engine 1 for every molecule | decoys overrode right rank-1 answers | -0.050 |
| child-064b: one SWAP product at rank 3, r2b order | r2b ranks generated candidates ~2x worse than engine 1 | +0.001 |
| top-1 locks / inserts (child-069 / 077 / 079 design) | generated top-1 is almost never right | closed by probes |
| networking (lean-NET, child-070 / 071) | no signal | -0.003 |
| neural rerank (0.466 / 0.467 public lever, our own models) | information overlaps the forward models | ~0 on our panels |

Offline wins did not transfer because our panels were biased: the NP-example panels are famous molecules (popularity
works there, not on the test), several engine-1 and forward models had seen the panel molecules (leaks), HOLD-180 measures
only the PubChem route, and the sibling-based generation numbers came from family-structured NP examples.

## 4. The design left open: child-080

Keep the fused list (and its rank 1) unchanged; for gated molecules run engine 1 a second time with SWAP products on, only
to read its ranking of generated candidates; put its top 3 new structures at ranks 2, 3, 4. This is the first design that
respects all three facts above (rank 1 untouched, engine-1 order, several generated slots). Rule fixed before running
(D-2026-10-26-05): vs child-064b r3, +1 molecule or more -> new base; within one molecule -> noise; -0.008 vs child-060b ->
closed.

## 5. What gold would take

Gold is 0.474 (rank 18 of 4,074 on 26 Oct); we are 0.465. That is about +1 public molecule, but the private set is 2/3 of
the test, so only a real gain counts. The ~5.3 molecules of generated mass is the largest real-test reservoir we have
measured; capturing a third of it is gold-sized.

## 6. How the top teams get 0.48-0.50 (board + their own posts, 26 Oct)

- They experiment a lot more: top-30 median 79 submissions vs 27 for the 0.465-0.467 public copies. MarvinTMB reached 0.484
  on 8 Oct with 16 submissions and says no NIST or extra data is needed: an independent pipeline, not the public lineage.
- Udam Liyanage (discussion 743254): 98 % of database-route errors are **same-formula isomers**; structure-aware evidence
  (in-silico fragmentation) is where their gains came from; generated candidates did not pay off for them either.
- Class 3 is flat on the leaderboard for everyone (751300, 750241).
- Some top scores may come from NIST-trained models (banned, hard to enforce, 744470). We will not use them.

**So the gap to gold is mostly in ranking isomers we already list, not in finding new molecules.** Our own numbers agree:
ranks 2-25 add ~0.037, i.e. roughly 10-19 public molecules have the right answer below rank 1 — about three times the
class-3 generated reservoir. Probe SWAP12 (ranks 1 and 2 swapped, 28 Oct) measures exactly how many sit at rank 2; if
that is 10 or more, a rank-1 / rank-2 isomer arbiter built on structure-aware evidence becomes the main project.
