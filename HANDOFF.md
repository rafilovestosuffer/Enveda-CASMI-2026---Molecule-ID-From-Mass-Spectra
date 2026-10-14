# Enveda CASMI 2026 — HANDOFF (read this first)

A later agent should be able to resume from **this file alone**.

**Unpaused:** 24 Sep 2026 (Rafi authorization: download, Enveda-only LB, freeze `--confirm` after real-train sanity checks, kernel push, one gated official-CLI submit).  
**Prior stop:** 17 Sep 2026 ~04:50 UTC+6.  
**Repo:** `C:\Users\Rafi\Desktop\ENVEDA-CASMI` (NOT DATATHON).  
**Plan file (do not edit):** `C:\Users\Rafi\.cursor\plans\enveda_gold_loop_bac681ad.plan.md`  
**Join snapshot:** `reports/join_session.md` (join agent finished; incorporated below).

Do **not** mark the Cursor Goal complete. Gold is not won.

---

## Live 13 Oct ~20:50 Dhaka — Codex: panel PASS, final-ranking bottleneck

- Secondary dbdrop smoke COMPLETE, healthy. All three masks now pass `npx_panel_gate.py --smoke`; fresh CPU replay equals notebook lists. Zero dbdrop pool violations. Kaggle paginated downloads initially omitted helpers; required files are now present. No full run or submission launched.
- All four variants tie in every smoke: lib MRR 1.0000, nospec 0.6833, dbdrop 0.5129 (10 identical query molecules). No efficacy claim.
- New `ranking_bottleneck.py` diagnoses the missing gain: nospec base top1 10/10 becomes final top1 4/10; dbdrop PubChem top1 10/10 becomes final top1 2/10. All truths survive final top25. Read `reports/GM_BOTTLENECK_2026-10-13.md` before spending GPU on depth/weight. Older cache diagnostics corroborate rank losses but have known population/upstream flaws.
- Do NOT respond by turning fusion off or reviving c016 gate: both public failures remain binding. Prioritize source-calibrated final ranking on independent held-out data; do not select thresholds on this smoke. Oracle headroom is not measured deployable gain.
- **Runtime hold:** dbdrop 5527 s (92.1 min), lib 1578 s, nospec 1408 s. Do not scale full NPX runs before profiling/caching preparation or otherwise meeting the iteration contract. Exact slow stage is not yet measured. Eleven bottleneck/panel tests passed. Queue unchanged: c020 only.

## Live 14 Oct ~16:00 Dhaka — Claude Code

- expA60: learned PubChem-list ranker FAILS the pre-set NPX clause (-0.168); no child. PubChem-ordering gains have not registered publicly (c015 flat); stop building PC-order children.
- child-022 commit smoke COMPLETE on rhrh and healthy (E1 12/12, pc lists length 100, 400 valid rows, GATE PASS, 99.75% identical to c020 on the placeholder; deep path 0 candidates there because all 12 are library hits). It ran on the rhrh account, so it CANNOT be submitted from there (submits stay on rafiurrahman01). Rafi quota is exhausted until Sat 17 Oct 00:00 UTC: re-push `EXP/EXP002/kernels/c022_c020_pc100` on rafiurrahman01 after the reset, then submit. Parked line: `reports/submit_queue_hold_c022.txt` (not live).
- child-020 (ref 57170996) still PENDING.

## Live 14 Oct ~13:30 Dhaka — Claude Code

