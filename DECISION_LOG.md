# DECISION_LOG — locked decisions (Enveda CASMI 2026)

A decision is locked only when it is logged here. Newest first. History before 9 Oct 2026 is in
`reports/decision_log.md` (Sep, legacy stack) and in the `CLAUDE.md` / `HANDOFF.md` banners (24 Sep, 8 Oct).

| id | date (UTC+6) | decision | by | evidence / reason |
| --- | --- | --- | --- | --- |
| D-2026-10-09-01 | 9 Oct | Adopt `docs/STRATEGY.md` (plan v2) as the locked strategy. Priority order: fusion and gating fixes → PubChem-tier ranker (S1) → timsTOF forward-model fine-tune (E1) → own contrastive channel (E2) | Rafi (plan approval) | expA24 fusion off +0.228 on fold0_np; gnshx: ~40% of test answers are pool-absent; `enveda-180` = 1,153,785 timsTOF spectra / 182,941 structures, 0/250 overlap with np-examples |
| D-2026-10-09-02 | 9 Oct | Every validation number comes from fold-safe models only. `fpnet-full1` panel numbers (expA17–A19, `panel_*.json`) are **leaky** and are not used for keep/kill | agent, per license_audit finding | `reports/license_audit.md`: full1 is trained on all train incl. np-examples |
| D-2026-10-09-03 | 9 Oct | Harness class mix comes from `scripts/test_mix.py` (unlabeled mixture estimate on test features), not the guessed 0.3/0.3/0.4 | agent (plan v2) | the guessed mix had no measurement behind it |
| D-2026-10-09-04 | 9 Oct | Calibration gate: ≥ 5 same-method pairs, and the harness-delta sign matches the public-delta sign on ≥ 80% of pairs with \|Δpublic\| > 0.01. This replaces Spearman ≥ 0.8 as the go/no-go | agent (plan v2) | public SE ≈ ±0.02 on 400 molecules; ρ over 5 points is not stable |
| D-2026-10-09-05 | 9 Oct | Legacy stack moved to `legacy/` (core `src/metric.py`, `io_utils.py`, `cv.py` stay). Fork code vendored to `vendor/` as the source of truth. Local commits on branch `medal-v2`, never pushed | Rafi | AskUserQuestion answers, 9 Oct |
| D-2026-10-09-06 | 9 Oct | Validation stage dumps (train labels, candidate SMILES) are gitignored; only metric JSON is committed | agent | data hygiene; `.gitignore` |
