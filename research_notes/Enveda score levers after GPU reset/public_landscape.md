# Enveda CASMI 2026: public landscape on 30 Oct 2026 (leaderboard shape, top public notebooks, assets, red flags)

All data comes from the official Kaggle CLI 2.2.4 run in Git Bash from the repo folder, for this competition only. Nothing was fetched from kaggle.com pages. Pulled notebooks were read as text (JSON parse plus `ast.literal_eval` of string literals) and never executed. No submits, pushes, commits or repo edits were made.

Local evidence root (scratchpad): `C:\Users\Rafi\AppData\Local\Temp\claude\C--Users-Rafi-Desktop-ENVEDA-CASMI\796725aa-52a5-40d4-88f2-ee5e4725ef35\scratchpad\`
- `pub_1030\lb_csv\enveda-CASMI26-molecule-id-mass-spectra-publicleaderboard-2026-10-30T09_23_02.csv` is the leaderboard CSV. The zip is in `pub_1030\leaderboard\`.
- `pub_1030\kernel_lists\scoreDescending_p1..3.csv` and `dateRun_p1..3.csv` are the notebook lists.
- `pub_1030\<owner>__<slug>\` holds each pulled notebook. Text extracts are in `work\extract\<owner>__<slug>\{code.py,markdown.md,meta.txt}`.
- `pub_1030\ds_meta\` holds the dataset metadata and file lists.
- `work\cli_times.log` has the UTC time of every CLI call.
- `work\lb_analysis.txt` and `work\top50_table.md` hold the leaderboard analysis.
- Baselines used for the comparison:
  - the 28 Oct 17:17:02 UTC CSV, `reports\codex_position_20261028\enveda-CASMI26-molecule-id-mass-spectra.zip`;
  - the 27 Oct 18:21:07 UTC CSV, `tmp\pub_1028\leaderboard\`;
  - the 27–28 Oct pulls in `tmp\pub_1028\`.

## Leaderboard now: team count, our rank, rank-1/10/18 scores, silver and bronze lines, clumps ≥ 0.464, top-50 movement since 27–28 Oct

### Takeaway
The board moved up sharply after 28 Oct:
- A public 0.477 recipe (busyaprime, first read 28 Oct about 08:48 UTC) was copied by about 400 teams. The 0.477 block went from 2 teams (27 Oct) to 72 (28 Oct) to 414 (30 Oct).
- Both public medal lines below gold now sit inside that block. Silver (rank 218) and bronze (rank 436) are both 0.477.
- The gold line (rank 18) rose to 0.482, and rank 1 is 0.517.
- Our team is unchanged at 0.466, has made no submission since 28 Oct 07:48 UTC, and fell from rank 636 to rank 808.

### Cited Findings
**Snapshot log (UTC):**
- `kaggle competitions leaderboard -s` ran 09:22:45–09:22:57.
- The full CSV download (`-d`) ran 09:22:58–09:23:03. The file is stamped 2026-10-30T09_23_02.
- The kernel lists ran 09:25:47–09:26:46.
- The notebook pulls ran 09:28:55–09:32:32 and 09:42:29–09:42:46.
- The dataset metadata and user lists ran 09:38:03–09:39:28.
- Source for all of these: [cli_times.log](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/work/cli_times.log).

**Field and lines:**
- The CSV has 4,367 rows: 4,366 ranked teams and 1 rank-0 row. — [LB CSV 30 Oct 09:23 UTC](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/pub_1030/lb_csv/enveda-CASMI26-molecule-id-mass-spectra-publicleaderboard-2026-10-30T09_23_02.csv)
- Medal ranks use the repo formula: gold = 10 + floor(0.002·N) = 18, silver = floor(0.05·N) = 218, bronze = floor(0.10·N) = 436.
  - Rank 1: 0.517, "Oleksandr Parfionov" [parfyon], 81 submissions.
  - Rank 10: 0.484, "deoxy". Ranks 10–13 are all 0.484.
  - Rank 18 (gold): 0.482, "Dunyuan Zha". The 0.482 group spans ranks 17–19.
  - Rank 218 (silver): 0.477.
  - Rank 436 (bronze): 0.477.
  - Source: [lb_analysis.txt](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/work/lb_analysis.txt)
- Our team (rafiurrahman01 + rhrhrhrhrh) is at rank 808 with 0.466. It has 79 submissions, and the last submission date is 2026-10-28 07:48:06, the same as at the 28 Oct 17:17 snapshot (rank 636 then). — [lb_analysis.txt](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/work/lb_analysis.txt)
- Clump sizes at 30 Oct 09:23 UTC:

  | Score | Teams | Ranks |
  |---|---:|---|
  | 0.517, 0.513, 0.501, 0.499, 0.495 | 1 each | 1–5 |
  | 0.490 | 2 | 6–7 |
  | 0.489 | 1 | 8 |
  | 0.486 | 1 | 9 |
  | 0.484 | 4 | 10–13 |
  | 0.483 | 3 | 14–16 |
  | 0.482 | 3 | 17–19 |
  | 0.481 | 3 | 20–22 |
  | 0.480 | 6 | 23–28 |
  | 0.479 | 9 | 29–37 |
  | 0.478 | 10 | 38–47 |
  | **0.477** | **414** | **48–461** |
  | 0.476 | 6 | 462–467 |
  | 0.475 | 8 | 468–475 |
  | 0.474 | 7 | 476–482 |
  | 0.473 | 13 | 483–495 |
  | **0.472** | **119** | **496–614** |
  | 0.471 | 6 | 615–620 |
  | 0.470 | 13 | 621–633 |
  | 0.469 | 9 | 634–642 |
  | 0.468 | 97 | 643–739 |
  | 0.467 | 66 | 740–805 |
  | **0.466** | **52** | **806–857 (ours)** |
  | 0.465 | 119 | 858–976 |
  | 0.464 | 150 | 977–1126 |

  Cumulative counts: ≥0.500: 3 teams; ≥0.490: 7; ≥0.483: 16; ≥0.480: 28; ≥0.476: 467; ≥0.472: 614; ≥0.466: 857. — [lb_analysis.txt](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/work/lb_analysis.txt)

**The same lines at the earlier snapshots:**
- 28 Oct 17:17 UTC: 4,255 teams; rank 1 0.513 (Savko); rank 10 0.484; gold (rank 18) 0.479; silver (rank 212) 0.472; bronze (rank 425) 0.469; our rank 636.
  - Clumps: 0.477 = 72 (ranks 20–91), 0.472 = 251, 0.468 = 123, 0.467 = 83, 0.466 = 67, 0.465 = 130, 0.464 = 168.
  - Teams ≥ 0.480: 17. Teams ≥ 0.476: 94.
  - Source: [lb_analysis.txt](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/work/lb_analysis.txt); [position.json](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/codex_position_20261028/position.json)
- 27 Oct 18:21 UTC: 4,183 teams; gold (rank 18) 0.476; silver (rank 209) 0.468; bronze (rank 418) 0.467.
  - Clumps: 0.477 = 2, 0.472 = 90, 0.468 = 181, 0.464 = 192.
  - Source: [lb_analysis.txt](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/work/lb_analysis.txt)
- busyaprime's notebook text records a midpoint at 29 Oct 06:04 UTC: 4,295 teams; 231 at 0.477, 175 at 0.472, 107 at 0.468, 158 at 0.464; gold rank 18 at 0.481; first place 0.516. — [busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way (CLI pull 09:29 UTC)](https://www.kaggle.com/code/busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way)

**Top-50 movement:**
- 28 of today's top 50 were not in the top 50 at 28 Oct 17:17.
- 115 teams are new on the board since 28 Oct 17:17, and 187 since 27 Oct 18:21.
- Teams at ≥ 0.478 went from 19 to 47.
- Source: [lb_analysis.txt](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/work/lb_analysis.txt); full table in [top50_table.md](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/work/top50_table.md)
- Jumps since 28 Oct 17:17 (score change, submissions added):

  | Team (now rank) | Score change | Submissions added |
  |---|---|---:|
  | parfyon (1) | 0.510 → 0.517 | +8 |
  | Shehab Alshehabi (3) | 0.495 → 0.501 | +9 |
  | team051 (6) | 0.484 → 0.490 | +9 |
  | **heliosli (9)** | **0.483 → 0.486** | **+5, last 29 Oct 20:18** |
  | Igor (Yehuda) Itkin (13) | 0.472 → 0.484 | +11 |
  | 青葉 涼風 [suzukaze] (15) | 0.346 → 0.483 | +3 |
  | HMC_Stevelee (16) | 0.471 → 0.483 | +10 |
  | Tristan Zhang (19) | 0.455 → 0.482 | +8 |
  | maekeso (27) | 0.467 → 0.480 | +11 |
  | uki706 (34) | 0.465 → 0.479 | +4 |
  | Subramanya N (41) | 0.468 → 0.478 | +1 |

  Most of the remaining new top-50 entrants came from 0.471–0.477 and now read 0.478–0.481. — [top50_table.md](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/work/top50_table.md)
- Teams with no change since 27 Oct:
  - Savko 0.513 (188 submissions, +7)
  - pikachu 0.499 (+7)
  - CHU1PC 0.495
  - Paweł Biernat 0.490 (0 new submissions)
  - JJ 0.489
  - MarvinTMB 0.484 (16 submissions, last 8 Oct)
  - deoxy 0.484
  - Oliver Ford 0.483
  - Source: [top50_table.md](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/work/top50_table.md)
- Lineage teams now:

  | Team | Score | Rank |
  |---|---|---:|
  | sanpier | 0.477 | 83 |
  | romantamrazov | 0.477 | 78 |
  | busyaprime | 0.477 | 74 |
  | alexchilton | 0.472 → 0.477 | 262 |
  | cngnguynhuuz | 0.472 → 0.477 | 196 |
  | romanrozen (RR & MM) | 0.472, 12 submissions, last 27 Oct 20:20 | 527 |
  | dmitriigluzdov | 0.465 → 0.472 | 498 |

  Source: [lb_analysis.txt](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/work/lb_analysis.txt)
- Order inside the 0.477 block:
  - The 69 teams already at 0.477 on 28 Oct sit at ranks 49–139.
  - The 345 later arrivals sit at ranks 48–461.
  - In 1,338 of 23,805 early/late pairs (5.6 %), the later arrival ranks higher.
  - Source: local check on the two CSVs ([LB CSV](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/pub_1030/lb_csv/enveda-CASMI26-molecule-id-mass-spectra-publicleaderboard-2026-10-30T09_23_02.csv)).

### Inferences
- Distance from our 0.466:
  - To the gold line: +0.016, about 2.0 reciprocal-rank units on about 127 public molecules (one rank-2→1 move is worth about 0.004).
  - To the 0.477 block: +0.011, about 1.4 RR units. Reaching 0.477 does not by itself place a team high inside the block; see the next point.
- If ties are broken by the earlier submission, a team reaching 0.477 now would land near the bottom of the block, around rank 460, which is below the public bronze rank (436). The block order is mostly arrival-ordered but not strictly. This fits hidden 4th-decimal differences between 0.477 variants. The tie-break rule itself is still unverified.
- The rise of 28 teams to 0.478–0.484 in about 40 hours has no matching public notebook. Many of these teams sit only 0.001–0.003 above 0.477, which is about one rank-2→1 move. With about 400 teams probing variants of one pipeline, much of this band is plausibly a best-of-many public-split selection effect, not a transferable lever. That is an inference, not a measurement.
- Big jumps from far below need something beyond the public recipe, because the public ceiling is 0.477 (or 0.478 for heliosli's private-weight page):
  - suzukaze: 0.346 → 0.483 in 3 submissions;
  - Tristan Zhang: 0.455 → 0.482.

  Possible sources are unpublished code, private sharing, or a large lucky step. None of these can be determined from the CLI.

### Gaps
- Kaggle's tie-break rule was not verified through the CLI. victorzhong0110's notebook asserts that ties are broken by submission time, but that is a participant claim.
- The CSV prints 3 decimals, so the hidden 4th-decimal order inside clumps is not visible.
- No information on what the 0.478–0.517 teams run. Apart from heliosli (rank 9), no top-30 team member authored any notebook in the 600 listed rows. antriksharya (rank 31) and xhhuang/wqsh (rank 35) have only older ≤0.468-era notebooks. Source: owner/member match over the [kernel lists](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/pub_1030/kernel_lists/scoreDescending_p1.csv).

## Public notebooks since 27 Oct: score and date order, what each changes vs the romanrozen/alexchilton lineage, and title claims vs team bests

### Takeaway
There is one new public score level, 0.477: busyaprime's "Two 0.472 Fixes, Merged the Right Way".
- The parallax fragment check's rank-1 moves are computed on the V2 order (w_mid 0.50).
- Those moves are grafted onto alexchilton's leader-safe w_mid 0.75 order as [new leader, old leader] + rest.
- Two 0.472 changes that scored 0.472 when stacked plainly reach 0.477 this way.

Every other new public notebook is either a copy of that recipe or a variant whose author's team best stays at 0.477 or lower: k14 dedup, a loosened leader rule, LIB_TAU 1.1, a class-3 insert, FP soup, frag tolerance, FLARE. Only heliosli's notebook displays more (0.478 per alexchilton's note), and it depends on private weights.

### Cited Findings
**How to read the order.** `kernels list --sort-by scoreDescending` returns no score values. Order is read against team bests:
- Positions 2–27 are the 0.477 group. Kunal's team best is 0.477, and busyaprime's page shows 0.477 at position 7.
- Position 28 is romanrozen (page 0.472 per busyaprime).
- Positions 63–64 are 0.468 (kozykappa, flexonafft).
- Positions 86–88 are 0.466 (sanpier, gwey1025, borrun).
- Source: [scoreDescending_p1.csv](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/pub_1030/kernel_lists/scoreDescending_p1.csv); [score_order.txt](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/work/score_order.txt)

**scoreDescending, top 30.** The author's team best (30 Oct) follows each entry. "Copy of busyaprime" means a code diff of at most a comment line.
1. heliosli/happy-to-make-the-dataset-public-if-it-helps (run 28 Oct 09:50). Team 0.486.
2. kunaldesale2408/enveda-casmi-2026-mid (30 Oct 06:37). Team 0.477.
3. pablodiegoo/enveda-casmi26-starter-notebook (29 Oct 21:02). Team 0.477 from 2 submissions.
4. romantamrazov/casmi-2026-spectral-parallax (28 Oct 14:56). Team 0.477.
5. alexchilton/casmi26-lb-0-477-0-472-weights-fragment-check (30 Oct 09:10). Team 0.477.
6. youyouwou/casmi26-v120rel150. Team 0.477.
7. busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way (29 Oct 06:05). Team 0.477.
8. rajrajak99 v1300 "SOTA PXM 0477". Team 0.477.
9. rajrajak99 v1320 "Pure Shield PXM". Team 0.477.
10. pjmathematician e303-pub477-gpu: copy of busyaprime. Team 0.477.
11. lichardliu007 004-v2. Team 0.477.
12. n10705013 "repro parallax 0477": identical to current parallax. Team IDEA 0.477.
13. cngnguynhuuz fork-m477: copy of busyaprime.
14. adityaraj0612 pub477-fork-m1.
15. rajrajak99 v1400 "SOTA Dedup 0477".
16. rajrajak99 v1420.
17. cngnguynhuuz fork-c3r5.
18. guhongbin v537-frag-wmid075: copy of busyaprime.
19. eeshanvaghjiani2004 pub477-base.
20. alaricer "LB 0.477 + frag tuned".
21. ndaedzomukhuba busy0477.
22. youyouwou v125 libtau 1.1.
23. guhongbin v542 wmid0625.
24. rajrajak99 v1410.
25. guhongbin v538 wmid050.
26. guhongbin v539 wmid100.
27. rogersjohnson busyaprime-wmid1p0.
28. romanrozen/0-468-casmi-from-peaks-to-structures. Team 0.472.
29. youyouwou v117ms2dsnm.
30. theomainetucker/casmi-2026-flagship-hybrid-sota. Team 0.472.

Sources: [scoreDescending_p1.csv](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/pub_1030/kernel_lists/scoreDescending_p1.csv); team bests via [LB CSV](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/pub_1030/lb_csv/enveda-CASMI26-molecule-id-mass-spectra-publicleaderboard-2026-10-30T09_23_02.csv)

**dateRun, newest first (top 25).** Team best in brackets.
1. alexchilton fragment-check (30 Oct 09:10)
2. tusharkumar2304/public-0477-hard400-1500-spectra (08:36) [0.394]
3. victorzhong0110/candidate-budget-engineering-for-mrr-ranking (07:45) [0.464]
4. alaricer frag tuned (06:55)
5. kunaldesale2408 MID (06:37)
6. guhongbin v544 frag-notail (05:35)
7. guhongbin v543 frag-wmid0875 (05:35)
8–12. rajrajak99 v1540 / v1530 / v1520 / v1510 / v1500 "physics" variants (04:06–04:11) [0.477]
13. cngnguynhuuz fork-c3g2 (02:39)
14. chr1snv/massspectosmiles (02:36) [not on board]
15. guhongbin v542 (00:37)
16. rushikeshpundkar notebook (29 Oct 23:25) [not on board]
17. pablodiegoo starter (21:02)
18. theomainetucker flagship (20:01)
19. mononom/casmi26-explained-for-humans (19:33) [0.477]
20. denpugovkin/casmi-2026-protected-tail-explained-peaks (18:13) [0.365]
21. cngnguynhuuz fork-rr477 (15:01)
22. cngnguynhuuz fork-c3r1 (14:58)
23. bartoye BB20261029 [not on board]
24. youyouwou v125 (13:44)
25. ndaedzomukhuba alex0477 (13:26)

Source: [dateRun_p1.csv](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/pub_1030/kernel_lists/dateRun_p1.csv)

**The 0.477 recipe (busyaprime m1).** Its own markdown describes it as follows.
- It is Spectral Parallax version 22 with the provenance reranker off, `VARIANT='CUSTOM'` (w_top 0.25, w_mid 0.75, offset 3), `PHYSICAL=True` and `FRAG_ON_V2=True`.
- The merge cell works per molecule:
  - It applies only if V2[0] == CUSTOM[0] and the fragment-check output has the same candidate set.
  - If the fragment check moved the V2 leader, the answer is [P[0], V[0]] + the CUSTOM order.
  - Otherwise the answer is the CUSTOM order unchanged.
  - The check's adjacent swaps and its last-place change are dropped.
- Public result: 0.477, submission 57722897. It was read 28 Oct 08:48 UTC per older copies of the notebook text and 29 Oct 06:05 UTC per the current one.
- Source: [busyaprime notebook (CLI pull 09:29 UTC)](https://www.kaggle.com/code/busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way); older read-time text in the [youyouwou v120rel150 copy](https://www.kaggle.com/code/youyouwou/casmi26-v120rel150)

**busyaprime's 13 hidden-test submissions on this pipeline, as reported in its table:**

| Run | Change | Public LB |
|---|---|---:|
| e1 | 0.75 order + fragment check run on the 0.75 order (plain stack) | 0.472 |
| e2 | e1 + provenance reranker | 0.472 |
| e3 | Ahmed Berat Özer's long-trained neural model + check | 0.453 |
| e4 | long model, no check | 0.461 |
| e5 | long model + check + provenance | 0.453 |
| e6 | NX isomer reranker at weight 2 | 0.414 |
| **m1** | **merge (the 0.477 recipe)** | **0.477** |
| m2 | library gate 0.9 | 0.477 |
| m4 | from 2 spectra | 0.477 |
| m6 | old-config margin 0.015 | 0.477 |
| m5 | vote step 0.015 | 0.473 |
| m7 | new-config margin 0.08 | 0.473 |
| n2 | NX on the V2 order, leader moves merged | 0.469 |

busyaprime's own conclusion: rank 1 is where this lineage gains and loses. — [busyaprime notebook](https://www.kaggle.com/code/busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way)

**The fragment-check rank-1 rule (parallax `_post` source, read as a literal):**
- The leader's library_max must be < 0.87, and the molecule needs ≥ 3 spectra.
- The contender must be a same-formula candidate in ranks 2–6 with frag_new ≥ 0.27.
- Fragment margins: ≥ 0.095 (new config) and ≥ 0.028 (old config).
- Energy votes: ≥ 0.70 with step 0.025.
- Neural margin ≥ 0.23 SD, plus cos and fp gates and support counts.
- The MetFrag-lite scorer uses ≤ 2 bond cleavages, tol 0.005 Da and H shifts −2..+3.
- Source: [busyaprime notebook](https://www.kaggle.com/code/busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way) (`_post`, `_physical` literals); diff tool output in the scratchpad.

**Parallax's current version:**
- It equals the busyaprime m1 merge (acknowledged in its header) plus an extra "physical disagreement rescue" for lists where the merge discarded a physical rank-1 change.
- That rescue requires all of: a same-formula contender, leader library_max < 0.955, a neural margin ≥ 0.04 SD, ≥ 3 acquisition buckets, consistent ion and neutral-loss margins, and support from at least one source (engine 2, PubChem or main rank ≤ 15).
- Team best 0.477; last submission 28 Oct 14:56.
- lichardliu007 004-v2 is this notebook without the rescue cell. n10705013's repro is byte-identical.
- Source: [romantamrazov/casmi-2026-spectral-parallax](https://www.kaggle.com/code/romantamrazov/casmi-2026-spectral-parallax) diffed against the 27 Oct pull in `tmp\pub_1028\`

**Variants on the 0.477 base. None lifted its author's team best above 0.477.**
- **kunaldesale2408 MID, "LB 0.477+ … Version 23"**:
  - It loosens the leader rule: ≥ 2 spectra, ranks 2–8, frag ≥ 0.25, margins 0.085/0.020, votes ≥ 0.65 with step 0.020, neural margin ≥ 0.18.
  - The merge becomes [P0] + the CUSTOM order, with no leader-equality or candidate-set guard.
  - It adds InChIKey14 dedup.
  - The title's "0.477+" is not supported: team best 0.477.
  - Source: [kunaldesale2408/enveda-casmi-2026-mid](https://www.kaggle.com/code/kunaldesale2408/enveda-casmi-2026-mid)
- **youyouwou v120rel150**: k14 dedup, plus `IS_RERUN=True` forced. The code comment says the guarded form produced two 0.000 scores (refs 57717341 / 57719455). Team 0.477. — [youyouwou/casmi26-v120rel150](https://www.kaggle.com/code/youyouwou/casmi26-v120rel150)
- **youyouwou v125**: the embedded pipeline differs only in `LIB_TAU 0.9 → 1.1`, which opens the PubChem gate. Score-order position 22 (the 0.477 group). — [youyouwou v125](https://www.kaggle.com/code/youyouwou/casmi26-v125kozybal-libtau-1-1-open-pubchem-gate)
- **theomainetucker "Flagship Hybrid SOTA v5"**:
  - LIB_TAU 1.10, S_TAU 6.0 → 5.5.
  - Outsiders 40 per molecule, 160 checks.
  - A new "SpecBridge-FLARE" late-interaction rescorer (`theomainetucker/casmi26-flare-model`).
  - CUSTOM 0.80, plus k14 dedup.
  - Team best 0.472 (8 submissions, last 29 Oct 20:03), so the title "SOTA" overclaims.
  - Source: [theomainetucker/casmi-2026-flagship-hybrid-sota](https://www.kaggle.com/code/theomainetucker/casmi-2026-flagship-hybrid-sota)
- **cngnguynhuuz fork-c3g2 / c3r5 / c3r1**: a "Class-3 channel".
  - The engine generates analogues (gen_n_analog 20, cap 150), ranks them by parent rank and inserts one at rank `_POS` = 2 / 5 / 1. c3g2 adds a same-formula gate.
  - The notebook claims rig numbers: recall 0.776, top-1 0.172 by parent rank vs 0.043 by fragment features.
  - Score-order positions: c3r5 is 17 (the 0.477 group), c3g2 is 62 (about the 0.472 group), c3r1 is not in the top 300. Team best 0.477.
  - Source: [cngnguynhuuz/casmi26-fork-c3g2](https://www.kaggle.com/code/cngnguynhuuz/casmi26-fork-c3g2); [c3r5](https://www.kaggle.com/code/cngnguynhuuz/casmi26-fork-c3r5); [c3r1](https://www.kaggle.com/code/cngnguynhuuz/casmi26-fork-c3r1)
- **alaricer "frag tuned"**: fragment tolerance 0.005 → 0.003 Da, H shifts −2..+2, outsiders 35 per molecule and 120 checks. Team 0.477. — [alaricer/lb-0-477-frag-tuned-tol-003-h-2-2](https://www.kaggle.com/code/alaricer/lb-0-477-frag-tuned-tol-003-h-2-2)
- **guhongbin sweep v537–v544**:
  - Knobs: w_mid 0.625 / 0.50 / 0.75 / 0.875 / 1.00, nomerge, and no tail (`allow_tail=False`).
  - Positions 18, 23, 25, 26 sit in the 0.477 group. nomerge is at 48.
  - Team 0.477.
  - Source: [guhongbin v544](https://www.kaggle.com/code/guhongbin/casmi26-v544-frag-notail); [score order](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/work/score_order.txt)
- **adityaraj0612 pub477-fork-soup**:
  - The embedded pipeline's engine-2 FP models are replaced by `cosmorin/casmi26-fp-models-v2-soup`, an average of 5 fine-tunes on the 250 NP standards.
  - Score-order position 173, below the 0.466 group. Team 0.477 comes from its plain m1 fork.
  - Source: [adityaraj0612/casmi26-pub477-fork-soup](https://www.kaggle.com/code/adityaraj0612/casmi26-pub477-fork-soup)
- **rajrajak99 30 Oct "physics" v1500–v1540** (busyaprime base + k14 dedup, tail off):
  - Score-order positions 104–156, at or below the 0.466 group.
  - The title "Sovereign Grandmaster 518" is not a score: team best 0.477.
  - Source: [rajrajak99 v1540](https://www.kaggle.com/code/rajrajak99/casmi26-apex-v1540-sovereign-grandmaster-518)
- **romanrozen "From Peaks to Structures" v2 (27 Oct 18:59)**:
  - Settings: `VARIANT='V4'` (w_mid 1.0) and `OVERLAYS=('rr3','physical','recovery')`.
  - rr3 is heliosli's overlay; it needs a private dataset, and the metadata has one private slot. Its header says `RR3_ALPHA = 2.0`, "the public probe that scored above 0.47".
  - Team best 0.472, last submission 27 Oct 20:20.
  - Source: [romanrozen/0-468-casmi-from-peaks-to-structures](https://www.kaggle.com/code/romanrozen/0-468-casmi-from-peaks-to-structures)

**heliosli's notebook:**
- The 28 Oct 09:50 version swaps overlay v3 (rr3) for **overlay v4 (rr4)**.
  - The rr4 reranker reads each query through dmitriigluzdov's five fold-safe FPNets (SHA-checked) and averages the five views.
  - Same FREEZE rule; lib_tau 0.9; budget 2,400 → 3,000 s.
  - Base `VARIANT='V2'`.
  - The metadata now lists two private (blank) dataset slots.
  - Source: [heliosli/happy-to-make-the-dataset-public-if-it-helps](https://www.kaggle.com/code/heliosli/happy-to-make-the-dataset-public-if-it-helps), diffed against the 27 Oct pull
- Displayed score:
  - busyaprime's field record (28 Oct 07:48 UTC) lists it at 0.475, the top displayed public score then.
  - alexchilton's table reads "page 0.478". The same notebook run verbatim on alexchilton's account scored 0.468, because the private overlay pack is not attached.
  - Team best 0.486.
  - Source: [busyaprime notebook](https://www.kaggle.com/code/busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way); [alexchilton notebook](https://www.kaggle.com/code/alexchilton/casmi26-lb-0-477-0-472-weights-fragment-check)

**alexchilton's single-knob board readings (from its notebook):**

| Change | Public LB |
|---|---:|
| romanrozen V2 verbatim | 0.468 |
| w_mid 0.75 | 0.472 |
| w_mid 1.00 | 0.470 |
| V3 tail rescue | 0.468 |
| RRF_OFFSET 3 → 1 on rank 1 | 0.466 |
| GL_LAM 1.0 → 1.5 | 0.447 |
| 7 own-FPNet swaps | 0.418–0.443 (all lost) |
| m1 with w_top 0.15 | 0.477 |
| m1 with w_mid 0.875 | 0.473 |
| m1 with rescue 3 | 0.471 |
| Parallax V2 → CUSTOM 0.75 | 0.472 |

Offline (panel MRR) readings from the same notebook:
- test-set network propagation: −0.0033;
- FIORA-OS negative-mode blend at weight 0.25: −0.0139.

Source: [alexchilton/casmi26-lb-0-477-0-472-weights-fragment-check](https://www.kaggle.com/code/alexchilton/casmi26-lb-0-477-0-472-weights-fragment-check)

**Other notebooks:**
- **dmitriigluzdov data notebook**: version 29 swaps in its own `spec2mol_r` model "trained with the recipe of" sanpier's, with leader-safe fusion at w_top 0.25 / w_mid 0.75. Its version table shows version 27 (own model, same fusion) at **0.459**, against 0.465 without the model, and version 29 unscored. — [dmitriigluzdov/casmi-26-the-data-behind-spectra-to-structures](https://www.kaggle.com/code/dmitriigluzdov/casmi-26-the-data-behind-spectra-to-structures)
- **mononom "explained for humans"** has a verified-lineage table: 0.451 → 0.455 PubChemLite → 0.463 N1 challenger → 0.465 promotion fix → 0.466 sanpier neural → 0.468 V2 → 0.472 w_mid 0.75 → 0.477 busyaprime. It also states: "The leaderboard itself goes higher, to about 0.52; those teams have not published their code." — [mononom/casmi26-explained-for-humans](https://www.kaggle.com/code/mononom/casmi26-explained-for-humans)

### Inferences
- The public frontier gained one real-looking step (+0.005 over 0.472, about one net rank-2→1 move) that changes **rank 1** via a gated, untrained same-formula fragment check. Ranks 2–25 are already saturated: the w_mid sweeps from 0.50 to 1.00 sit in 0.468–0.473.
- The step comes from the interaction of the two changes. busyaprime gives a mechanism: the leader rule's contender window (ranks 2–6) changes with the order it is handed. busyaprime itself says that no single submission isolates this.
- Every variant tried on top of 0.477 stayed at or below 0.477 at team-best level:
  - loosening the rule (twice −0.004);
  - k14 dedup;
  - LIB_TAU 1.1;
  - FLARE (0.472);
  - class-3 inserts;
  - FP soup;
  - tolerance tweaks.
- Our own F10 found 0 duplicate InChIKey14 slots, so dedup is a no-op for our lineage as well.
- For our lineage, the transferable public lever is the exact busyaprime merge on the sanpier-model V2/0.75 orders. Our base is c064b r3 / c078b-a, not the frozen 0.465, so the contender windows will differ. busyaprime's own account says the effect depends on the order the rule is handed, so a port may not reproduce +0.005.

### Gaps
- Per-version public scores of individual notebooks cannot be read through the CLI. Notebook scores are inferred from order plus team bests and plus scores quoted inside notebooks, which are other teams' claims.
- Not pulled this session (title-level only):
  - rajrajak99 v1300–v1440;
  - younggraham lb472-t000 / t050 / r3 / m070 / m080;
  - zhangyiji c-v22 series;
  - shawncsx v57–v59;
  - hdhsjdjd tail-rescue audit;
  - eeshanvaghjiani2004 pub477-nx (not in the top 300 by score);
  - ndaedzomukhuba alex0477;
  - rogersjohnson busyaprime-wmid1p0.
- Whether parallax's "disagreement rescue" version itself scored 0.477, or lower, is unknown.

## External assets attached by top notebooks: slugs, licences, training-data provenance, public training code

### Takeaway
The 0.477 lineage attaches only public datasets whose model training code is public: sanpier's neural model kit, gluzdov's fold-safe FPNets and the v4g bundle. Under the host rule (weights need public training code plus permitted data), these look usable.

The above-0.477 public signal does not meet that rule:
- heliosli's rr3/rr4 packs are private;
- theomainetucker's FLARE checkpoint ships with no code or description;
- ahmedberatozer's NX isomer model scored negative in public tests.

### Cited Findings
- **Datasets attached by the 0.477 lineage (24 of the pulled notebooks)**:
  - sanpier/casmi-spectrum-model-v1
  - dmitriigluzdov/casmi26-pubchem-popularity-prior
  - dmitriigluzdov/casmi26-natural-product-panel-benchmark
  - dmitriigluzdov/casmi26-natural-product-knowledge-table
  - dmitriigluzdov/casmi26-fold-safe-fpnet
  - dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets
  - plus sanpier/catalogue-experiment-saner in 22 of them; busyaprime says "this run does not read it"

  No `model_sources` in any pulled notebook. — [meta.txt files](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/work/extract/busyaprime__lb-0-477-two-0-472-fixes-merged-the-right-way/meta.txt); [busyaprime credits](https://www.kaggle.com/code/busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way)
- **sanpier/casmi-spectrum-model-v1**:
  - Licence Apache-2.0.
  - Files include train.py, prepare.py, model.py, features.py, config.json, inference.py, runtime_test.py, sha256.json, training/refit histories, a spectrum split manifest and checkpoints.
  - The description says the earlier prepare.py lacked the `normalized_smiles` alias and that the release "does not guarantee exact training reproducibility".
  - busyaprime lists its training data as the competition data (CC BY-NC 4.0).
  - Source: [dataset metadata + file list (CLI 09:38 UTC)](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/pub_1030/ds_meta/sanpier__casmi-spectrum-model-v1.files.txt); [busyaprime credits table](https://www.kaggle.com/code/busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way)
- **vedrinjeliazkov/casmi26-scorer-retrain-r2-1028 (team IDEA, 0.477)**:
  - It retrains sanpier's kit with a scaffold-disjoint holdout.
  - Its header records run 1 as a "bit-exact reproduction, COMPLETE 2026-10-29", with a diagnostic of 0.4844.
  - It ships rdkit 2026.3.3 wheels as vedrinjeliazkov/casmi26-scorer-wheels-1028 (licence unknown).
  - Source: [vedrinjeliazkov/casmi26-scorer-retrain-r2-1028](https://www.kaggle.com/code/vedrinjeliazkov/casmi26-scorer-retrain-r2-1028)
- **dmitriigluzdov/casmi26-fold-safe-fpnet**:
  - Licence "other".
  - Five FPNets, each trained without one identity fold and without the 250 panel natural products.
  - Ships train_fivefold.py, train_fpnet.py, make_split.py and logs.
  - Reported top-1: 68 % on never-seen folds vs 97 % on seen molecules; 33 % on never-seen natural products.
  - Source: [metadata](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/pub_1030/ds_meta/dmitriigluzdov__casmi26-fold-safe-fpnet/dataset-metadata.json)
- **dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets**:
  - Licence CC BY-NC-SA 4.0.
  - Unchanged copies of public FPNet, LightGBM, ICEBERG/GLACIER (Coley ms-pred), DreaMS and candidate sets, each with its source licence, plus "one spectrum–structure model of our own".
  - Source: [metadata](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/pub_1030/ds_meta/dmitriigluzdov__casmi26-attributed-v4g-reproduction-assets/dataset-metadata.json)
- **ahmedberatozer/casmi26-spectrum-model-long**:
  - Licence "other".
  - Byte-identical copy of sanpier's code with longer training (40 × 2,000 steps); the training cache is the public notebook ahmedberatozer/casmi26-neural-long-prep.
  - busyaprime measured −0.019 on the board (e1 0.472 → e3 0.453).
  - Source: [metadata](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/pub_1030/ds_meta/ahmedberatozer__casmi26-spectrum-model-long/dataset-metadata.json); [busyaprime](https://www.kaggle.com/code/busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way)
- **ahmedberatozer/casmi26-nx-model** ("CASMI26 NX isomer model"):
  - 469.7 MB, updated 25 Oct 20:59, 488 downloads.
  - Metadata and licence were not fetched.
  - Board readings from busyaprime: −0.058 (e6, weight 2) and −0.008 (n2).
  - Source: [user dataset list (CLI 09:39 UTC)](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/pub_1030/ds_meta/user_ahmedberatozer_nx.csv); [busyaprime](https://www.kaggle.com/code/busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way)
- **theomainetucker/casmi26-flare-model**:
  - Licence CC0-1.0, empty description.
  - One file, `flare_v1_rtx5090.pt` (20.6 MB, 29 Oct 17:54).
  - The embedded `flare_scorer.py` is inference-only; no training code or data provenance appears in the dataset or the notebook.
  - Source: [file list](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/pub_1030/ds_meta/theomainetucker__casmi26-flare-model.files.txt); [notebook](https://www.kaggle.com/code/theomainetucker/casmi-2026-flagship-hybrid-sota)
- **cosmorin/casmi26-fp-models-v2-soup**:
  - Licence unknown.
  - Contains goooman's FP soup (Apache-2.0): "weight average of 5 cross-fitted fine-tunes of the public prvsiyan FPNet on the 250 Enveda NP standards", plus prvsiyan's merged FP model.
  - Source: [metadata](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/pub_1030/ds_meta/cosmorin__casmi26-fp-models-v2-soup/dataset-metadata.json)
- **sanpier/catalogue-experiment-saner**: licence unknown; contains combiner_all.pkl, combiner_no_neural.pkl, learned.py and labelled_candidate_scores.parquet. — [file list](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/pub_1030/ds_meta/sanpier__catalogue-experiment-saner.files.txt)
- **heliosli**:
  - The CLI dataset list for user heliosli shows only RSNA and QCC datasets, no CASMI dataset.
  - The notebook's metadata has two blank (private) dataset slots, and romanrozen's notebook has one.
  - Source: [user_heliosli.csv (CLI 09:39 UTC)](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/pub_1030/ds_meta/user_heliosli.csv); [heliosli meta](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/work/extract/heliosli__happy-to-make-the-dataset-public-if-it-helps/meta.txt)
- **Host rulings as quoted in the repo:**
  - 742265: pretrained weights need the original training code and access to permitted training data.
  - 744470: NIST use or training is disqualifying.
  - 751373 (22 Oct): public-library-trained models with public code are allowed (MS2DeepScore, FIORA-OS); SIRIUS/CSI:FingerID are not; intermediate-file code must be public.
  - 752297: networking legality is unanswered.
  - Source: [COMPLIANCE_AUDIT_2026-10-18.md](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/COMPLIANCE_AUDIT_2026-10-18.md); [HANDOFF.md](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/HANDOFF.md)

### Inferences
- These assets appear to pass the training-code test, because training scripts ship with each:
  - sanpier model v1;
  - the long-schedule copy;
  - gluzdov's fold-safe FPNets.

  The repo's earlier note that the "sanpier model licence field is still 'unknown'" is outdated: the dataset now says Apache-2.0.
- These assets fail the test as published:
  - heliosli rr3/rr4: private;
  - FLARE: weights only.
- The NX model's metadata was not checked.
- The FP soup is fine-tuned on the 250 Enveda NP standards, which our NPX harness also uses for evaluation. It should not enter our evaluation without an exclusion check.

### Gaps
- Not fetched:
  - the NX model's licence, training code and training data;
  - the v4g bundle's per-folder provenance (only the top-level description was read);
  - goooman's original soup dataset.
- The host-ruling texts were not re-read. They are not reachable by CLI, and only the repo's quotes were used.

## Notebooks that reveal how top pipelines work (isomer rerankers, LambdaRank on fragment features, engine fusion) and the gains they report

### Takeaway
Public evidence says the remaining errors are same-formula isomer choices at rank 1. The evidence on isomer rerankers splits as follows:
- **Untrained** fragment explanation helps only when tightly gated and merged as rank-1 moves: +0.005 (0.472 → 0.477).
- **Learned** isomer rerankers are mixed:
  - heliosli's private GNN plus transformer (FREEZE): page 0.475 → 0.478, team 0.486;
  - ahmedberatozer's public NX model: −0.008 to −0.058;
  - romanrozen's stack: ≤ 0.472.
- Own replacement neural scorers or FPNets trained on competition data lost on the board in three independent attempts:
  - gluzdov: 0.459 vs 0.465;
  - Ahmed's long model: −0.019;
  - alexchilton's 7 FPNet swaps: 0.418–0.443.

### Cited Findings
- **heliosli overlay (rr3/rr4)**:
  - "peaks matched to each candidate's 1-2-cut fragments, graph network + transformer".
  - Training-set structures score "about 0.34 SD below" the others, so FREEZE keeps training-set candidates in their slots and reorders the rest by z(−log rank) + alpha·z(reranker).
  - Lists with lib_max ≥ 0.9 are skipped.
  - A self-test needs correlation ≥ 0.999.
  - The v4 reranker uses five fold-safe FPNet views and was "trained on queries routed to the one encoder that never saw their structure".
  - Source: [heliosli notebook code](https://www.kaggle.com/code/heliosli/happy-to-make-the-dataset-public-if-it-helps)
  - Reported scores: page 0.475 (busyaprime, 28 Oct 07:48 UTC) and "page 0.478" (alexchilton); team best 0.486. — [busyaprime](https://www.kaggle.com/code/busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way); [alexchilton](https://www.kaggle.com/code/alexchilton/casmi26-lb-0-477-0-472-weights-fragment-check); [LB CSV](file:///C:/Users/Rafi/AppData/Local/Temp/claude/C--Users-Rafi-Desktop-ENVEDA-CASMI/796725aa-52a5-40d4-88f2-ee5e4725ef35/scratchpad/pub_1030/lb_csv/enveda-CASMI26-molecule-id-mass-spectra-publicleaderboard-2026-10-30T09_23_02.csv)
- **romanrozen stack**: V4 + rr3 (alpha 2) + parallax physical consensus + tail recovery. Its markdown claims each overlay was "above 0.47 on its own". Team best is only 0.472. — [romanrozen notebook](https://www.kaggle.com/code/romanrozen/0-468-casmi-from-peaks-to-structures)
- **Pipeline structure (mononom's walk-through)**:
  - Two engines (FPNet + LightGBM rankers + library match) and a PubChem channel with a popularity prior.
  - A gated PubChem merge.
  - ICEBERG/GLACIER simulators with the N1 challenger.
  - Two-engine RRF fusion.
  - A final MetFrag-lite / GLACIER same-formula re-rank and a rank-2 hedge.
  - The neural, V2 and fragment-check steps are "one stage after it".
  - Reported real effects:
    - N1 challenger: +0.008 on three bases;
    - PubChemLite: +0.004 / +0.008 / +0.004;
    - rank-1 neural weight 0.25 / 0.5 / 1.0 → 0.472 / 0.448 / 0.359 (cngnguynhuuz forks).
  - Source: [mononom/casmi26-explained-for-humans](https://www.kaggle.com/code/mononom/casmi26-explained-for-humans)
- **cngnguynhuuz class-3 rig claim**: top-1 of generated candidates is 0.172 when ranked by parent rank vs 0.043 when ranked by fragment features. The notebook does not explain how the rig was built. — [cngnguynhuuz/casmi26-fork-c3g2](https://www.kaggle.com/code/cngnguynhuuz/casmi26-fork-c3g2)
- **Own-model replacements that lost on the board**:
  - dmitriigluzdov version 27, own spectrum–structure model + w_mid 0.75: 0.459 vs 0.465.
  - Ahmed's long-trained sanpier model: 0.453 vs 0.472. Its offline diagnostic, "MRR 0.484 to 0.718 on sanpier's random holdout", did not carry over.
  - alexchilton's 7 retrained FPNets: 0.418–0.443, despite "+26.5 % better Tanimoto" offline.
  - Source: [gluzdov](https://www.kaggle.com/code/dmitriigluzdov/casmi-26-the-data-behind-spectra-to-structures); [busyaprime](https://www.kaggle.com/code/busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way); [alexchilton](https://www.kaggle.com/code/alexchilton/casmi26-lb-0-477-0-472-weights-fragment-check)
- **Discussion threads, as quoted in the repo** (not re-read):
  - 743254: database-route errors are about 98 % same-formula isomers; the standard error of a difference is about 0.016.
  - 745468: the formula is right more than 95 % of the time.
  - 741597 (cited by mononom): leaderboard probing puts class 1 near 16 %.
  - Source: [ROOT_CAUSE_2026-10-28.md](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/ROOT_CAUSE_2026-10-28.md); [GOLD_PLAN_2026-10-24.md](file:///C:/Users/Rafi/Desktop/ENVEDA-CASMI/reports/GOLD_PLAN_2026-10-24.md); [mononom](https://www.kaggle.com/code/mononom/casmi26-explained-for-humans)

### Inferences
- The one public learned isomer reranker with a positive page score (heliosli, about +0.003 over 0.475 when v4 replaced alpha-2 v3) has these properties:
  - it is leader-aware (it skips lib ≥ 0.9 lists);
  - it is training-set-aware (FREEZE);
  - it uses fold-safe encoders.

  Public learned rerankers without these properties lost (NX −0.058 at weight 2). This supports the FREEZE and fold-safe design of our expA181 plan (AMEND-1). It does not quantify the gain: heliosli's 0.486 team best is not attributable to the public notebook.
- Fragment evidence pays only as a **gated rank-1 swap among same-formula contenders in ranks 2–6**. Every loosening of the gates lost about 0.004 (m5, m7). Swaps, tail edits and w_mid changes add nothing.

### Gaps
- No public notebook shows LambdaRank on fragment features with a board score this week. cngnguynhuuz's earlier LightGBM version (28 Oct, 0.472) was not re-pulled.
- The training code and data of heliosli's rr4, and its per-version scores, are not public.

## Red flags: notebooks that exploit hidden-test IDs or leaks (noted only)

### Takeaway
None of the 33 notebooks pulled this session exploits hidden-test IDs or answer leaks; neither do the 6 earlier pulls re-read for diffs. Two items are worth knowing as notes, not as levers.

### Cited Findings
- **youyouwou's forced `IS_RERUN=True`**: the code comment says the scoring rerun's `test.parquet` "carries the same 400 spectrum_ids as the visible file". An ID-hash rerun guard therefore fell through to a 12-molecule smoke artefact, and two submissions (57717341, 57719455) "scored 0.000 that way". This is a reliability note about rerun detection, not an exploit. — [youyouwou/casmi26-v120rel150](https://www.kaggle.com/code/youyouwou/casmi26-v120rel150)
- **tusharkumar2304 "hard400"**: a diagnostic built on a disjoint evaluation competition directory made from train.parquet (`runtime_fixture.prepare`). It states "No competition submission". — [tusharkumar2304/public-0477-hard400-1500-spectra](https://www.kaggle.com/code/tusharkumar2304/public-0477-hard400-1500-spectra)
- **mononom cites "leaderboard probing" (discussion 741597)** for a class-1 share near 16 %. This is inference from public scores of library-only notebooks, not hidden-ID use. — [mononom](https://www.kaggle.com/code/mononom/casmi26-explained-for-humans)
- **Unrelated to leaks**: deadsignalslab regenerates prvsiyan's COCONUT bank byte-for-byte from the COCONUT CSV (CC0) with pip-downloaded RDKit. This is a provenance check (team 0.468). — [deadsignalslab/casmi26-coconut-bank-regeneration](https://www.kaggle.com/code/deadsignalslab/casmi26-coconut-bank-regeneration)

### Inferences
- If youyouwou's statement is right, our kernels' rerun detection should not rely on test-ID hashes. That matters for smoke and commit logic only.

### Gaps
- The check is not exhaustive. Only 33 of about 1,009 public notebooks were pulled this session (the 1,009 count is busyaprime's, 29 Oct 06:00 UTC), and discussion threads cannot be reached by CLI.