- Leaderboard 14 Oct 07:18 UTC: 3,252 teams; ours 0.439 rank 604; gold (rank 16) **0.453**; top-5% 0.441; top-10% 0.440; 323 teams at 0.440. child-020 (ref 57170996) pending.
- **Submitter root cause found:** Windows task EnvedaDailySubmit had "No Start On Batteries" (power cuts / unplugged laptop) and last result -1073741510 (console closed). Fixed: AllowStartIfOnBattery, StartWhenAvailable, 1 h limit. Verify it fires on the next hour.
- **child-022** = c020 + PubChem depth 100 (ranks 26-100 scored by GLACIER [M+H]+ and E1), NO gate; single change vs c020. Built `EXP/EXP002/kernels/c022_c020_pc100`; commit smoke pushed on **rhrh** (`rhrhrhrhrh/enveda-exp002-c022-c020-pc100`, E1 dataset swapped to rhrh copy; ~25 min GPU of rhrh's ~1.7 h). Not queued: queue only after the log shows `child-019 deep PubChem candidates` > 0 is not possible on the placeholder (library hits), so require E1 12/12, deep path ran without error, K=100 lists, GATE PASS; then decide against c020's public score.
- Rafi GPU quota resets Sat 17 Oct 00:00 UTC.

## Live 14 Oct ~13:00 Dhaka (07:00 UTC) — Claude Code

- **child-020 SUBMITTED 06:44 UTC by hand** (ref 57170996, pending; the hourly submitter had not sent it — check why before relying on it). 4 submissions remain today; none planned.
- NPX full **dbdrop** (rhrh) COMPLETE, healthy, replay all_equal (expA59): c009 0.4232, c015 0.4234, c020 0.4235, c021 0.4206 (1W/7L vs c020). Child-020 is neutral on both NPX masks (lib 0.9624 identical; dbdrop +0.0003). c021 stays held.
- Caution recorded: on NPX dbdrop the PubChem list has the truth at rank 1 for 89% but the final list top-1 is 19.6%. Popularity-friendly mask (documented NPs); public showed PC-promotion hurts (c003 -0.034, c016 -0.024). Do not build a PC-lead child from NPX.
- Compute: Rafi GPU quota exhausted until Sat 17 Oct 00:00 UTC; rhrh ~1.7 h left. No GPU job possible now. Next on reset: full NPX nospec (Rafi), then depth-100 / E1 weight 2 as single changes validated on untouched HOLD-180 shards.

## Live 14 Oct ~04:15 Dhaka (13 Oct 22:15 UTC) — Claude Code

- **Rafi weekly GPU quota EXHAUSTED** (push refused: 30 h reached; the 0.6 h API reading earlier was wrong). Resets Sat 17 Oct 00:00 UTC. rhrh ~6.7 h left.
- NPX full **lib** (rafiurrahman01 v2) COMPLETE: healthy (250/250 base & engine-2, E1 250, 3 short lists), replay all_equal. c009 = c015 = c020 = 0.9624; c021 −1 molecule. expA58.
- NPX full **dbdrop** pushed on rhrh as `rhrhrhrhrh/enveda-exp002-npx-dbdrop` v2 (package tmp/npx_dbdrop_rhrh_full, E1 dataset swapped to rhrh copy). NPX full **nospec** not run (no quota) — push on Rafi after the Saturday reset.
- Queue: child-020 only (14 Oct UTC). The push loop earlier stalled on the quota error; push_when_ready.sh retries only on session-cap, so quota errors loop silently — check `kaggle kernels push` output directly.

## Live 13 Oct ~21:30 Dhaka — Claude Code (NPX panel gate PASS, full runs launched)

- rhrh npx-dbdrop smoke COMPLETE. `npx_panel_gate.py --smoke` on lib/nospec/dbdrop: **integrity_pass True** (`reports/val/npx_panel_integrity.json`): same 1,184-spectrum manifest (sha 3bc3fc55...), dbdrop purge 57,273 train rows + 250 engine-1 pool rows, 0 remaining, no leaks; channels healthy; local replay == kernel lists.
- Smoke MRR (10 molecules, NOT evidence): lib 1.000, nospec 0.683, dbdrop 0.513 (top-1 0.2, hit@25 1.0); c009 = c015 = c020 = c021 on every mask. dbdrop truths come back via PubChem 10/10 (engine-1 generated 4/10): the organizer NP examples are well-documented PubChem compounds, so NPX dbdrop is an easy absence mask, likely easier than the hidden test.
- Smoke runtime ~92 min each (mostly fixed setup): beyond the 30-min loop; NPX is a validation panel, not an iteration loop. Iterate on CPU replays of its dumps instead.
- Full (250) kernels rebuilt and committed; pushing lib, nospec, dbdrop on rafiurrahman01 in sequence (~5 h each, Rafi 27 h left; rhrh ~6.7 h left). Duplicate Rafi dbdrop smoke still running.
- Queue unchanged: child-020 only.

## Live 13 Oct ~20:30 Dhaka — Claude Code (NPX smokes)

- npx-lib and npx-nospec smokes (rafiurrahman01) COMPLETE. Both channel_health healthy: 10/10 molecules, engine-2 10/10, PubChem 10/10, E1 10/10, ICE/GL 7/10 (positive-only coverage), 0 short lists. `npx_equality.py`: **all_equal true** for both (kernel lists == local replay). lib's npx/fwd/*.py were not in the paginated download; copied from nospec (sha256 matches the E1 package's gl_fuse.py).
- rhrh npx-dbdrop smoke RUNNING; watcher downloads it with kg_rhrh.sh and runs `npx_panel_gate.py --smoke` on all three dirs -> reports/val/npx_panel_integrity.json.
- **Duplicate:** an earlier Claude watcher also pushed rafiurrahman01/enveda-exp002-npx-dbdrop (now RUNNING). Not deleted (deletion is Rafi's call); treat it as a replicate smoke, ~1 GPU-h.
- Queue unchanged: child-020 only.

## Live 13 Oct ~19:05 Dhaka — Codex continuation

- User asked to keep working toward gold. Found Claude's committed organizer-NPX kernels and verified 27 existing NPX/replay tests pass. Primary-account lib and nospec smoke jobs are RUNNING; do not duplicate them.
- Pushed **dbdrop smoke v1** to **rhrhrhrhrh/enveda-exp002-npx-dbdrop**, after the primary account refused a third batch GPU session (limit 2). Package `tmp/npx_dbdrop_rhrh` copies the notebook unchanged and attaches the secondary account's E1 dataset copy. Original embedded provenance still names the primary-account build. No submission made; c020 queue unchanged.
- Added `EXP/EXP002/harness/npx_panel_gate.py`: fresh local replay equality, same manifest and label population across masks, channel health and errors, complete engine-2 coverage, no short lists, zero dbdrop leaks. Nine targeted tests pass. Use three `--dir` paths and `--out reports/val/npx_panel_integrity.json`; `--smoke` is mandatory for smoke checks. It never authorizes submission or averages masks.
- Current panel gate FAILS CLOSED because output artifacts are not available yet. This is pending evidence, not a model result. Download lib/nospec with primary CLI, dbdrop with secondary credentials, then run the gate. Never print raw notebook logs or labels to an LLM.
- Do not scale to full runs before smoke parity, health, and ~30-minute iteration feasibility are established. Model exposure remains documented; a healthy NPX score is not independent unseen-structure proof. Frozen SHA256 hashes reconfirmed unchanged.

## Live 13 Oct ~17:40 Dhaka (11:40 UTC) — Claude Code

- E1-lib validation COMPLETE (rhrh), e1.json covers 238 molecules (80 reach the PubChem merge). Production-cell replay, lib class with E1 (`reports/val/production_replay_lib_e1.json`): c009 0.8113; c015 = c020 = c021 = 0.8119, c020 vs c009 +0.0007 [0, +0.0021], 1 win / 0 losses. CI not entirely below 0 -> child-020's CLAUDE.md queue conditions all met (E1 12/12 in commit log, GATE PASS, lib safe).
- **Queued child-020 alone for 14 Oct UTC.** Second slot intentionally unused: c021 is flat vs c020 on every final-list class (nospec +0.0005, dbdrop +0.000004, lib 0.000); the audit forbids a slot on PC-list gains alone.
- c021 commit smoke COMPLETE and healthy (E1 12/12; single-pass fired 0 on the library-hit placeholder). Held.

## Independent Codex audit — 13 Oct ~12:15 Dhaka

Rafi requested a deep project/dataset/research review and concrete action toward gold. Read **`reports/GM_REVIEW_2026-10-13.md`** before new experiments. Goal remains OPEN.

- Fresh official CLI: own **0.439**, rank **469**, field **3,186**, rank-16 gold line **0.451**. Two 13 Oct UTC submits already used. No submit made in this audit; queue unchanged.
- **Validation contract defect:** fold0_np is catalogue-listed HOLD, not organizer NPX. All three cached classes have **0/250** organizer NPX overlap; lib shares only **8** identities with nospec/dbdrop. Lib has zero structures with timsTOF spectra; other masks have one. `reports/val/validation_contract_gm.json` contains aggregate audit. Do not call these paired timsTOF NPX masks.
- **Replay defect:** old `fusion_core` replay misses production promotion, base-ICE-off, fuse80, metric fusion and consensus behavior. Cached upstream settings also differ (PC join 50, PC popularity 0). New `EXP/EXP002/harness/production_replay.py` executes the actual ranking cells, but explicitly remains conditional on those imperfect upstream caches.
- **E1 integration defect:** c020's second PubChem within-formula pass drops E1 from the score and overwrites its isomer ordering. **child-021** skips that pass only with >=2 finite E1 scores; missing E1 keeps parent behavior. 23 tests passed. Built and pushed **v1 commit smoke** as **`rafiurrahman01/enveda-e1-single-pass-diagnostic`** (Kaggle title resolved to this actual slug); still RUNNING at this entry. No queue/submit.
- c021 vs c020 HOLD-180 **PC-list** MRR: +0.02626 [0.01994,0.03314], +0.02870 [0.02171,0.03587] on two 1,200-molecule halves. **Final-list** conditional replay: nospec +0.00052 [−0.00041,+0.00202]; dbdrop +0.000004 [−0.000110,+0.000121]. **HOLD for submission: candidate-list gain mostly disappears downstream.** Lib E1 was still unavailable; lib equality is not evidence of E1 safety. Reports: `pc_singlepass_gm.json`, `production_replay_gm.json` under reports/val.
- c020 commit now COMPLETE: E1 scored 12/12 smoke molecules, ICE/GL runner errors zero, CSV 400 matching unique IDs. `reports/val/enveda-exp002-c020-c015-e1pc`. Still not a public result. Team E1-lib kernel was still RUNNING.
- Prepared **actual organizer NPX manifest**: `reports/val/npx_contract/{query_manifest.parquet,val_labels.csv,audit.json}`, 250 metric identities / 1,184 timsTOF spectra. Verified every stored identity belongs to the fold-safe checkpoint's `np` withheld set. All masks must use this same query manifest. Builder: `EXP/EXP002/harness/build_npx_manifest.py`. End-to-end candidate generation, metric-alias purges and pretrained-model exposure audits remain; no new MRR claimed.
- Next: finish smoke/lib jobs; rebuild validation with production candidate settings and shared final-ranking logic; then decide single-pass E1 / depth. Do not revive c016's gate or use an unweighted three-class mean. Frozen files' SHA256 hashes unchanged. Use `.venv/Scripts/python.exe` (default Python lacks RDKit).

## Live 13 Oct ~11:40 Dhaka (05:40 UTC)

- Public, official CLI: child-015 ref 57124357 **0.439** (flat vs c009). child-016 ref 57124343 **0.415** (Δ −0.024). The learned PubChem-lead gate is a **kill**. It fired on the real test in the direction the nospec harness already warned about.
- `reports/submit_queue.txt` is empty on purpose. child-017/018/019 include that gate; their lines are in `reports/submit_queue_killed_gate.txt`. The c012 knob ladder is in `reports/submit_queue_hold_knobs.txt`. The hourly `scripts/daily_submit.sh` must not submit either file.
- Next submit is **child-020** (`EXP/EXP002/children/child-020`): c015 + E1 weight 1 in the PubChem reorder only, no gate. HOLD-180 cross-formula PubChem-list MRR vs ICE+GL: shards 0–3 **+0.030 [+0.023, +0.038]**; shards 4–7 **+0.045 [+0.037, +0.055]**. Queue only after the commit log prints `child-020 E1 molecules scored` and `submit_gate.py` passes.
- Measured, not in child-020: E1 weight 2 vs 1 on the second half **+0.014 [+0.009, +0.020]**. Depth 100 with ICE only on the top 25, GL+E1 on the rest, weight 1: **+0.017 [+0.010, +0.025]** vs top-25 (1,000 molecules). Rebuild those on child-020 after its public score. Do not stack them into the same submit.
- Best public remains c009 **0.439**. Gold line was 0.450. One public rank-1 is about 0.008.
- CPU replay with the new `e1.json` dumps (`reports/val/replay_c020.json`): nospec child-020 **equals** child-015 (−0.0007 vs parent, CI entirely below 0 but smaller than one public molecule). dbdrop child-020 **+0.015 [+0.007, +0.025]** vs parent, about +0.003 over child-015. lib has no `e1.json` yet (`rhrhrhrhrh/enveda-exp002-val-fold0np-lib-e1` was still RUNNING). Do not queue child-020 until that lib replay is in and its CI is not entirely below 0. The three-class mean still ranks the killed gate first; ignore that mean.
- child-020 v1 is pushed and was RUNNING: `rafiurrahman01/enveda-exp002-c020-c015-e1pc`. Commit smoke only. Not a leaderboard submit.

## Live 13 Oct ~06:40 Dhaka (00:40 UTC)

- Submitted 13 Oct (by hand 00:27 UTC after the 00:04 run lost the network): child-016 (ref 57124343), child-015 (ref 57124357). Pending.
- Superseded by the 11:40 section: do not queue child-017/018. Their commit runs were healthy, and the gate inside them later scored public 0.415.
- Leak-free results: expA54 (clean E1, 2 seeds: 0.79 -> 0.92), expA55 (fwd_hold: ICE+GL+E1 cross +0.171 PC-list MRR; E1 +0.030 over c015 ordering).
- rhrh running: fwd_hold_h180 (replication, shards 4-7), val_fold0np_{nospec_fs,dbdrop,lib}_e1 (NP three classes with e1.json; replay with EXP/EXP002/harness/replay_children.py). TPU dump h180 queued. Agent adding a depth-100 fwd_hold (recall: truth in window 97% vs top-25 70%).
- Quota to Sat 17 Oct: Rafi ~4.9 GPU-h, rhrh ~9.5 after the val runs.
- Scripts hardened: daily_submit skips already-submitted messages and retries the submissions read; queue_after_commit has AFTER=<slug>.

## Live 13 Oct ~01:00 Dhaka (12 Oct ~19:00 UTC) — both team accounts in use

- Team merge confirmed on the official LB (rafiurrahman01,rhrhrhrhrh). CLAUDE.md "Most importantly" (Rafi, 12 Oct): use both accounts' GPUs. rhrh CLI = `scripts/kg_rhrh.sh` (reads the token file on Rafi's Desktop at runtime; never print or copy it).
- Quota (`scripts/gpu_quota.py`, refresh Sat 17 Oct 00:00 UTC): Rafi GPU 21.7 h used of 30; rhrh 2.4 h (E1 runs in progress); TPU ~unused on both.
- rhrh: E1-v2 seed 0 + seed 1 (CLEAN_EVAL: HOLD-180 truths and decoys) RUNNING; CPU dumps pc-dump-h180-{4..7}of40 RUNNING; TPU dump tpu-pc-dump-h180 (all HOLD-180) pushed; private dataset rhrhrhrhrh/enveda-glacier-ft (E1 copy).
- Rafi: c015 + c016 commit runs COMPLETE and healthy (ICE/GL ok, 0 errors; gate led 0/12 on the library-hit placeholder). Both GATE PASS and at the head of reports/submit_queue.txt for the 13 Oct UTC slots. pc-dump-hold{0..3}of40: 3 COMPLETE, rest RUNNING.
- Auto-pushes armed: fwd_hold (Rafi, after hold0-3) and fwd_hold_rhrh (rhrh, after h180 4-7). Then `python EXP/EXP002/harness/fwd_hold_eval.py --dir <output>` decides child-015/016 and E1.

