# Current cycle — 12 Nov 2026, current-line validation and entropy retrieval

Live public best: child-098 **0.487**. Official 12 Nov board planning gold cutoff: **0.497**.
Continue source work from branch `codex/gold-research-20261112` in the sibling
`ENVEDA-CASMI-gold-20261112` worktree; it consolidates main and the live Claude branch.

| Path | Work done | Decision / remaining gate |
| --- | --- | --- |
| Solid | Reconciled child-094..099 with expA210/211; ran the actual c098/c099 overlay functions on ten synthetic cases each, including real rank-2 moves | Runtime checks pass. Full current-pipeline NPX lib/nospec/dbdrop and submit gate remain; old cached lists and a zero-fire smoke do not establish current MRR. |
| Exploratory | expA212: fixed weighted-entropy fallback over the existing A/B spectral libraries, 1,200 HOLD + 250 NPX identities, local CPU | **FAIL:** one correct new reference already at rank 1; delta 0 on lib/dbdrop. No retune, no new child. |

Details and primary research sources: `reports/RESEARCH_STATE_2026-11-12.md` and
`reports/expA212_result_2026-11-12.md`. Gold remains open. No submission or new cloud job.

# Previous cycle — 17 Oct, independent confirmation alongside Claude

Latest decisions are in `HANDOFF.md` and `reports/CODEX_PROGRESS_2026-10-16_ADDUCT_CLASS3.md`. Best official score remains c026 0.450; gold is not won. Existing scheduled experiments and their gates retain priority.

| Path | Current work | Evidence gate |
| --- | --- | --- |
| Solid | c028 E1 agree-lock and c029 generated rank-2 protection; independently confirm the selected generator config with true pre-inference database removal on HOLD-244 | Existing NPX/class-1/nospece2 gates, plus full healthy paired HOLD inference with unchanged query/model provenance and CI lower > 0. HOLD-244 smoke/full packages built, not run; instrument shift limits interpretation. |
| Explosive | Claude's wider spectral/fingerprint parent search and E1-big training, already running or armed | Select one generator config on NPX before HOLD confirmation. E1-big requires both fixed HOLD halves and the all-adduct guard; no promotion from isolated candidate recall or intensity loss. |

Equal-adduct E1 aggregation (expA78_codex_adduct) failed on both 1,200-query halves and is closed. The contrastive E1-v3 pilot also failed; do not repeat it. No new weights, transforms or thresholds are selected on HOLD-244.

# Previous cycle — 14 Oct medal decision

Read `reports/MEDAL_DECISION_2026-10-14.md`. c020 public is **0.439** (neutral); c022 stays held pending final-list evidence, not an automatic post-reset submit. Complete full nospec and verify model exposure before fitting a new final ranker. No new model gain is claimed.

| Path | Concrete next experiment | Evidence gate |
| --- | --- | --- |
| Solid | Complete candidate groups for a source-aware final ranker over pool, generated, engine-2 and PubChem; keep zero-positive groups and use identity-disjoint/source-held-out evidence | Final MRR on untouched data, full NPX per-mask do-no-harm, exact notebook replay; no training on current exposed NPX exports |
| Explosive | Bounded retrieval-aligned E1 fine-tuning against real same-formula/mass-window hard negatives, preserving a reconstruction term | <=30-minute pilot on free Kaggle GPU; test final MRR and library-supported losses, not only intensity loss or isolated PC-list MRR |

The audit found 178/185 retained-truth dbdrop errors are same-formula, with both E1 scores already present on 172/185. Formula expansion and another PC-order child are lower priority. No fusion-off or c016 gate revival.

# Previous cycle — 13 Oct independent audit

Read `reports/GM_REVIEW_2026-10-13.md` (D-2026-10-13-01). Earlier status rows below are historical.

| path | hypothesis | current evidence and action |
| --- | --- | --- |
| **Solid** | Preserve E1 through PubChem ordering and measure the actual submitted ranking pipeline | c021 fixes a demonstrated overwrite; PC-list +0.026/+0.029, but final-list dbdrop vs c020 essentially flat. Smoke pushed, submission HOLD. Prepare production-matched validation using actual 250-NPX manifest before depth100/weight2 |
| **Explosive** | A final candidate ranker over pool + PubChem can retain useful evidence at high ranks | Design only until validation parity is established. Cross-fit by metric structure on complete candidate groups; include pool-absent cases, forward scores and missingness, with source-held-out checks. Do not retrain the killed lead gate on the same synthetic masks |

