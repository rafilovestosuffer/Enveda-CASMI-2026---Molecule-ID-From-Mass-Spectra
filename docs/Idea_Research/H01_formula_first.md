# H01 — Formula first

```
id: H01
title: Molecular formula gate before any structure ranker
status: implemented-on-synthetic; untried-on-real-data
directed_by: human
cycle: 1
solid_or_explosive: solid (as a gate); explosive if we ship a full SIRIUS+ZODIAC stack
```

## Hypothesis

Assigning a small set of plausible **molecular formulas** from precursor m/z, adduct, isotope pattern, and fragmentation-tree evidence, then **restricting** library hits and de novo SMILES to those formulas, will raise MRR@25 relative to unconstrained SMILES ranking.

Wrong formula poisons CSI:FingerID and MSNovelist-style decoders (both condition on formula / formula-derived fingerprints). See `reports/prior_art.md`.

## Why this is not already in EXP_SUMMARY

`EXP_SUMMARY.md` is empty. Nothing to skip. Not a DATATHON tabular idea.

## Method (implementation sketch)

1. After real columns exist: parse precursor m/z / adduct / MS1 isotope if present.
2. Enumerate formulas within ppm tolerance (local, no web).
3. Filter candidate SMILES whose exact mass / formula disagrees.
4. Keep the 25-list ranked for MRR (library first).

Packaging SIRIUS+ZODIAC as an attached dataset is a later child, only if the 30-minute loop and 9h offline budget survive (**TODO-to-verify** license and CSI:FingerID web dependency).

## Risks / kill criteria

- Cannot iterate in ~30 min → kill the heavy SIRIUS path, keep a cheap mass-filter.
- Internet-off violation if a tool phones home → kill.
- Formula recall too low on the novel holdout → the gate is hurting MRR; do not “fix” with focal loss.

## Next action

Implemented locally: `src/formula.py` enumerates CHNOPS from precursor m/z +
adduct; `LibraryRanker` re-ranks library hits by formula agreement. **Untried
on real train** until rules are accepted. Do not scale SIRIUS until Rafi audits
the CV proposal. Kill the heavy path if it misses the 30-minute loop.