## Live 12 Oct ~22:30 Dhaka (Claude Code session, GM review)

- Public: c009 **0.439**, c008 0.438. Field 3,143; 290-team copy cluster at **0.440** = public silver and bronze line; gold 0.450. Public LB ~130 molecules: knob ladders are ±1 molecule noise.
- Proposal for Rafi: `docs/STRATEGY_v3_proposal.md` (HOLD-180 leak-free validation on the 36,169 enveda-180-only hold structures; gate on expected MRR; unified final ranker). Not locked.
- New: child-015 (c009 + cross-formula PubChem reorder) and child-016 (c015 + learned PubChem-lead gate). Pushed v1 commit runs. `scripts/queue_after_commit.sh` puts them at the FRONT of `reports/submit_queue.txt` only if the run completes with the child marker in the log. Day-5 submits (13 Oct UTC) = c016, c015; the c012 ladder follows later.
- Queue fix: c009/c008 lines (already submitted 12 Oct) removed; backup `reports/submit_queue.txt.bak_2026-10-12`.
- Leak found: ICE/GL are MassSpecGym msg_all (MSG ⊂ train 99.7%), so forward-model gains on np-examples are optimistic; E1's eval used train structures (seen by E1) as decoys. Agent building `EXP/EXP002/kernels/fwd_hold` (HOLD-180 forward scores on PubChem candidates, not pushed) — push after the pc-dump-hold{0..3}of40 CPU shards finish.

