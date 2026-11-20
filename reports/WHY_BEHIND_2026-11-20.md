# Why we are behind the 0.50+ teams, and what tonight's own research found (20 Nov 2026, ~23:40 Dhaka)

Gold is not won. Nothing was submitted in this session. `splits/FROZEN` untouched.

## Position (official CLI, board 20 Nov 16:40 UTC, `reports/lb_20261120b/` in the main checkout)

| | score | vs us | public molecules (~125 on the board) |
|---|---:|---:|---:|
| **child-106 (our best, ref 58598805)** | **0.495** | | rank 596 / 5,653, inside a 504-team tie |
| gold line (rank 21) | 0.507 | +0.012 | a displayed 0.508 is about +2 molecules at rank 1 |
| leader (Shehab Alshehabi) | 0.552 | +0.057 | about +7 molecules |

Only 57 teams are at 0.500 or above. 626 teams are at 0.495 or above, almost all on the same public notebook.

## How the teams above us got there (board snapshots 9-20 Nov)

| team | 9 Nov | 20 Nov | submissions 9 -> 20 Nov |
|---|---:|---:|---:|
| Shehab Alshehabi / democat / Parfionov / Savko | 0.525-0.537 | 0.532-0.552 | 104-233 -> 145-287 |
| goonew | 0.480 | 0.525 | 21 -> 74 |
| Terry Luo | 0.484 | 0.520 | 14 -> 55 |
| Aneesh & Yash | 0.407 | 0.514 | 10 -> 58 |
| MarvinTMB | 0.484 | 0.510 | 19 -> 27 (0.484 -> 0.510 in its last 3) |
| HMC_Stevelee / grinders / Shuta TAKANO | 0.490-0.493 | 0.507-0.509 | 170-209 -> 227-264 |

- The top four have been above 0.52 for at least 11 days and have no public notebooks: independent pipelines.
- A second wave jumped +0.03 to +0.10 with few submissions between 12 and 20 Nov. Few submissions plus a large jump is a
  method change, not board tuning. Their method is not public (the 20 Nov public frontier is 0.495, which we now hold).
- Several teams at 0.507-0.510 have 190-320 submissions. On a ~125-molecule board a few molecules of that is selection;
  part of the 0.505-0.510 band will not hold on the private 2/3.

## Root causes on our side

1. **Our base is someone else's 30-layer stack, tuned on the public board.** Every own component we plug in is scored
   through fusion weights set for other people's components. Measured: our E1 GLACIER fine-tune +0.159 on held-out
   isomers -> public -0.009; the 0.484 base notebook's authors retrained FPNet (+26.5 % Tanimoto offline) and lost 7 of
   7 board swaps (their write-up inside the child-106 notebook); DreamsFP, SIM-FP,
   FRIGID, MS2DeepScore fine-tunes all stalled at the integration step.
2. **Our validation cannot see the decisions that decide the score.** NPX panels are famous molecules (popularity and
   library hits work there, not on the test) and forward models saw them; HOLD-180 is drug-like enveda-180 structures
   with PubChem-only lists. Panel wins that lost on the board: PubChem lock (-0.086), vendor prior (+0.069 panel ->
   -0.024 board), PC_N1 15k + band (HOLD +0.02 -> -0.006), learned PubChem gate (0.439 -> 0.415). Tonight the concurrent
   agent's expA219 isomer model also lost on HOLD (-0.036) and library-visible lists (-0.059).
3. **The score is top-1 accuracy on same-formula isomers.** About 40 % of the test is estimated to be class 3 (not in
   PubChem; `CLASSMIX_RECALL_2026-10-28.md`), so the realistic ceiling is about 0.56-0.60, and the leader is near it.
   178 of 185 retained truths below rank 1 share the head's formula. Every point left is a rank-1 isomer decision, which
   is exactly what our panels cannot measure.
4. **Process.** Since late October the loop has been "fork the newest public notebook, add one knob". It tracked the
   public frontier (0.465 -> 0.481 -> 0.487 -> 0.492 -> 0.495) but cannot lead it.

## Own research tonight: library-verified rejection (both pre-registered, both FAIL, line closed)

Idea, taken from the official class definitions: class 2 and 3 answers have no public spectra, and a class-1 answer's
own spectra match the query. So a guess whose own public reference spectra all mismatch the query should be wrong in
every class. The pipeline uses library similarity only as a bonus, never as negative evidence.

- **expA221** (`reports/expA221_prereg_2026-11-20.md`, D-2026-11-20-21): on the 250 np-example molecules (same instrument
  as the test), with all references the truth is almost never rejected (0.4 % at t = 0.20) while 48 % of same-formula
  decoys are. But when the truth has only 1 or 2 references, 32 % / 17 % of truths are rejected. FAIL.
- **expA222** (`reports/expA222_prereg_2026-11-20.md`, D-2026-11-20-22): same-adduct references only, at least R of them,
  dev/confirm split. Safe (confirm: 0 % / 3.2 % truth rejection) but only 12.8 % of decoys rejected (< 20 % bar). FAIL.
- **What it teaches:** the same structure's public spectra often do not match a timsTOF test spectrum (other adduct,
  collision energy, instrument). Cross-instrument library evidence is weak for compounds with few references. That is
  also why less-famous class-1 molecules are missed at rank 1. Code: `EXP/EXP002/libverify/`; the child-107 cell was
  built and tested on real spectra, but it is not submitted and is not to be submitted.

## Plan (in order)

1. **Read expA218** when chain c218 lands its replay (armed for 21 Nov 00:10 UTC): child-106 per-layer final lists on 226
   MassBank molecules. First production-matched map of where child-106 loses truths (absent / rank 2-5 / displaced).
2. **Rank-map child-106 on the real test with three probe submissions** (rank 1 only, rank 2 only, ranks 3-25 only,
   CCO elsewhere). The October probes were the only measurements that ever predicted the board. Cost: 3 of the 5 daily
   slots, no tuning.
3. **Then one own model aimed at the measured bucket.** If most public truths are absent, the target is PubChem-channel
   recall (only 1,185 of 2,304 shortlisted NP-hold truths reach the channel's top 25). If many sit at ranks 2-5, the
   target is a head arbiter that keeps the leader unless a challenger clearly wins.

## Open items for Rafi

- **Compliance:** child-106 (and the whole Variant-M lineage) uses `src_spectral_library` from the PubChem popularity
  prior (bonus on ranks 2-25 when the molecule has a library hit). Thread 760328 asks whether that flag counts as
  NIST-derived because it includes NIST MSDC depositor records; no host answer yet. If it is ruled out, a final pick needs
  `SPEC_W = 0` or a flag rebuilt without NIST.
- Thread 760683 asks whether competition data may be sent to hosted AI assistants (Claude Code, ChatGPT). No host answer
  yet. It concerns how this project is run.
