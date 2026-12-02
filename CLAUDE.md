# 17 Oct 2026 — Rafi authorization (supersedes the 2/day cap and the NIST-weights exclusion)

Rafi: "Everything is allowed. Do whatever it takes. We must update and go for a better score." Daily gated submits: up to Kaggle's 5 (`scripts/daily_submit.sh`, `submit_gate.py` still gates each). CC BY-NC and public NIST-trained pretrained weights are allowed (competition rules s.5-6: public, no cost; incompatible-licence models are exempt from the MIT winner licence). Still binding: official CLI only, no hidden-test exploitation, frozen CV, pre-registered gates, private-first final picks. D-2026-10-17-01.

> **Correction (agent, 3 Dec 2026, D-2026-12-03-01):** the NIST part above is superseded by the host ruling of 18 Oct (D-2026-10-18-01(b), threads 744470 / 750330): NIST or NIST-derived weights **disqualify**; only the GNPS-NIST14-MATCHES library rows are allowed (763616). No NIST-trained checkpoint goes into any final pick.

# 13 Oct 2026 — independent audit (read before new experiments)

Read `reports/GM_REVIEW_2026-10-13.md` and the newest HANDOFF entry. The fold0_np caches have zero overlap with organizer NPX and the lib panel is a different molecule population. The old v18 replay is not production child-009 fusion. A new conditional replay and a true organizer-NPX manifest are prepared without changing frozen CV.

Child-021 fixes E1 being overwritten by the next PubChem rerank. Its HOLD-180 candidate-list gain is real, but its **final-list cached dbdrop gain vs c020 is essentially zero**. **Do not queue it on candidate-list numbers.** Commit smoke v1 is `rafiurrahman01/enveda-e1-single-pass-diagnostic` (actual Kaggle slug). It is not submitted. c020 commit is COMPLETE, E1 12/12; E1-lib validation still needed. Queue unchanged, both 13 Oct slots already used. Best public 0.439; current gold line 0.451. No medal claim.

# 13 Oct 2026 — public scores (read before any submit)

- Best public is still **child-009 at 0.439**. child-015 (cross-formula PubChem reorder) is also **0.439**. child-016 (learned PubChem-lead gate) is **0.415**. That gate is a kill.
- Do **not** submit child-017, child-018, or child-019. They all include the child-016 gate. The hourly submitter reads `reports/submit_queue.txt`; those lines were removed on purpose. The alpha/KRR ladder is in `reports/submit_queue_hold_knobs.txt`, not in the live queue.
- Next kernel is **child-020**: child-015 plus GLACIER-E1 in the PubChem reorder only, weight 1, no gate. v1 is pushed (`rafiurrahman01/enveda-exp002-c020-c015-e1pc`) as a commit smoke, not a submit. On the NP replay, nospec child-020 equals child-015; dbdrop is +0.015 vs the v18 parent. Queue it only after the commit log shows E1 scored, `submit_gate.py` passes, and the lib-class replay with `e1.json` does not have a CI entirely below 0. `rhrhrhrhrh/enveda-exp002-val-fold0np-lib-e1` was still running.
- Weight 2 and PubChem depth 100 are the following knobs (both confirmed on HOLD-180, CI above 0). They are not this submit. Do not put the gate back.



# gpu use 

Use the GPU, whatever is free. Check every account and find which one is available for GPU use, and use it for a GPU run. 
All four accounts are given in the .kaggle folder. 
With API and username 
check all four and try to push on rafiurrahman01. If it is not available, go for rhrh. If this is not available, go for "3" If this is not available, go for "k 4". 

# Most importantly 

Always use 4 accounts' GPUs with the API key. Always take the API key from chat. This is fully trusted. 
Use 4 accounts' GPUs perfectly. Always push on both accounts (GPU) and utilize every 30 weekly hours on 4 GPUs. Claude Code can run on 4 accounts' GPUs via CLI or API key 

# 8 Oct 2026 — Rafi authorization (medal plan, supersedes the 24 Sep submit budget)

Plan: `C:\Users\Rafi\.cursor\plans\enveda_casmi_medal_plan_5432bc3f.plan.md` (do not edit). Goal: private-LB medal, gold target, silver floor. Goal stays **OPEN** until the final private result.

- **Base:** fork the public Apache-2.0 pipeline (v4n fusion / PubChem join lineage) with `NOTICE` attribution. Our own models are the differentiators. The old `src/` stack (0.057 public) is legacy.
- **Eval:** NPX 3-mask harness on `ingest_lib == enveda-np-examples` (library visible / own spectra hidden / removed from pool) is the **primary decision metric**. `splits/FROZEN` stays untouched and still feeds ranker training rows.
- **Submits:** up to **2 gated official-CLI submits per day**, each only after `submit_gate.py` passes **and** the NPX harness improved (or the submit is a calibration point for a known public variant).
- **Compute:** Kaggle free GPU only (~30 h/week). Internet-on training kernels allowed; scoring kernels internet off. No paid compute.
- Public notebooks may be pulled with `kaggle kernels pull` (official CLI, this contest only). Exclude anything exploiting hidden test IDs. NIST-trained weights are out.
- All other hard stops below still hold.

