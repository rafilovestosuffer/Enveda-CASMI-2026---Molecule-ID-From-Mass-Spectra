# AGENTS.md

Same contract as `CLAUDE.md` and `HANDOFF.md`. Cursor / Codex / any agent in this checkout follows it.

## 8 Oct 2026 — Rafi authorization (medal plan)

See the 8 Oct banner in `CLAUDE.md`. Summary: fork the public Apache-2.0 pipeline as base (attributed in `NOTICE`); NPX 3-mask harness is the primary decision metric (frozen split untouched); up to **2 gated submits/day** after `submit_gate.py` passes and the harness improved; Kaggle free GPU only; `kaggle kernels pull` allowed for this contest; no hidden-test-ID exploits; no NIST-trained weights.

## UNPAUSED — 24 Sep 2026 (Rafi authorization)

**Pause lifted.** Goal still **OPEN**. Do not mark the Cursor Goal complete. Gold is not won.

Read `HANDOFF.md` first.

24 Sep 2026 authorization covers: download, Enveda-only official-CLI leaderboard, freeze `--confirm` after real-train sanity checks, kernel push, and **one gated official-CLI submit** per cycle (first day: one submit).

**Enveda-only LB (Rafi 17 Sep 2026, still in force):** official CLI `kaggle competitions leaderboard` / `python scripts/kaggle_ops.py leaderboard` is allowed for `enveda-CASMI26-molecule-id-mass-spectra` only. Calibration and gold-cutoff math, not ranking-chase. DATATHON still forbidden. No HTML scrape.

Still: no competition spectra in LLM APIs, no fixture submit, no change to `splits/FROZEN` after it exists, official CLI only.

## Division of labor

| Role | Owns |
| --- | --- |
| Human | Rules accept, CV freeze, ideas, submit, licenses |
| Agent | Code, EXP harness, OOF, kernel packaging, prepare-submit text |

Agent does **not** accept rules, does **not** change frozen CV after `splits/FROZEN` exists, does **not** HTML-scrape leaderboards, does **not** call DATATHON LB, does **not** send competition spectra/labels/raw rows to LLM APIs. 24 Sep 2026: one gated official-CLI submit is allowed after `submit_gate.py` passes.

## Hard stops

1. **Leaderboard:** Enveda slug only, official CLI, after the 17 Sep 2026 authorization. `python scripts/kaggle_ops.py leaderboard`. Other contests / DATATHON: forbidden. Own scores: `python scripts/kaggle_ops.py own-submissions`.
2. **Submit only after gate.** Fixture CSV is refused. First cycle: one official-CLI submit (`kaggle competitions submit` or internet-off kernel push).
3. **Never competition data in LLM APIs.** Summaries and code only.
4. **Frozen CV cannot be changed after `splits/FROZEN` exists.** Missing marker → `submit_gate.py` refuses.
5. **Kill switch:** if one experiment cannot iterate in ~30 min, stop scaling.
6. **Official CLI only.** No HTML scrape.

## Next actions (order, now unpaused)

1. Read `HANDOFF.md` + `CLAUDE.md` + `EXP_SUMMARY.md` + `reports/join_session.md`.
2. `kaggle competitions list -s CASMI -v` — confirm `userHasEntered` (human claim True; last CLI snapshot False).
3. If entered: Enveda-only leaderboard for calibration / gold-cutoff math.
4. Download train/test if `data/raw` is still empty.
5. `python scripts/inspect_schema.py` (names/dtypes/counts only).
6. `python scripts/freeze_cv.py` on **real** train as PROPOSED. Rafi audits, then `--confirm`.
7. Continue EXP from child-004 KEEP OOF **0.263**. Do not submit the fixture.

## Traps

Do not default to focal loss, class-reweight, inference-time correction, or EMA. Do not only ensemble variations of the same model. Failures in `EXP_SUMMARY.md` are guardrails, not an idea source — do not recommend withdrawing.

## Naming

`expA00_` agent trials vs `expH00_` human-directed.

## Notebook

Internet **off** in the scoring notebook. Attach DBs/weights as datasets. ≤ 9h. `submission.csv`.

## Cycle

Solid + explosive pair in `docs/Idea_Research/CYCLE.md`. Cross-check `EXP_SUMMARY.md` and implement **untried** items only.