## Live 11 Oct ~17:30 Dhaka

- Both isomer-swap smokes COMPLETE and the swap cell ran. c014: `isomer agreement swaps 0 of 400`. c013: `isomer agreement swaps 0`. Zero flips is expected on the visible placeholder (those molecules are library hits, and the swap only runs when lib_max < 0.5).
- Not submitted. Day-4 stays c009 then c008. Next rank-1 submit is c014 if c009 beats 0.433, otherwise c013.

## Live 11 Oct ~17:00 Dhaka

- GPU smokes pushed, not submitted: `enveda-exp002-c014-c009-iso` v1 (child-009 plus the isomer swap as the last cell) and `enveda-exp002-c013-iso-agree` v1 (v18 plus the same swap).
- Day-4 submits stay c009 then c008. After those scores, submit c014 if c009 beats 0.433, otherwise c013. Do not submit either smoke CSV.

## Live 11 Oct ~16:10 Dhaka

- child-013 built, not pushed: v18 plus a same-formula swap only when lib_max < 0.5 and both ICEBERG and GLACIER beat rank 1 by > 0.02. Harness: lib delta 0 (0 flips), dbdrop +0.024 [+0.009, +0.041]. Margin 0 was killed (lib CI entirely below 0).
- Day-4 submits stay c009 then c008. child-013 is the day-5 rank-1 candidate beside the alpha ladder. Do not submit it on 11 Oct (two submits already used).

## Live 11 Oct ~11:00 UTC

- Public: c007 lib-gate 0.433, c006 S1 0.432 (both flat). Gold line 0.448 (rank 16).
- Harness cannot rank engine-level knobs (forked engine-1 models saw ~all train structures). Decide those by one-knob public submits.
- New base: child-009 = nursrijan metric-fusion consensus-backfill (0.435 verbatim) + samanyu fuse 80 + ICE-only. c008 = samanyu verbatim.
- Day 4 (12 Oct): background bcye1m0g7 runs scripts/day_submit.sh with reports/day4_submits.txt (c009, c008).
- Day 5 candidates: child-012 alpha 0.85 / 0.45 on c009 (commit runs pushed). c010 (c009+lib gate), c011 (c009+S1) built and run, low priority.

## Live 10 Oct ~14:45 Dhaka

- Public: v18 0.433 | c001 alpha0 0.374 | c002 E1 0.424 | c003 PubChem join 0.399 | c005 NP bonus 0.430.
- **lib class** (val_fold0np_lib, 241 mols) is the first harness class whose sign matches public (fusion off -0.032 vs public -0.059; NP bonus -0.007 vs -0.003). Primary decision class now.
- **child-007** (ICE/GLACIER re-rank off for library hits, lib_max>=0.95): lib +0.034 [0.018,0.052], nospec -0.001, dbdrop 0. Run clean (kernel c007-libfwd-both-t0p95 v1).
- **child-006** S1 PubChem ranker: v1 hung 4 h (lightgbm/OpenMP in forked workers). v2 = numpy trees, clean (S1 applied 12/12, kernel v2).
- Background bv8uifztn: after 11 Oct 00:00 UTC, gate + submit c007 (v1) then c006 (v2).
- TPU dump (all 54,858 hold structures, S1 retrain without NP-selection bias) queued.

## Live 9 Oct 2026 ~21:30 UTC+6 (Claude Code session)

- **Public scores:**
  - v18 **0.433** (best)
  - child-001 α 0 **0.374**: engine-2 fusion matters; the nospec slice is miscalibrated
  - child-002 E1 fine-tuned GLACIER **0.424**: within noise, E1 on hold
- **Key fact:** all 250 enveda-np-examples structures have reference spectra in other train libraries, so the test likely contains a large lib class.
  - `build_validation_lib` (EXP/EXP002/patches) is the corrected lib holdout. The earlier lib patch asked for two disjoint sets.
- **Built, queued for the 10 Oct 00:00 UTC reset (background jobs in this session):**
  1. `val_fold0np_lib`
  2. `c004_massbank` commit
  3. `c003_pcjoin` commit
  4. `c005_npbonus0p50` commit
- **Next submits:** day 2 = **child-003** (PubChem join) + **child-005** (NP catalogue bonus). child-004 (MassBank) after.
  - Each one: check its commit log, validate the CSV, run `submit_gate.py`, then `kaggle competitions submit -k <kernel> -v <ver> -f submission.csv`.
- **CPU:** `enveda-exp002-pc-dump-s0` / `-s1` (S1 training data, about 11 h). Then `EXP/EXP002/pc_ranker/train_s1.py --groups <dir>`.
- **Harness:**
  - classes nospec / eng2only (`--drop-truth-base`) / dbdrop (`--drop-truth`); tautomer keys cached per dump
  - `scripts/ab_dumps.py` for paired A/B across dumps

## Live 9 Oct 2026 ~05:40 UTC+6

