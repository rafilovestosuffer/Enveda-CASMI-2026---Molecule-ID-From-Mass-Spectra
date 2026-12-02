# Enveda CASMI 2026: lead analyst verdict for the last 12 days (written 2 Dec 2026 21:45 UTC)

Scope: read-only synthesis of four checked work streams (top teams, forum, private shake-up model, public resources). Nothing was submitted, pushed, queued or edited.

At the time of writing:
- `reports/val/read_1203.json` does not exist yet (checked 21:42 UTC), so the 3 Dec queue (child-144, P153B, child-153) is still unread.
- The binding rule is D-2026-12-02-04: offline panels may only veto; a public |d| < 0.008 carries no information; a lever that can change rank 1 needs d >= +0.016. (DECISION_LOG.md, worktree, line 11.)

## Bottom line

Gold is out of reach and stays closed. Gold needs about +0.012 private over the 0.514 block, roughly 3.3 extra rank-1 molecules out of 273, and no candidate has evidence for that (wf3/run10000.out; D-2026-12-02-07).

The realistic outcome is a coin flip for bronze or silver. In the model, child-153 + child-113 has P(bronze or better) of about 0.52 (wf3/shakeup_results_10000.json). That figure is low confidence: it rests on assumed parameters.

The useful work left is not score. It is making sure both final picks stay **eligible** and are **selected by hand**.

## 1. Final picks

**Apply D-2026-12-02-05 and D-2026-12-02-06 exactly as written. Do not change them before the 3 Dec reading.**

Pick A depends on the 3 Dec reading:

| 3 Dec reading (official CLI, about 08:00-10:00 UTC) | Pick A |
|---|---|
| P153B < 0.508 | child-146 |
| P153B >= 0.508 and c153 >= P153B - 0.008 | **child-153** (expected branch) |
| P153B >= 0.508 and c153 < P153B - 0.008 | child-146 |

**Pick B = child-113** (0.507; attaches no x1full, vt0, vtlp, vtpid or scorer-v2; D-06).

Notes:
- **child-144 is not a decision input** (D-05(4)). Its reading counts only if c144 - block >= +0.008.
- **P153B is never a final pick** (D-05). The shake-up model ranks P153B + c144 as the best pair, but that ranking comes from an assumed per-molecule disagreement (s_c113 = 0.10). The model does not measure it (wf3/shakeup.py). It does not override D-05.
- **Fallback branch, if reached:** keep child-146. The model's mild preference for c144 over c146 (about 0.0035 private, under one private molecule) rests only on the assumed promotion mechanism. It is conditioned on one no-information reading (c146 -0.002, reports/val/read_1202.json) and ignores four other g2m readings (+0.002, +0.004, +0.001, 0.000; STATE_AUDIT problem 5). That is not enough to reverse a pre-registered rule.
- Both picks differ from byte-equal public files: child-153 adds g2m to exp375, and child-113 is off-block. This satisfies the block-tie rule (memory enveda-block-tie.md).
- **Final check, 13 Dec:** re-run `python -I shakeup.py 10000` on the 13 Dec board, with the N=267 variant fixed to plant round(0.007*N) g2m hits and the ABC conditioned on all five g2m readings. Use it only to confirm. It cannot change a pick, because a change would need a new D-entry backed by a public reading of at least 0.008.

Spend no slots on 0.516-0.518 forks, analog rankers (ozertuu / vasg69 / v66ag: no training code, DQ risk under 753662), yjsshisfsf RRC weights (no code), srinath / harrystalin scorer members (D-2026-11-08-00 and D-2026-11-30-09: negative family), or new COCONUT / LOTUS / MULTIPLEX pools (already covered; FRONTIER_PLAN lines 30, 76, 107; D-2026-11-30-08). Unused slots stay empty.

## 2. New builds: no submit slots. One eligibility run with zero slots

**Score builds: none.** No candidate layer passes D-04 (D-2026-12-02-07; FRONTIER_PLAN_2026-12-02.md). Reserve R1 stays conditional, as logged: only if dennis6886's team reaches >= 0.525 from a submission after 2 Dec 15:38 UTC.

**Eligibility run: x1own K1 + K2, run now as pre-registered in D-2026-11-29-02, as evidence only.**

What changed since D-06 declined K2 (log this as the reason for the reversal):
- `ishankarnick/casmi26-vt-training-code` (MIT, 30 files, created 1 Dec 14:20 UTC; `kaggle datasets files ishankarnick/casmi26-vt-training-code`, wf3/meta/files.txt) now gives vtlp public generating code.
- vt0 is already covered by our regeneration (47,702,392 / 47,702,392 rows; HANDOFF line 779, EXP/EXP002/vtregen).
- vtpid is covered too (D-2026-11-30-04: 99.9993 %).
- scorer-v2 is covered by our expA191 retrain (D-2026-11-13-02, D-2026-11-28-06).
- **x1full is now the only input of the likely Pick A (child-153 / exp375 lineage) with neither public nor own generating code.** Its training notebook bgunshui/casmi26-scorer-train-public returns 403 (`kaggle kernels pull ... -m`, re-checked 2 Dec).

D-06 declined K2 because a Pick B twin would not change Pick B. That reason still holds and is not the purpose here. The purpose is **Pick A's own eligibility**: the host requires that weights can be regenerated "within a reasonable delta" (756893, 22 Nov 04:13 UTC; 750330, 22 Nov 02:58 UTC).

