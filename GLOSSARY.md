# GLOSSARY (Enveda CASMI 2026)

| term | meaning |
| --- | --- |
| MRR@25 | Contest metric: mean over test molecules of 1/rank of the first correct SMILES in the submitted top 25, or 0 if absent |
| InChIKey14 (metric key) | First 14 characters of the InChIKey after RDKit **2026.03.3** tautomer canonicalization (connectivity only, stereo ignored). The `inchikey14` column in `val_labels.csv` is **not** this key (it scored 0.523 vs 0.538 in expA22) |
| molecule_id | Test grouping key. About 3 spectra per molecule (1,213 spectra / 400 public molecules) |
| pool | The ~711k structures searched by engine 1 (train structures + COCONUT), from `ahmedberatozer/casmi26-v2-pool` |
| PubChem tier | The ~105.9M mass-sorted PubChem structures (`ahmedberatozer/casmi26-pubchem-tier`), searched only by the PubChem-only channel |
| PubChem join | Inject the top `PC_JOIN_N` PubChem-only candidates into engine 1 so they get the full ranker features (gnshx step 8, +0.011 LB) |
| engine 1 / v4n | Ahmed v4n pipeline: library match, analog propagation, FPNet, LightGBM ranker over the pool, top 60 |
| engine 2 | prvsiyan two-ranker engine over COCONUT + ChEBI + LIPID MAPS + train structures |
| FUSE_ALPHA (ALPHA) | Weight of engine-2 ranks in the reciprocal-rank fusion: 1/(KRR+r1) + α/(KRR+r2). The v18 submit uses 0.6 |
| lib_max | Best library spectral similarity of the query to any reference spectrum. `LIB_TAU` (0.9) locks the list above it |
| POP_MU / POP_LAM / PC_POP_LAM | Popularity-prior weights (log PubChem substance + PubMed counts) in the main list / PubChem channel |
| NP_BONUS | Our `fusion_core` knob: a bonus for LOTUS / NPAtlas catalogue members (expA20). Default 0 |
| promote / slots | How PubChem-only proposals enter the final list: fixed slots (`gentle` 4,8,12,16,20; `agg` 2,4,6,8,10), or promote the best one to rank 1 when its score S and popularity clear thresholds |
| ICEBERG / GLACIER | Forward models (ms-pred, MIT) that predict a spectrum from a structure. Used to re-rank same-formula candidates. Public weights are MassSpecGym checkpoints. ICE covers [M+H]+ and [M+Na]+; GLACIER covers [M+H]+ only |
| FPNet | Spectrum → fingerprint transformer. `fpnet-full1` is trained on all train data (leaky for validation). The fold-safe FPNet (`dmitriigluzdov/casmi26-fold-safe-fpnet`) holds out fold0 and np-examples |
| NPX | The 250 `enveda-np-examples` structures (1,184 timsTOF spectra). The domain-matched validation population |
| FS | The fold-safe held-out identities of the fold-safe FPNet split (~12k). The high-power validation population |
| fold0_np | Catalogue-flagged fold-safe HOLD structures, **not organizer NPX**. Fresh 13 Oct audit: lib 241, nospec/dbdrop 244; each has zero overlap with the 250 NPX structures; lib overlaps the other masks by only 8 structures. See `reports/val/validation_contract_gm.json` |
| class `lib` | Mask: the molecule's own spectra are hidden, other libraries' spectra of the same structure stay visible |
| class `nospec` | Mask: every reference spectrum of the structure is hidden; the structure stays in the pool |
| class `dbdrop` | Mask: every spectrum is hidden and the structure is removed from the pool, so only the PubChem tier can answer |
| class mix | Estimated share of each class in the hidden test (`reports/test_mix.md`). The harness reports a mix-weighted MRR |
| harness | `scripts/npx_harness.py`: `panel` mode (CPU replay over panel tables) and `stages` mode (replay of `fusion_core.build_submission` over a validation kernel's stage dumps) |
| stage dump | `stage_cache/{base,pc,eng,ice,gl,frag,meta}.json` + `val_labels.csv` written by a validation kernel. Gitignored |
| enveda-180 | Train library of 1,153,785 timsTOF spectra / 182,941 structures (same instrument as test). Shares 0/250 structures with NPX |
| gated submit | A submit made only after `scripts/submit_gate.py` passes, at most 2 per day (`config.yaml daily_submit_limit`) |
| solid / explosive | Each cycle pairs one low-risk lever with one high-variance lever (`docs/Idea_Research/CYCLE.md`) |