- **Do not push another GPU kernel.** Two batch slots. `val_fold0np_nospec_fs` is the Enveda GPU job (RUNNING, notebook compiles, fold-safe PubChem, ICE preseed). `reteco-v2-rerank` is the other project's slot. `pc-dump-smoke` is CPU.
- **Cursor is already waiting** on `val_fold0np_nospec_fs`. When it finishes, `scripts/pull_val_and_score.py` will replay fusion weights **0.6, 0.4, 0.2, and 0**, then ICE weight 0, into `reports/val/enveda-exp002-val-fold0np-nospec-fs/ladder.json`. That file's `decision` is `submit` only when a built alpha kernel beats alpha 0.6 and the paired CI is entirely above 0; otherwise `hold`. Do not start a second waiter. Do not submit from the `decision.command` until `submit_gate.py` passes, and fill in the pushed version.
- **fwd v1:** ERROR at the unindented `ICE_SCORES = ice_fuse.run_ice` line, after base lists 244/244. Local notebook compiles. Do not repush it ahead of Claude's queue (glacier GPU, then dbdrop).
- **child-001:** `kernels/c001a_alpha0p0` compiles. One change, `ALPHA = 0.0`. Not pushed, not submitted. Submit only after the nospec-fs replay and `submit_gate.py`.
- **CPU:** `glacier-ft-smoke` finished. Same-formula decoy MRR before training: [M+H]+ **0.972** (unchanged after 94 steps, delta **0**), [M-H]- **0.662 → 0.673**, formate **0.354 → 0.406**. Overall **+0.009** (CI −0.001 to +0.021). Every adduct CI includes 0. The full GPU script now trains **30k** [M+H]+, **70k** [M-H]-, and **20k** formate. `reports/val/enveda-exp002-glacier-ft-smoke/eval.json`. `pc-dump-smoke` (40 molecules) is still running. Local `pc_dump.py` now uses `h.loc[shard]`; the running smoke still has the old bool-list index. If it errors there, rebuild from this file before the full shards.
- **Queue, as GPU slots free:** (1) `EXP/EXP002/glacier_ft/kernel_gpu` now trains **30k** [M+H]+, **70k** [M-H]-, **20k** formate (the smoke left [M+H]+ at 0.972 and did not move it). (2) `val_fold0np_dbdrop`. Both compile, internet off, account `rafiurrahman01`. Then CPU shards `pc_ranker/kernel_shard{0,1}` after the smoke passes.
- **Team:** `CLAUDE.md` 9 Oct banner. Nothing on `rhrhrhrhrh` before the official merge.
- **Public:** **0.433**. Gold line was rank 16 at **0.440**. Private score is not out.

## Status 9 Oct 2026 — strategy v2 + folder reorg (Claude Code session)

| item | state |
| --- | --- |
| Strategy | **`docs/STRATEGY.md`** (locked v2; Rafi approved). Decisions in **`DECISION_LOG.md`**, terms in **`GLOSSARY.md`**, EXP002 index in `EXP/EXP002/README.md` |
| Layout | Legacy stack is now in `legacy/` (src modules as the `legacy` package, notebooks, EXP001, kaggle_kernels bundle, legacy scripts and tests). `src/` keeps core `metric.py`, `io_utils.py`, `cv.py`. Fork code is tracked in **`vendor/`** (source of truth; `external/fork_src` is an old copy) |
| Git | Branch **`medal-v2`**, local commits only, never push. pytest **116 passed, 1 pre-existing failure** (`test_real_repo_gate_refuses_without_frozen` assumes no FROZEN; FROZEN exists since 24 Sep) |
| Kernel | `rafiurrahman01/enveda-exp002-val-fold0np-fwd` v1 **ERROR** after base lists (244/244, 0 ranker errors, PubChem join 8197 rows). Cell 9 died with `IndentationError` before ICEBERG: the pushed notebook had `ICE_SCORES = ice_fuse.run_ice(...)` unindented. The local notebook is indented correctly and compiles. Repush is blocked: Kaggle says the account is already at the maximum of 2 batch GPU sessions. Not a leaderboard submit. |
| Own public | Both v18 refs **0.433** (56947135, 56953707): deterministic |
| New facts | `enveda-180` = **1,153,785** timsTOF spectra / **182,941** structures (test instrument), **0/250** overlap with np-examples. Test adducts: [M+H]+ 959, [M-H]- 193, [M+CH2O2-H]- 31, [M+Na]+ 22, other 8 of 1,213. ICE covers only [M+H]+ / [M+Na]+, GLACIER only [M+H]+ → ~19% of test spectra get no forward evidence |
| Leaky | Panel results expA17–A19 use `fpnet-full1` (trained on np-examples). Not usable for keep/kill (D-2026-10-09-02) |
| Next | (1) **fwd v1 will error at cell 19** (dedented ICE line; fixed in repo, D-08). As soon as a GPU batch slot frees (max 2; `reteco-v2-rerank` from another project holds one), push `EXP/EXP002/kernels/val_fold0np_nospec_fs`, then `val_fold0np_dbdrop`. (2) Pull each with `scripts/pull_val_and_score.py --kernel ...`, then replay α ∈ {0, 0.2, 0.4, 0.6} (dbdrop with `--drop-truth`). (3) `EXP/EXP002/children/child-001/build.py <alpha>` (α 0.0 already built at `kernels/c001a_alpha0p0`). Gate it, then submit as calibration pair #1. (4) Fit the class mix from the calibration pairs (D-09). Then S1 + E1 |

---

## Status 8 Oct 2026 — medal plan pivot

Plan file (do not edit): `C:\Users\Rafi\.cursor\plans\enveda_casmi_medal_plan_5432bc3f.plan.md`. Rafi authorization in the `CLAUDE.md` 8 Oct banner.

| item | state |
| --- | --- |
| Field | **2,786** teams (official LB download, 8 Oct evening). Gold = rank **16** at **0.440**. Silver = rank **140** at **0.427**. Bronze = rank **279** at **0.425**. Top **0.481** |
| Us | Public **0.433**, rank **76** (ref **56947135**). Inside the current public silver cutoff. Gold line is **0.440**. Private score is not out. Previous best was 0.057 |
| Public SOTA | ~**0.420** forked lineage. This v18 fork scored **0.433** on the public test |
| Decision | Fork public base (`external/public_nb/`, `NOTICE`), then own levers in `EXP/EXP002/` |
| Eval | NPX 3-mask harness (`scripts/npx_harness.py`) primary; frozen split untouched |
| Submits | ≤ 2 gated / day. Both 8 Oct slots used. **ref 56947135** and **ref 56953707** both scored public **0.433**. Same kernel. Do not pair 0.433 with the fold0 **0.538** |
| Compute | Kaggle free GPU. Quota check 9 Oct 2026 ~03:10 UTC+6: **7.11 h used, 22.89 h remaining, 30 h total**, refresh still **2026-10-10 00:00 UTC**. The raw JSON field `21600s` is not the parsed limit (`total_seconds` is 108000). Pushed `rafiurrahman01/enveda-exp002-val-fold0np-fwd` version 1. Not a leaderboard submit. Val kernel `enveda-exp002-val-fold0np-join50` passed the base lists at ~5311s: **244/244** molecules, **0** ranker errors, PubChem join injected **8197** rows into **165** molecules. ICEBERG and GLACIER then both failed at `pip install` of their wheels (`n_mols_scored` 0). The v18 kernel that did run ICE rewrites the bundled RDKit wheel from `cp312` to `cp313`; this validation notebook has no such rewrite, and the Kaggle image is Python 3.13. `ice_runner.install_site` returns immediately when `site/.ice_site_ok` equals the original wheel-name list. The join0 notebook's preseed installs the cp313 wheel, then writes that exact marker, so the next run will not repeat the failing pip. The same preseed is in `EXP/EXP002/kernels/val_fold0np_fwd`, which repeats the 0.538 setup (join 50, popularity 0.25) with forward models actually installed. Push that one first when the GPU quota returns (10 Oct 2026 00:00 UTC). Not pushed. That run finished: MRR@25 **0.538**, top-1 **0.332**, no forward models. Engine-2 fusion cut stored-key top-1 from **0.689** to **0.328** on this no-reference slice (expA23), and it is worse in every `lib_max` bin. Tautomer-metric replay (expA24): alpha 0.6 is **0.538** (matches the kernel), alpha 0.2 is **0.725**, fusion off is **0.765**. The gain for fusion off is **+0.228** (95% CI **+0.195 to +0.262**). Public ref 56947135 scored **0.433** (rank 76). Leave the first ICE kernel at alpha 0.6 so the ICE delta is not mixed with a fusion change. If ICE does not reverse this, replay fusion off. |

