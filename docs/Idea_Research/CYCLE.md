# Cycle 1 — solid + explosive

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