The run:
- **Cost:** K1 on CPU; K2 about 1.5 T4-hours on account 1 or 2 (reserved for Enveda). **No submit slot.**
- **Reading, pre-registered and unchanged from D-2026-11-29-02(3):** PASS = final-epoch loss in [1.28, 1.38] (x1full 1.3295) and median per-molecule Spearman of x1own vs x1full >= 0.70 on 1,000 random molecules (kit's 256-candidate sets). FAIL = gap reported as open, no retry.
- **Use if PASS:** a compliance pointer only. Build child-153-x1own (child-153 with x1own in place of x1full) as a pushed commit, **not queued**. Submit it only if the host rules against x1full before 14 Dec. In that case it replaces child-153 as Pick A, provided its public reading is within -0.008 of child-153. Within that band it is accepted as a reasonable-delta reproduction and chosen by composition under rule (e).
- **Do not swap x1own or any reproduced vt file into a final pick otherwise.** Own-prior twins were 6 of 6 negative on public (D-06).

## 3. Compliance and eligibility actions

1. **The shared exposure of both picks is the real worst case.** child-113 also mounts `dmitriigluzdov/casmi26-natural-product-knowledge-table` and `casmi26-attributed-v4g-reproduction-assets` (EXP/EXP002/kernels/enveda-exp002-c112-genmf-rank3/kernel-metadata.json; stage 18; rglob of casmi26-v3-models ranker_0.pkl and fpnet_fold0.pt). exp375 mounts the same two (wf3/exp375_inputs.txt). Forum 764288 (2 Dec 20:02 UTC, 0 replies) names both. Our own audit rated them medium: method notes, no build scripts (D-2026-11-13-02).
   - **Action (orchestrator, read-only, this week):** list exactly which files each pick reads from these two datasets. For each file, record whether a public notebook or our code rebuilds it within a reasonable delta. Log the result as a D-entry.
   - Do not build a replacement pick. An ineligible v4g lineage would take out essentially the whole field at 0.5 and above, so our relative rank would mostly survive. That impact is UNVERIFIED.
2. **NIST:** the CLAUDE.md banner of 17 Oct (line 3) and the computed task context both say NIST-trained public weights are allowed. **That is wrong.** Host 750330 (17 Oct 19:42 UTC, pinned) and 744470 (about 29 Sep 23:42 UTC) say NIST and its derived weights disqualify; D-2026-10-18-01(b) records this. The one exception is GNPS-NIST14-MATCHES library rows (763616, 1 Dec 17:56 UTC: allowed, no removal needed). Annotate the banner. Neither final pick may gain a NIST-trained checkpoint.
3. **Resolved:** extlib-gnps-full is cleared (763616). Our rebuild matches 99.42 % (D-2026-11-25-07). child-113's load-time drop of 117 rows is harmless and stays as is.
4. **Still open:** mist_msg_aug.ckpt (762228, unanswered) stays out of every pick. GLACIER and ICEBERG are allowed (761105).
5. **Daily until 14 Dec:** re-read the forum sorted by recent comments, focusing on host replies to 762314, 763617, 764183, 764288 and 750330. Also run `bash scripts/frontier_scan.sh`. A host ruling against x1full triggers the child-153-x1own contingency (section 2). A ruling against the v4g / dmitriigluzdov assets triggers a new D-entry, not an automatic swap.
6. **Selection mechanics:** an ineligible pick does not void the other, and the leaderboard shows only eligible submissions (753502). Auto-fill of the second slot is not guaranteed (749217). **Select both picks by hand.**

## 4. What Rafi must do

1. **Before 14 Dec 23:59 UTC:** select both final submissions by hand on the Kaggle submissions page: Pick A (child-153, or child-146 per the table above) and Pick B = child-113. Never leave slot 2 empty or to auto-fill. Do it by 13 Dec, not in the last hour.
2. **Forum 762314:** post that ishankarnick published MIT generating code for vt0, vtlp and vtpid on 1 Dec (`kaggle.com/datasets/ishankarnick/casmi26-vt-training-code`), and ask the host directly whether x1full, with its training notebook now 403, is eligible if the team supplies a retrain within a reasonable delta. Posting is Rafi's step.
3. **Annotate the CLAUDE.md NIST banner** (line 3) with a note that NIST-trained weights disqualify (750330 / 744470; D-2026-10-18-01b). The orchestrator may do this under the continuity rule if Rafi prefers.
4. **No merger or entry action:** the team is fixed (entry and merger deadline 7 Dec 23:59 UTC; memory enveda-no-merger.md).

## Uncertain points (UNVERIFIED)

- Gold rank 22 vs 23 (10 + 0.2 % of teams); Kaggle's progression page was not checked.
- That the host accepts third-party code (ishankarnick) as the team's reproduction evidence for vtlp.
- Which dataset actually supplies child-113's ranker_0.pkl and fpnet_fold0.pt.
- The size of any eligibility purge; the "~20 %" in 764288 comes from an interested participant at about rank 4081.
- All shake-up probabilities: assumed s, tau_b and copy fraction; the commit-run files cover only about 12 molecules (wf3/pairdiff.json).