---

## Status 3 Oct 2026 (session resume)

| item | state |
| --- | --- |
| Entered | Yes. Own public **0.057** (ref **56518476**). Gold line was ~**0.367** / rank 13 on the 24 Sep field. |
| Freeze | **Confirmed** on real train. Do not edit `splits/FROZEN`. |
| Best public-GNPS keep | Child-004 MRR@25 **0.263** (not LB). Live isomer index **39,958** / **20,654**. |
| Frozen OOF | Child-005 **0.004** (15k lib). Child-014 lib25k **0.000 KILL**. |
| Uncapped ChEBI path | **Closed:** child-010/011/012 ≈0.206, child-013 formula-top3 **0.154**. Side dump stays in `data/external/chebi_uncapped/`. |
| Bugfix | `find_structure_index_path` now prefers live `data/external/formula_isomers.parquet` and skips `chebi_uncapped/`. |
| Submit | Do **not** burn another submit on the same stack. Fixture still refused. |
| Next | Different lever: public spectral DB scale for the kernel, or ranking-safe NP structures — **not** more raw ChEBI isomers / larger novel-holdout train lib. |
| Goal | **OPEN.** Gold is not won. |

## Status 24 Sep 2026, 15:45 UTC+6 (first cycle, mid-submit)

| item | state |
| --- | --- |
| Entered | Yes (CLI). Field **1387**. Top public **0.417**. Featured gold line rank **13** at **0.367**. We are not ranked yet. |
| Freeze | **Confirmed** on real train. Do not edit `splits/FROZEN`. |
| Best measured keep | Child-004 public-GNPS MRR@25 **0.263** (not LB). |
| Frozen OOF | Child-005 predict ran; score join failed; patched rerun in progress. No `local_mrr25` yet. |
| Submit | Ref **56517901** PENDING is a shape-only kernel (no `src`) and should error. Corrective kernel **v3** `rafiurrahman01/enveda-casmi-baseline` is pushed with `enveda-casmi-src` + public DBs, internet off. Do not submit the fixture CSV. Daily cap still in force. |
| Next research | `reports/cycle2_research.md` — uncapped ChEBI before COCONUT. |
| Goal | **OPEN.** Gold is not won. |

## Status at unpause (24 Sep 2026, start of first cycle)

| item | state |
| --- | --- |
| Goal | **OPEN** — Enveda CASMI 2026 gold via human-steered agent loop |
| Pause | **Lifted** 24 Sep 2026 |
| `userHasEntered` | **True** (CLI confirmed 24 Sep) |
| CLI username | `rafiurrahman01` |
| Leaderboard | Enveda-only CLI used; gold line ~**0.366** / rank **13** at n≈1340 |
| `data/raw/` | **Downloaded.** train 2,539,608×18; test 1,213×12; sample 400 |
| `splits/FROZEN` | **Confirmed** 24 Sep 2026 (real train, InChIKey14, 41,372 holdout keys) |
| Submit | Kernel `rafiurrahman01/enveda-casmi-baseline` v1 submitted; own public **0.000** |
| Best local keep | child-004 public-GNPS OOF **0.263**; frozen real-train OOF child-005 **0.004** |
| Next | Expand licensed structure index (child-004 11% hole); re-OOF before 2nd submit |
| Cursor Goal | Still OPEN. Gold not won |

---

## Goal (still OPEN)

Medal target: **Enveda CASMI 2026** gold.

Gold is a **private rank inside the Kaggle gold cutoff**, not a promise. The field grew past 250 teams (`teamCount=268` on the last `competitions list` snapshot, not a rank). Featured gold is then **top 10 + 0.2%**, not “top 10 while the field is &lt;250”.

Playground ≠ medals. BirdCLEF DQ warning: unattended gold-zone submit loops are out. Agent-gold playbook: **human ideas + frozen CV**; agent implements; `EXP_SUMMARY.md` is memory / guardrail, not an idea source. Do not recommend withdrawing.

---

## Contest facts

- **Slug:** `enveda-CASMI26-molecule-id-mass-spectra`
- **Title:** Enveda CASMI 2026 - Molecule ID From Mass Spectra
- **Type:** Featured, **notebook-only**, awards Points and Medals. Prize **$50,000**
- **Metric:** **MRR@25**. Match = RDKit tautomer canonicalization pinned at **2026.03.3** (PyPI `rdkit==2026.3.3`), then **InChIKey14** (connectivity only; stereo ignored)
- **Submit shape:** `submission.csv` with `molecule_id,smiles`. Up to **25** SMILES, semicolon-separated, best first. One row per test `molecule_id`
- **Runtime:** CPU/GPU **≤ 9 hours**. **Internet off** at inference. Attach spectral DBs / weights / pretrained models as Kaggle datasets
- **External data:** Public external data + pretrained models allowed (licenses still checked; GNPS / MassBank / **NIST bar**)
- **Timeline (UTC):** started 14 Sep 2026; **entry + merger 7 Dec 2026**; **final 14 Dec 2026 23:59 UTC**
- **Daily submit cap:** treated as 5/day in `config.yaml` until confirmed on the Rules page

Rules URL (human only):  
https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/rules

---

## Human vs agent

**Human (Rafi) owns:** contest yes/no, accepting rules, every submit, CV/eval design and freeze (`splits/FROZEN`), the Enveda idea, what to try next, the final two submissions, licenses, notebook provenance.

**Agent owns:** code, refactors, EXP folders, OOF tables, writeup summaries, unattended *baseline sweeps that do not submit*, packaging kernels (internet off), printing a prepare-submit command.