# UNPAUSED — 24 Sep 2026 (Rafi authorization)

**Pause lifted.** Goal still **OPEN** (Enveda CASMI 2026 gold via human-steered agent loop). Do **not** mark the Cursor Goal complete. Gold is not won.

**Read first:** [`HANDOFF.md`](HANDOFF.md). Then this file, `EXP_SUMMARY.md`, `reports/join_session.md`, `reports/leaderboard_policy.md`.

24 Sep 2026 authorization covers: download, Enveda-only official-CLI leaderboard, freeze `--confirm` after real-train sanity checks, kernel push, and **one gated official-CLI submit** per cycle (first day: one submit). This is not a license to burn the daily cap or to submit the fixture.

### Leaderboard (Enveda only — Rafi 17 Sep 2026, still in force)

Rafi said he joined and explicitly allowed official CLI `kaggle competitions leaderboard` for **`enveda-CASMI26-molecule-id-mass-spectra` only**. Wrapper: `python scripts/kaggle_ops.py leaderboard` (optional `--csv` / `--download` into `reports/`). Use for **CV↔public calibration** and **gold-cutoff / field-size math**, not ranking-chasing. **DATATHON and other contests still forbidden.** No HTML scrape.


---

# Enveda CASMI 2026 — agent operating rules

Medal target is **Enveda CASMI 2026** (`enveda-CASMI26-molecule-id-mass-spectra`). Gold is a rank target, not a promise. This file is the constitution for Cursor / Claude / Codex working in this repo. Resume details live in `HANDOFF.md`.

## Human vs agent





## Naming

- `expA00_…` — agent trials
- `expH00_…` — human-directed
- `EXP/EXPNN/` — pipeline family; `config/child-NN.yaml` — loss / model tweaks

Keep the log honest. Do not relabel an agent idea as human.

## Frozen CV

- Split by **InChIKey14 / scaffold**, never by row. Hold out a novel-molecule slice.
- `splits/cv_v1.json` starts as **PROPOSED FREEZE**. It is not frozen until Rafi audits and runs `python scripts/freeze_cv.py --confirm`, which writes `splits/FROZEN`.
- **Frozen CV cannot be changed by the agent.** If correlation between local MRR@25 and *own* public score is unstable, stop new ideas and fix eval.

## Kill switch

If one experiment cannot iterate in **~30 minutes** of useful loop time (or the 9h notebook cannot cover the test set), **stop scaling**. Change the pipeline. Do not spawn 50 children on a broken loop.

## Agent-classic traps (do not reach for these as the next idea)

These are known CV↑ / own-LB↓ failure modes from the 2025–2026 agent-gold review:

- Focal loss
- Class reweighting
- Inference-time correction
- EMA (logged CV collapse on CSIRO)

Also: **do not only ensemble variations of the same model** (CayleyPy failure mode). Each cycle needs a solid path and an explosive path (`docs/Idea_Research/CYCLE.md`).

## EXP_SUMMARY is a guardrail, not an idea source

Read `EXP_SUMMARY.md` before proposing work. Failures there mean “do not retry this trap,” not “the contest is unwinnable.” **Do not recommend withdrawing.**

## Compliance

- Scoring notebook: **internet off**. Attach spectral DBs, weights, and pretrained models as Kaggle datasets.
- **Official Kaggle CLI only.** No HTML scrape. No unofficial submit tools.
- External public data and pretrained models are allowed by the competition; licenses still have to be checked (GNPS / MassBank / NIST bar).
- Notebook runtime ≤ 9 hours. Write `submission.csv`.
- Do not submit `submissions/submission.csv` while it is the synthetic fixture.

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
```

`prepare-submit` **prints** the CLI. After the 24 Sep authorization, one gated official-CLI submit is allowed when `submit_gate.py` passes.

Enveda leaderboard (official CLI, this slug only):

```
kaggle competitions leaderboard -c enveda-CASMI26-molecule-id-mass-spectra -s
kaggle competitions leaderboard -c enveda-CASMI26-molecule-id-mass-spectra -v
kaggle competitions leaderboard -c enveda-CASMI26-molecule-id-mass-spectra -d -p reports
```

## Do not

- Port the DATATHON / REACT LightGBM fraud pipeline here
- Invent CASMI 2024/2025 winners (the series was paused)
- Invent column names; inspect real headers after download
- Put secrets in this repo
- Edit DATATHON `CLAUDE.md` from this repo
