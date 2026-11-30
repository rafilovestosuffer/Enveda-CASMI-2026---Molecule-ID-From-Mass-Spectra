# Enveda CASMI 2026: why the top teams score higher, and what we do about it (30 Nov 2026)

Agent analysis (Claude Code, worktree deep-research-scoring-analysis-cffa37). Every number below comes from an official-CLI file,
a public notebook read on 30 Nov, or our own logged readings. Inferences are marked (I). Deadline 14 Dec 23:59 UTC.

## 1. Where we stand

- Board 30 Nov 07:20 UTC (`tmp/lb_1130/`): 6,331 teams. Leader 0.569, rank 10 0.536, **gold (rank 22) 0.527**, rank 50 0.519,
  rank 100 0.515, rank 150 0.512. **Ours 0.513 = rank 147** (child-116).
- Public notebook frontier: **0.512** (ishankarnick, "Parent-Spectrum Evidence", published 29-30 Nov). Before that 0.511.
- Gold needs +0.014 on public. At ~130 public molecules a rank-1 answer is worth 0.0077, so that is about **2 more rank-1
  answers** (or 4 rank 2 -> 1 moves). On private (~270 molecules) it is about 4 more rank-1 answers.
- Closed today: P126NL 0.016 (neutral-loss term) and P126GE2 0.019 (GLACIER w 2.0), both at or below their closed bands.

## 2. What the score is made of (ishankarnick's truncation probes on the 0.509 notebook)

| lists cut to | public |
|---|---:|
| rank 1 only | 0.464 |
| ranks 1-2 | 0.500 |
| all 25 | 0.509 |

About 61 of ~130 public molecules are right at rank 1, rank 2 holds 9-10 more, ranks 3-25 together hold 0.009. For about half
the molecules the answer is not in the top 2, and for most of those it is not in the list at all. Our earlier diagnosis agrees:
the missing points are mostly class-3 molecules (not in PubChem / COCONUT), of which our final lists score about 2 of ~65.

## 3. Who is above us and how they got there

**Board history** (saved official-CLI snapshots, top teams of today):

| team | 25 Oct | 8 Nov | 15 Nov | 23 Nov | 25 Nov | 30 Nov |
|---|---:|---:|---:|---:|---:|---:|
| pjmathematician | 0.464 | 0.484 | 0.504 | 0.526 | **0.562** | 0.569 |
| Shehab Alshehabi | 0.493 | 0.537 | 0.549 | 0.554 | 0.554 | 0.556 |
| Legends | 0.489 | 0.503 | 0.507 | 0.530 | **0.551** | 0.551 |
| Johnny Lee | - | 0.486 | 0.504 | 0.521 | **0.545** | 0.549 |
| Oleksandr Parfionov | 0.504 | 0.529 | 0.536 | 0.539 | 0.542 | 0.543 |
| public notebook frontier | 0.466 | 0.48x | 0.49x | 0.505 | 0.509 | 0.512 |
| ours | 0.465 | 0.480 | 0.487 | 0.501 | 0.513 | 0.513 |

Findings:

1. **The top teams have been 0.03-0.04 above the public frontier for over a month** (25 Oct: 0.493-0.504 vs public 0.466).
   They have their own stronger pipelines and they also absorb each public release (I).
2. **The virtual-tier release (24 Nov) is where the top separated further.** Between 23 Nov 16:00 and 25 Nov 13:00 UTC,
   pjmathematician +0.036, Johnny Lee +0.024, Legends +0.021, Jaret Arnold +0.018, while the public notebook gained +0.004
   (0.505 -> 0.509) and so did we (child-116 0.513). A class-3 candidate source was the new public ingredient; teams with
   stronger ranking turned it into about 3-5 extra rank-1 answers, we turned it into about half of one (I).
3. **Selection explains most of 0.514-0.525, not the gold zone.** Median submissions per score band: 0.505-0.511 28;
   0.511-0.514 39 (729 teams = the public-fork block); 0.514-0.520 102; 0.520-0.527 132; 0.527-0.540 205; >= 0.540 244.
   Our near-identical children spread SD ~0.003, so best-of-~200 by public adds ~+0.008 with no real gain. But four teams
   reached >= 0.520 with <= 60 submissions (tengku 0.530 / 47, istinetz 0.526 / 56, tk 0.524 / 41, StupidXie 0.522 / 27):
   real gains of +0.01-0.02 over the public stack exist.
4. Discussions hold no top-team write-ups. Host clarified (761952) that an offline-enumerated derivative table is allowed for
   class 3 and that class labels do not affect scoring. MS2Forge checkpoints (a de novo model) were taken down on 29 Nov.

## 4. What we are missing (I)

- **Class-3 conversion.** The tier (47.7M one-step derivatives of the pool) holds the answer for many class-3 molecules, but its
  order is z(FPNet fingerprint) + 0.25 prior + two small scorers. In tier-only probes its new candidates are worth only
  ~2.5 reciprocal-rank units on public (VNEWO 0.020; P126A 0.021). Our re-orders by bi-encoders (P126B 0.005), MetFrag
  (VNEWM 0.015), GLACIER (P126GE 0.025 / P126GE2 0.019) and neutral losses (P126NL 0.016) did not raise it materially.
- **The one signal that did raise it is spectral and reaches the whole window:** parent-spectrum evidence (does the query
  look like the spectrum of the tier row's parent, allowing the precursor shift). ishankarnick's tier-only pairs 0.020 -> 0.023
  and 0.019 -> 0.023; offline on 204 held-out structures the tier reaches, MRR 0.694 -> 0.725.
- **The hidden test is a related set.** Quick look today: 51 of the 250 enveda-np-examples (same timsTOF campaign as the hidden
  test) are one derive.py transform from another np-example (20.4 %; sugar on/off for 30 of 56 edges); random 250-structure
  samples of other libraries and of enveda-180 show 0 %. On those pairs the public modified-cosine rule scores median 0.61
  vs 0.05 for random pairs. So in the hidden test a class-3 molecule's parent is often another test molecule, whose timsTOF
  spectrum we have even when the parent has no library spectrum. No public notebook uses that for the tier.

## 5. What is running now (all pre-registered before any number)

| id | what | where | reading |
|---|---|---|---|
| child-136 | child-116 + public parent-spectrum evidence (order only, kmax 10, 2 scorers) | acct 1, submitted 08:23 UTC | D-2026-11-30-01 (paired with child-137) |
| child-137 | child-119 (own prior, eligible line) + the same | acct 1, submitted 08:23 UTC | D-2026-11-30-01 |
| child-138 | public 0.512 notebook unchanged + our g2m cell | acct 1, commit | D-2026-11-30-02 (vs 0.512) |
| P136P | VNEWO + public PS (tier-only; replicates 0.023) | rhrh, commit | D-2026-11-30-03 |
| P136W | P136P + within-test parents | rhrh, commit | pass if P136W - P136P >= +0.004 -> child-139 |

## 6. Honest outlook

- The public-port path (child-136 / -138) is worth about +0.001-0.003 in expectation: it protects the silver position and
  keeps us level with the public stack, it does not reach gold by itself.
- The only route seen today with the size gold needs is a better class-3 order. Within-test parents (P136W) is the cheapest
  concrete test of that; a pass would be worth porting into both final lines within a day.
- Final picks must still differ with E[delta] >= 0 (memory: block tie), and Pick B must stay on the eligible own-prior line
  (child-119 / -137) unless the host clears vtlp / vtpid generating code.