**Agent never**

- Auto-submits (`kaggle competitions submit`) or accepts competition rules
- Changes frozen CV. Missing `splits/FROZEN` → `scripts/submit_gate.py` refuses
- Sends competition **spectra, labels, or raw rows** to Claude / Codex / Gemini / any LLM API (summaries and code only)
- HTML-scrapes kaggle.com (including the leaderboard page)
- Calls **DATATHON** / other contests’ leaderboards unless Rafi authorizes those separately
- Submits `submissions/submission.csv` while it is the synthetic fixture
- Marks the Cursor Goal complete because gold is not won
- Bets on private late, or recommends withdrawing because `EXP_SUMMARY.md` has failures

`scripts/kaggle_ops.py prepare-submit` **prints** the CLI. 24 Sep 2026: after `submit_gate.py` passes, one official-CLI submit (or internet-off kernel push) is authorized for this first cycle.

---

## 17 Sep 2026 leaderboard authorization (Enveda only)

Rafi joined (human claim) and **explicitly allowed** official CLI leaderboard for **this contest only**.

**Use LB for:** CV ↔ own-public calibration, gold-cutoff / field-size math.  
**Do not use LB for:** “we are 2nd by 0.002” ranking games.

Official CLI (Kaggle 2.2.2; this CLI has **no `--unzip` flag**):

```
kaggle competitions leaderboard -c enveda-CASMI26-molecule-id-mass-spectra -s
kaggle competitions leaderboard -c enveda-CASMI26-molecule-id-mass-spectra -v
kaggle competitions leaderboard -c enveda-CASMI26-molecule-id-mass-spectra -d -p reports
```

Repo wrapper (same slug injected; other contests refused):

```
python scripts/kaggle_ops.py leaderboard
python scripts/kaggle_ops.py leaderboard --csv
python scripts/kaggle_ops.py leaderboard --download
```

`--download` writes into `reports/`. Own scores: `python scripts/kaggle_ops.py own-submissions` → `kaggle competitions submissions -c enveda-CASMI26-molecule-id-mass-spectra`.

Policy docs: `reports/leaderboard_policy.md`. 24 Sep 2026: leaderboard commands for this slug are allowed.

DATATHON (`react-2026-datathon` and that repo’s CLAUDE.md) **still forbids** live LB. Do not edit DATATHON.

---

## Join session (17 Sep 2026) — facts to trust

Source: `reports/join_session.md`. Join agent was told to stop before policy writes or CLI. Its **only write** was that snapshot. This HANDOFF persist pass **did** write the leaderboard-allow policy (`CLAUDE.md`, `AGENTS.md`, `JOIN.md`, `reports/leaderboard_policy.md`, `scripts/kaggle_ops.py`) **without running** list / LB / download / freeze / submit.

From the join session:

- No Kaggle/python jobs were started; nothing to kill
- CLI username not queried
- `userHasEntered` **not** re-checked
- Leaderboard / download / freeze / inspect **did not run**
- `data/raw` empty
- Cursor terminals: no `status: running` at that snapshot
- `freeze_cv.py` currently `read_table`s the full train; `src.cv.molecule_table` uses `iterrows`; `_holdout_keys` does per-key `mols.loc` (O(n²)). Fine for the synthetic fixture; likely too slow / too much RAM on ~3 GB train unless freeze loads only id/SMILES/inchikey14 and grouping is vectorized. **Not implemented.** Do not `--confirm` on the fixture

---

## Intended pipeline (human idea)

1. **Formula-from-mass (H01)** — enumerator with **F/Cl/Br** (child-003 keep), not CHNOPS-only
2. **GNPS public library** + precursor m/z (+ adduct) index (`src/library_index.py`)
3. **Modified-cosine / entropy MS2** on the indexed shortlist (`src/spectrum_sim.py`)
4. **CSI:FingerID-lite fill** — indexed MS2 neighbors → consensus Morgan/MACCS → Tanimoto (`src/fingerprint_rank.py`)
5. **ChEBI formula → isomer index** (`src/structure_index.py`, `data/external/formula_isomers.parquet`)
6. **Ranking fusion** (`src/ranking_fusion.py`; deployed weights `spectral=1, formula=3, fingerprint=0.5, precursor_delta=0.1`, identity-first)
7. **Leave-InChIKey14-out public OOF** until real train exists

Cycle (solid + explosive): `docs/Idea_Research/CYCLE.md`. Do not only ensemble variations of the same model.

---

## What exists on disk

```
ENVEDA-CASMI/
  HANDOFF.md              ← this file
  CLAUDE.md / AGENTS.md   ← constitution + pause banner + Enveda LB allow
  JOIN.md / EXP_SUMMARY.md / config.yaml
  README.md / requirements.txt / pytest.ini
  src/                    baseline, formula, spectrum_sim, library_index,
                          fingerprint_rank, structure_index, ranking_fusion,
                          denovo, metric, cv, io_utils, public_library
  scripts/                kaggle_ops, submit_gate, freeze_cv, inspect_schema,
                          score_mrr, fetch_public_library, build_structure_index
  notebooks/              submission_baseline.py (internet-off smoke)
  kaggle_kernels/         train_baseline.py + kernel-metadata.json.example
  EXP/EXP001/             children 001–004 + results + oof_error_buckets.json
  docs/Idea_Research/     CYCLE.md, H01, H02, _TEMPLATE.md
  reports/                join_session, leaderboard_policy, decision_log,
                          rules, metric, dataset_schema, cv_freeze,
                          external_data, oof_error_analysis, prior_art
  splits/cv_v1.json       PROPOSED FREEZE, synthetic fixture, human_audited=false
  splits/FROZEN           MISSING
  data/raw/               empty (.gitkeep only)
  data/external/          public GNPS + ChEBI (gitignored blobs)
  submissions/            FIXTURE submission.csv
  tests/                  fixtures casmi_like / public_library / synthetic_*
  .venv/                  local env (RDKit 2026.3.3)
```

**Public (non-competition) data**

- GNPS parquet ~**4004** spectra / **22,421,087** bytes (`data/external/public_library.parquet`; 13 type=GNPS slices, CC0 default; not ALL_GNPS; not NIST)
- Formula isomers expanded ~**39,958** compounds / **20,654** formulas / **1,250,370** parquet bytes (`formula_isomers.parquet`). ChEBI all-star lite **union** 3-star, CC BY 4.0. Child-003 backup: `formula_isomers.parquet.child003_bak`
- `STRUCTURE_SOURCE.json` matches those counts; all-star parse time-capped 240 s

**Competition files (CLI listing only; not downloaded)**

