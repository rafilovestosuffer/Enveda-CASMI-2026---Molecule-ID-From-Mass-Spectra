# H02 — Library then de novo

```
id: H02
title: Rank spectral-library / DB hits first, fill remaining 25 slots with de novo SMILES
status: fingerprint-fill + real formula-isomer index (untried on competition data)
directed_by: human
cycle: 1
solid_or_explosive: solid retrieval + explosive fill
```

## Hypothesis

For MRR@25, a true structure at rank 20 is almost worthless. **Known** compounds should be retrieved from a spectral or structure library and placed at the **top** of the 25-list. **Novel** compounds (the holdout slice, and CASMI-style “not in public libraries” intent) need de novo SMILES **after** that prefix, constrained by H01’s formula gate.

This is the opposite of dumping 25 generated strings and hoping the hit is somewhere in the list.

## Why this is not already in EXP_SUMMARY

Logged as **expA05** (formula-isomer index). **expA04** was the fingerprint fill with fixture extras. Still **untried on competition parquet**. This is not a 30B SMILES generator.

## Method

1. Solid: library retrieval (modified cosine on an indexed public DB, precursor window, H01 formula). Exact MS2 identity hits stay first.
2. Explosive fill (`src/fingerprint_rank.py`, wired through `src/denovo.py`): top-k indexed MS2 neighbors → consensus Morgan/MACCS → Tanimoto rank of (a) formula-matched library SMILES, (b) looser mz-window library SMILES, (c) **`src/structure_index.py`** formula→SMILES from the attached ChEBI snapshot. No PubChem scrape.
3. Deduplicate by InChIKey14. Cap at 25.
4. **Assumption:** if the true SMILES is absent from that candidate list, it cannot be recovered (novel-holdout MRR stays 0 by design). The ChEBI all-star lite ∪ 3-star snapshot is the real isomer DB for this cycle; uncapped `--source lite` or `--source full` later.
5. Never use test labels. Internet off; DB snapshot attached as a dataset.

Licenses: GNPS CC0 for native contributions; ChEBI structure snapshot **CC BY 4.0**; MassBank record-level CC; NIST default **no**. See `reports/prior_art.md`.

## Risks / kill criteria

- 9h cannot search the DB + generate → shrink the DB or the decoder, do not scale children.
- Library prefix crowds out novel-molecule recall → measure the novel holdout separately; do not ensemble five copies of the same retriever.
- License / equal-access miss → kill that DB.

## Next action

Fingerprint fill + a real formula-isomer snapshot (expA05 / expA08). After rules + real train, re-score the solid prefix **and** this fill on the proposed freeze. Next explosive step is an **uncapped** all-star lite parse or `--source full`, not a 30B model. Do not start five copies of the same retriever.
