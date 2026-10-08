# Competition rules and operating constraints

Competition: [Enveda CASMI 2026 – Molecule ID From Mass Spectra](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra)  
Slug: `enveda-CASMI26-molecule-id-mass-spectra`  
Rules page: https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/rules

This note splits **Kaggle contest facts** (from the overview / data / CLI, not the live leaderboard) from **this repo’s operating rules**. Overview HTML fetch timed out during scaffold; timeline and notebook constraints below match the approved gold-hunt plan plus a 2026-09-17 CLI check. Re-read the official Rules page after joining.

## Kaggle contest facts

- **Type:** Featured **code** competition. Awards **Points and Medals**. Prize pool **$50,000** (overview/plan prize table: 1st $16k … 5th $6k; **TODO-to-verify** the exact split on the official prize table after joining).
- **Task:** Predict 2D structures (SMILES) of small molecules from LC-MS/MS, including known and novel compounds.
- **Metric:** **MRR@25**. Details in `reports/metric.md`.
- **Submission:** Notebook-only. Produce `submission.csv`. CPU/GPU runtime **≤ 9 hours**. **Internet off** in the scoring notebook.
- **External data:** Freely public external data and pretrained models are allowed, subject to the official data rules and equal-access bar. Attach them as **datasets**; do not download at scoring time.
- **Timeline (UTC):**
  - Started: 14 Sep 2026
  - **Entry + merger deadline: 7 Dec 2026**
  - **Final close: 14 Dec 2026 23:59 UTC** (CLI `deadline` for this slug: `2026-12-14 23:59:00`)
- **Daily submission cap:** treated as **5/day** in `config.yaml` until confirmed on the Rules page (**TODO-to-verify**).
- **Team count snapshot (not a rank):** `kaggle competitions list -s CASMI -v` reported `teamCount=251` on 2026-09-17 (third re-check; earlier the same day was 245 then 248). Gold cutoff math for Featured competitions depends on field size; do not chase other teams’ scores.

## This repo’s operating rules (non-negotiable)

These are how we work even when the official text is silent:

1. **Data-to-LLM ban.** Never send competition spectra, labels, or raw rows to Claude, Codex, Gemini, or any LLM API. Summaries and code only.
2. **No auto-submit.** No `kaggle competitions submit` from the agent. `scripts/kaggle_ops.py prepare-submit` and `scripts/submit_gate.py` print the CLI for Rafi.
3. **No HTML scrape.** Official Kaggle CLI only. No parsing of competition HTML, including the leaderboard page.
4. **Leaderboard:** Enveda slug only, official CLI, after Rafi’s 17 Sep 2026 authorization. Calibration / gold-cutoff math, not ranking-chase. DATATHON and other contests still forbidden. No HTML scrape. Details: `reports/leaderboard_policy.md`. Own public scores via `kaggle competitions submissions` still allowed.
5. **No rules accept from the agent.** Rafi clicks the rules URL in the browser. See `JOIN.md`. Human claim (17 Sep): joined. Last CLI snapshot: `userHasEntered=False` (unverified vs claim).

## Notebook packaging

- Internet **off**.
- Spectral libraries, formula DBs, and weights: attach as Kaggle datasets.
- Disclose tools and external data in the writeup at the end.

## What we will not do

- Promise gold.
- Port the DATATHON fraud LightGBM stack.
- Invent CASMI 2024/2025 winners (series was paused; this Enveda event is the 2026 revival).
