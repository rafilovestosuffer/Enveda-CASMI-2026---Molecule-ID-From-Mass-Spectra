# 9 Oct 2026 — Team (Rafi)

- **Team:** rafiurrahman01 plus Kaggle user `rhrhrhrhrh`. The official merge must happen on the Kaggle Team page by **7 Dec 2026**.
- **Before the merge:** no private code, data or kernels go to rhrhrhrhrh, and nothing runs on that account. Kaggle forbids private sharing outside a team, and breaking that risks disqualifying both accounts. Recommendation: merge as early as possible, not the day before the deadline.
- **After the merge:** the agent builds kernel folders with `"id": "rhrhrhrhrh/<slug>"` and a run sheet. rhrhrhrhrh pushes them with their own Kaggle CLI.
  - The agent never handles rhrhrhrhrh's API token, and never runs as that account.
  - Long GPU jobs (E1 training, validation kernels) go to rhrhrhrhrh's quota first. Submits stay on one account, at ≤ 2 gated per day for the team.
- **Shared quota:** rafiurrahman01's 30 h/week GPU is shared with Rafi's other projects, and at most 2 GPU batch sessions can run at once. Check `kaggle kernels list --mine` before every GPU push. CPU kernels are free; use them for CPU-bound work.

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

Still: **no competition spectra/labels/raw rows in LLM APIs**, **do not submit the fixture CSV**, **do not change `splits/FROZEN` after it exists**, official CLI only, no HTML scrape.

---

# Enveda CASMI 2026 — agent operating rules

Medal target is **Enveda CASMI 2026** (`enveda-CASMI26-molecule-id-mass-spectra`). Gold is a rank target, not a promise. This file is the constitution for Cursor / Claude / Codex working in this repo. Resume details live in `HANDOFF.md`.

## Human vs agent

**Human (Rafi) owns**

- Contest yes/no, accepting rules, and every submit
- CV / eval design and the freeze (`splits/FROZEN`)
- The Enveda-specific idea (formula first, library then de novo, ranking for MRR@25)
- What to try next, the final two submissions, licenses, notebook provenance

**Agent owns**

- Code, refactors, EXP folders, OOF tables, writeup summaries
- Unattended *baseline sweeps that do not submit*
- Packaging kernels (internet off) and printing a prepare-submit command

**Agent never**

- Runs `kaggle competitions leaderboard` for **any contest except** this Enveda slug after the 17 Sep 2026 authorization (see banner). DATATHON / other LBs remain forbidden. No HTML scrape
- Accepts competition rules (browser click remains human)
- Submits the fixture CSV, or submits without `submit_gate.py` passing
- Changes the frozen split after `splits/FROZEN` exists
- Sends competition spectra, labels, or raw rows to Claude / Codex / Gemini / any LLM API (summaries and code only)
- Bets on private late, or recommends withdrawing because `EXP_SUMMARY.md` is full of failures

24 Sep 2026: after `submit_gate.py` passes, one official-CLI submit (`kaggle competitions submit` or internet-off kernel push) is authorized for this first cycle.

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
