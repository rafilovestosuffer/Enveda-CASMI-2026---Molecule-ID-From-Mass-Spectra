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