| name | size (bytes) |
| --- | --- |
| sample_submission.csv | 43,619 |
| test.parquet | 4,848,729 |
| train.parquet | 3,033,286,496 (~3 GB) |

Schema from the official Data page (unverified until download): `reports/dataset_schema.md`. Do not invent column names. Do not dump spectra/SMILES into chat.

---

## Measured results (not LB)

Public GNPS leave-InChIKey14-out, **stratified 400** queries (polarity × mz quartile, seed 17, one spectrum/compound; 4004 spectra / 1463 InChIKey14):

| step | local MRR@25 |
| --- | --- |
| lex fill | **0.049** |
| fusion (child-002) | **0.172** |
| halogen H01 F/Cl/Br (child-003) | **0.241** |
| ChEBI all-star expand (child-004) | **0.263 KEEP** |

Miss analysis (child-002 buckets; see `reports/oof_error_analysis.md`):

- ~**47%** of misses were **wrong formula**
- **96%** of those exclusive wrong-formula misses were **non-CHNOPS** (Cl/F/Br) — halogen enum helped
- Formula-OK not in 3-star index fell **17.2% → 11.0%** of 400 after child-004 (exclusive 44 / 22.3% of 197 misses). Hits 203/400
- **Next hole** after child-004: remaining **formula-OK SMILES not in the ChEBI slice** (11% of 400), plus ppm / bounds / `[M+2H]`. Not extra fusion knobs. Not fixture submit

Other gates that still hold:

- Novel-isomer fixture MRR@25 **0.367** vs **0.000** library-only
- Identity-in-library rank-1
- **5/5** GNPS MMV self-queries
- pytest last known ~**95 passed** (prior session; not re-run at pause except gate tests after this persist)

Fusion weights (tied max that keeps Tanimoto live): `spectral=1, formula=3, fingerprint=0.5, precursor_delta=0.1`. Identity-first on.

---

## Blockers at stop

1. Join/download/LB agent was interrupted; then snapshot-only. Policy allow is now on disk; **CLI confirmation of entry is still pending**
2. `train.parquet` ~3 GB was **403** until join; still **not on disk**
3. Freeze never confirmed on real train (and must not be confirmed on the synthetic fixture)
4. Gold not won. Goal OPEN
5. Real-train freeze helper likely too slow/RAM-heavy as written (see join_session scale note)

---

## Resume checklist (in order)

Resume order (now unpaused):

1. Read `HANDOFF.md` (this file) + `CLAUDE.md` + `EXP_SUMMARY.md` + `reports/join_session.md` + `reports/leaderboard_policy.md`
2. Confirm `userHasEntered`:

   ```
   kaggle competitions list -s CASMI -v
   ```

   If still False: **stop download**. Tell Rafi to accept rules in the browser (`JOIN.md`). Do not auto-join.
3. If entered **and** still authorized: official CLI leaderboard **this slug only** (`python scripts/kaggle_ops.py leaderboard` or the `kaggle competitions leaderboard -c enveda-CASMI26-molecule-id-mass-spectra …` forms above). Save csv under `reports/` if useful. Report our rank/score if present, field size, public vs private note. Do not paste hundreds of team names. Do not call DATATHON LB
4. Download train/test if missing:

   ```
   python scripts/kaggle_ops.py download
   ```

   Unzips locally (CLI has no `--unzip`)
5. Schema inspect (column names, dtypes, row counts **only** — no spectra/SMILES in chat):

   ```
   python scripts/inspect_schema.py
   ```
6. Propose freeze on **real** train (not `--confirm`):

   ```
   python scripts/freeze_cv.py
   ```

   Expect to **vectorize / column-subset first** (join_session scale note). Rafi audits `reports/cv_freeze.md` then:

   ```
   python scripts/freeze_cv.py --confirm
   ```

   Agent must not treat PROPOSED as frozen.
7. Continue EXP from **child-004 KEEP 0.263**. Next hole = formula-OK not-in-index. Do **not** submit the fixture. First real submit is one gated official-CLI / kernel push after `submit_gate.py` passes (24 Sep authorization).

Do not mark todo `join-contest` complete until CLI `userHasEntered` is True. Do not mark the Cursor Goal complete.

---

## Commands the agent may run

```
python scripts/kaggle_ops.py download
python scripts/kaggle_ops.py files
python scripts/kaggle_ops.py leaderboard
python scripts/kaggle_ops.py leaderboard --csv
python scripts/kaggle_ops.py leaderboard --download
python scripts/kaggle_ops.py kernel-push
python scripts/kaggle_ops.py kernel-status --kernel owner/slug
python scripts/kaggle_ops.py own-submissions
python scripts/kaggle_ops.py prepare-submit --file PATH --message TEXT
python scripts/submit_gate.py --file PATH --message TEXT
python scripts/freeze_cv.py
python scripts/score_mrr.py --pred PATH --labels PATH
python scripts/inspect_schema.py
python scripts/fetch_public_library.py
python scripts/build_structure_index.py
```

Windows venv:

```
cd C:\Users\Rafi\Desktop\ENVEDA-CASMI
.\.venv\Scripts\python.exe …
```

`prepare-submit` prints:

```
kaggle competitions submit -c enveda-CASMI26-molecule-id-mass-spectra -f "PATH" -m "TEXT"
```

After the 24 Sep authorization, one gated official-CLI submit is allowed when `submit_gate.py` passes.

---

## Naming, CV, kill switch, traps

- `expA00_…` agent trials; `expH00_…` human-directed
- `EXP/EXPNN/` pipeline family; `config/child-NN.yaml` tweaks
- Split by **InChIKey14 / scaffold**, never by row. Hold out a novel-molecule slice
- `splits/cv_v1.json` starts PROPOSED. Frozen only after Rafi `--confirm` writes `splits/FROZEN`. **Agent cannot change frozen CV**
- Kill switch: if one experiment cannot iterate in **~30 minutes** of useful loop (or the 9h notebook cannot cover test), **stop scaling**
- Do not reach for: focal loss, class reweighting, inference-time correction, EMA
- Do not only ensemble the same model (CayleyPy). Each cycle: solid + explosive in `docs/Idea_Research/CYCLE.md`
- Read `EXP_SUMMARY.md` before proposing work. Failures = “do not retry this trap”
- Scoring notebook: internet **off**, ≤ 9h, write `submission.csv`
- Official Kaggle CLI only. No HTML scrape. No unofficial submit tools
- Do not port the DATATHON / REACT LightGBM fraud pipeline here
- Do not invent CASMI 2024/2025 winners (series was paused)
- Do not invent column names
- Do not put secrets in this repo
- Do not send competition spectra to LLM APIs

---

## First command (unpause start)

```
kaggle competitions list -s CASMI -v
```

Confirm `userHasEntered` for `enveda-CASMI26-molecule-id-mass-spectra` before download or leaderboard.
