# License audit — forked public base (8 Oct 2026)

Source: `kaggle datasets metadata` (official CLI) for every dataset attached to
`huseyinemreaksoy/casmi26-v4n-fusion-pubchem-on-public-0-421`. Notebook code is Apache 2.0 (Kaggle default). Attribution
lives in `NOTICE`.

| dataset | declared license | content | verdict |
| --- | --- | --- | --- |
| ahmedberatozer/casmi26-v4b-models | other (derived: train CC BY-NC parts + COCONUT CC BY 4.0) | v1 engine code, fe_v4 families, FPNet A/B, DreamsFP D, LightGBM ranker | OK for competition use, non-commercial, attribute |
| ahmedberatozer/casmi26-v3-models | other (same source note) | FPNet 0/1, engine code for PubChem channel | OK, attribute |
| ahmedberatozer/casmi26-v2-pool | other (same source note) | ~710,701-structure pool (train + COCONUT), fp, fragments | OK, attribute |
| ahmedberatozer/casmi26-fpnet-full1 | other (trained on ALL train incl. np-examples) | FPNet full1 | OK for submit. **Leaks the NPX harness** — validation must use fold-safe FPNet |
| ahmedberatozer/casmi26-iceberg | other; ms-pred MIT; **MassSpecGym msg_all checkpoint** | ICEBERG 2.1 forward model | OK. Not NIST-trained |
| ahmedberatozer/casmi26-glacier | other; ms-pred MIT; **MassSpecGym checkpoint** | GLACIER forward model | OK. Not NIST-trained |
| ahmedberatozer/casmi26-pubchem-tier | other (NCBI PubChem public data) | ~105.9M mass-sorted PubChem structures | OK (PubChem CID-SMILES is public; freely accessible to every team) |
| dmitriigluzdov/casmi26-pubchem-popularity-prior | other (PubChem SID / PubMed counts) | popularity arrays aligned to pool + tier | OK, attribute |
| dmitriigluzdov/casmi26-fold-safe-fpnet | other | FPNet training loop + fold-safe checkpoint + split.parquet | OK; **needed for the NPX harness** |
| prvsiyan/casmi26-fp-models-v2 | CC0-1.0 | engine-2 FP models | OK |
| prvsiyan/casmi26-ranker-features | CC0-1.0 | ranker A training rows | OK |
| megayak/casmi26-simulated-ranker-rows | CC0-1.0 | ranker B training rows | OK |
| prvsiyan/coconut-casmi26-candidates | CC BY 4.0 | COCONUT 2.0 candidates + fps | OK, attribute |
| prvsiyan/chebi-lipidmaps-casmi26 | CC BY-NC-SA 4.0 | ChEBI + LIPID MAPS BIO pool | OK for competition (NC/SA); flag if we ever share derived data publicly |
| metric/rdkit-2026-3-3-wheel | unknown on Kaggle; RDKit itself BSD-3 | pinned RDKit wheel (metric pin) | OK |

## Exclusions

- **NIST-trained weights:** none in the forked stack (ICEBERG / GLACIER are MassSpecGym checkpoints). Keep it that way.
- **Hidden-test-ID exploits:** do not fork `qaq7864/*-hiddenids*` or anything that keys behaviour to hidden test ids or
  to the visible test signature beyond the SMOKE switch. The SMOKE switch (md5 of visible spectrum ids → commit vs
  rerun) only decides how much to run, not what to predict; it stays.
- **"Locked top1" / LB-probing variants** (`imranarif536/casmi26-v44-pairtail-locked-top1` etc.): not forked. Private
  shake-up risk.

## Prize-eligibility note (human decision, not blocking medals)

Several assets are derived from the competition train set (CC BY-NC components) or are CC BY-NC-SA. That is fine for
medals. Prize winners usually must license the solution; Rafi decides on that only if we are in the money.
