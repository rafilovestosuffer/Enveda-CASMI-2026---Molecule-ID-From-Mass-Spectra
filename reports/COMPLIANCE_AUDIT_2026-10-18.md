# Compliance audit of the final-pick stack (18 Oct 2026, Dhaka)

Scope: the 16 datasets attached to child-027 (`EXP/EXP002/kernels/c027_c026_fraggap/kernel-metadata.json`), which every current child shares (child-028 lineage adds our own `rafiurrahman01/enveda-glacier-ft`). Sources: the competition discussion tab (read 17-18 Oct, not logged in) and each dataset's own card or file list via the official CLI. Nothing was downloaded.

## Host rules that apply (thread numbers on the competition discussion tab)

| Rule | Who / where |
|---|---|
| Pretrained weights: citing or linking is not enough; the original training code and access to the permitted training data must be available | Marie Killian (host), 742265, ~15 Oct |
| Third-party weights that are not reproducible are not allowed; the hosts can check all submissions | host answers summarised in 748882 |
| Any solution using or trained on NIST is disqualified | David Healey (host), 744470 |
| A model is fine if its weights are not a NIST derivative (DreaMS self-supervised backbone yes; heads fine-tuned on NIST20 no) | David Healey, 748799 |
| Models / libraries trained on MassSpecGym (MIT), MoNA, GNPS-cleaned, MassBank CC BY records, and models trained on train.parquet are fine | David Healey, 748357, 742265 |
| PubChem structures and PubChem-derived counts are allowed as ranking features; an offline PubChem dataset need not be public during the competition but must ship with a prize-eligible solution | Marie Killian, 749209 |
| Public datasets beyond the four approved names are allowed if they meet the licence rules; class 3 is by definition not in PubChem | Marie Killian, 748552 |
| Non-commercial open licences are fine for prizes and medals; non-compliant submissions can be removed from the leaderboard | 748363, 745615 |
| Live scorer = published v13 metric; solutions are stereo-stripped before canonicalisation | 742265, 744556 |

## Status of each attached dataset

| Dataset | What our code uses | Training code public? | Status |
|---|---|---|---|
| ahmedberatozer/casmi26-fpnet-full1 | engine-1 FPNet weights | yes: `ahmedberatozer/casmi26-training-code` (17 Oct), `scripts/06_train_fpnet.py`, logs, SHA256; data = train.parquet + COCONUT | OK (seed of full1 not recorded; command reconstructed) |
| ahmedberatozer/casmi26-v3-models, casmi26-v4b-models | FPNet A/B, DreamsFP fe_D, ranker_v4b, derivation priors, fragnet stages | yes, same package; fe_D starts from the official DreaMS self-supervised checkpoint (Zenodo 10997887), not a NIST head | OK |
| ahmedberatozer/casmi26-glacier, casmi26-iceberg | official ms-pred checkpoints | official (MIT), host-approved in 748882 | OK |
| ahmedberatozer/casmi26-pubchem-tier, casmi26-v2-pool | PubChem / COCONUT structure tables | data, no weights | OK |
| dmitriigluzdov/casmi26-pubchem-popularity-prior | PubChem substance / PubMed counts | build scripts included; PubChem counts allowed (749209) | OK. Version 5 (16 Oct) added new arrays; the card says existing arrays and CSV cells are unchanged |
| sergiomalv/casmi-chebi-lmsd-structures | ChEBI + LIPID MAPS candidates | data, CC BY 4.0, sources and build described | OK |
| prvsiyan/coconut-casmi26-candidates | COCONUT candidate bank | data (COCONUT), CC BY-NC-SA 4.0 | OK (NC is allowed) |
| **prvsiyan/casmi26-fp-models-v2** | **engine-2 fingerprint models fp_single_s2.pt, fp_merged_m1.pt (loaded at inference)** | **no**: the card documents no training split, corpus or code; prvsiyan has no public CASMI notebook | **OPEN GAP** |
| prvsiyan/casmi26-ranker-features | rank_train.npz rows; engine 2 fits its classifier in the notebook | rows are data derived from train.parquet; the builder is not published | lower risk (no pretrained weight) |
| megayak/casmi26-simulated-ranker-rows | sim_rank_rows_nofp.npz rows; engine 2 fits "our ranker" in the notebook | rows derived from train.parquet + COCONUT (README); builder not published | lower risk (no pretrained weight) |
| hengck23/hengck23-dreams-enveda-casmi26 | attached, but no code cell of child-027 references its files by name | n/a | unused; dropping it from a final pick removes the question |
| eveliaveldrine/rdkit-wheels, metric/rdkit-2026-3-3-wheel | software | n/a | OK |

## What follows

- The only pretrained weight without public training code is engine 2's pair of prvsiyan fingerprint models. The public E006 / v7c / v4n lineage uses them too (engine-2 credits in 749412; `dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets` bundles `casmi26-fp-models-v2`), so much of the public board shares this exposure.
- Remedy, if prvsiyan does not publish the training code: train our own engine-2 fingerprint models with our own code on train.parquet (megayak's card shows the architecture retrains from scratch on a T4 in about 20k steps), then swap them in only after a pre-registered comparison on the fame-free panels (HOLD-180 / Codex's timsTOF contract), not on the famous NPX panels.
- `megayak`'s retrained models (`ours_fpnet_*.pt`, CC0) are not a drop-in fix: their training code is not public either.

## Update 18 Oct ~14:45 UTC (Claude Code)

- **prvsiyan published training sources for the engine-2 fingerprint models (18 Oct).** prvsiyan's notebook `analog-propagation-casmi-2026-baseline` (updated 17 Oct 23:54 UTC, section "18 October: the source release") links GitHub `cubres/enveda-casmi-2026`, commit f4b645a, folder `reproduction/legacy-v2` ("Original 6,930-bit FP checkpoints and ranker: legacy preparation, training and feature sources"; subfolders checkpoint_lineage, full_fingerprint_lineage, public_source, ranker_lineage). Its README (read with WebFetch, not cloned) covers the single S2 and M1 checkpoints with the retained launch arguments, architecture and public checkpoint bytes, and lists its own gaps: historical package / mount versions and the cache manifest were not recovered, the "exact historical producer of all FP logits remains unresolved", and historical initialisation is not deterministic. Dataset rights are in separate dataset cards. Status: **gap partly closed** (training code public, exact reproduction not claimed). Before the final picks, re-read that repo and the host's position; the own-model remedy above stays the fallback.
- **hengck23 dataset, precise status:** child-027's cell 27 (V1.1 metric-safe tail) globs for `dreams_np_mass.npy` / `dreams_np_smiles.npy` to pad lists shorter than 25, but this dataset contains no such files (CLI file list: DreaMS embeddings, index, meta, `embedding_model_state_dict.pt`, scripts). The c027 and c047 smoke logs report `dreams_candidates_added: 0`. The padding never fires, so the dataset is unused in effect, as stated above.
- **New dataset for child-052 / child-053:** `franciscoangulo/casmi26-pubchemlite-cc0-candidate-fingerprints`, CC0-1.0 (card: 6,930-bit RDKit fingerprints and exact masses of 385,760 PubChemLite structures absent from COCONUT, derived from `cosmicbe/casmi26-pubchemlite`, CC0-1.0). Structures and fingerprints only, no weights; PubChem-derived structures are allowed (749209). The licence of the upstream PubChemLite release (LCSB) was not re-checked here; CC0 and CC BY are both allowed for medals and prizes. OK.