# Cycle 2 — solid + explosive (from 9 Oct 2026, EXP002, `docs/STRATEGY.md`)

| path | name | hypothesis | status |
| --- | --- | --- | --- |
| **Solid** | S1 PubChem-tier ranker | A lambdarank over PubChem candidates, trained on simulated dbdrop groups from the FS held-out identities, lifts the pool-absent class (~40% of test). Features: fold-safe FPNet, popularity, NP bit, formula plausibility, forward cosine, scaffold overlap. It also learns promote and slots | not started. First needs the fold-safe dbdrop stage dump |
| **Explosive** | E1 timsTOF forward model | Fine-tuning GLACIER on `enveda-180` timsTOF spectra (same instrument as test, 1.15M spectra) beats the MassSpecGym checkpoint on same-formula isomers. A negative-mode head closes the 19% of test spectra with no forward evidence | not started. Budget probe first: 1 epoch on 100k spectra |

Before either: B1 measure ICE/GL on fold0_np (`val_fold0np_fwd`, running), B2 fusion-α replay, B3 one-knob gated submit.

---

# Cycle 1 — solid + explosive (legacy stack, closed 8 Oct 2026; code in `legacy/`)

One pair. Do not only ensemble variations of the same model.

| path | name | hypothesis | status |
| --- | --- | --- | --- |
| **Solid** | Library + formula + MS2 **with m/z index** + **fusion weights** + **F/Cl/Br enum** | Nearby precursor m/z (+ same adduct) in a labeled / public library, **H01 formula agreement (CHNOPS+F/Cl/Br)**, then **modified-cosine MS2** on an **indexed shortlist**. Remaining slots: weighted fusion (`ranking.fusion`: spectral / formula / fingerprint / precursor delta) with identity-first. Implementation: `LibraryRanker` + `src/ranking_fusion.py` + `src/library_index.py`. Public GNPS → `data/external/public_library.parquet`. | **real-train freeze OOF child-005: 0.004** (15k lib). Child-014 **25k lib KILL 0.000**. Own public **0.057**. Public-GNPS leave-out still **0.263** (child-004). Keep `library_sample.max_spectra=15000`. Next solid: grow **public** spectral DBs for the kernel, not the novel-holdout train sample. |
| **Explosive** | CSI:FingerID-lite + **formula-isomer DB** | Query MS2 → indexed modified-cosine neighbors → consensus Morgan/MACCS → Tanimoto over formula-matched library SMILES + a looser mz window + **`StructureIndex`** (ChEBI all-star lite ∪ 3-star formula→SMILES, F/Cl/Br keys). Exact library MS2 hits stay first; the isomer DB fills remaining slots for molecules **missing from the spectral library**. No neural net / no 30B. `src/fingerprint_rank.py` + `src/structure_index.py`. | **Drop-in uncapped index killed** (child-010/012 ≈0.206 vs keep **0.263**). Live snapshot stays **39,958** / **20,654**. Next explosive: ranking under larger lists (formula top-k / better FP) or licensed NP sources only after ranking recovers — not more raw isomers. |

## Guardrails for this cycle

- Check `EXP_SUMMARY.md` before opening EXP002.
- `splits/FROZEN` exists (real train, 24 Sep 2026). Do not edit it.
- Kill switch: ~30 min per useful iteration. Fingerprint fill is the tiny local prototype; do not scale a 30B generator.
- Traps off-limits: focal loss, class-reweight, inference-time correction, EMA, same-model ensembles.
- Internet off in the scoring notebook; attach DBs/weights as datasets.
- Structure snapshot is ChEBI 3-star LITE (CC BY 4.0) **unioned** with a time-capped all-star lite parse. Full ChEBI SDF / COCONUT is still opt-in later.
- First-day submit burned (own public **0.000**). Next cycle: one structure-index expansion + re-OOF **before** a second submit.

## Exit

Log local MRR@25 and **own** public score. Keep-or-kill in `EXP_SUMMARY.md`.

## Queued next hole (one improvement)

**Expand the licensed structure index** (child-004 miss: formula-correct SMILES missing from ChEBI slice, **11%** of 400 public-GNPS queries). Prefer uncapped all-star lite parse or ChEBI `--source full` (CC BY 4.0 only; no NIST). Re-run frozen OOF (child-006) and only then consider a second gated submit. Also investigate why public LB is exactly **0.000** despite a non-pad 400-row kernel CSV (RDKit pin / ID alignment / train-as-library contamination of public test).
