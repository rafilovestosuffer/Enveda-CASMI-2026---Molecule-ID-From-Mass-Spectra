# Pick A stack: generating code for every input (25 Nov 2026)

Scope: child-117 (`rafiurrahman01/enveda-exp002-c117-ownlp`) and child-118 (`rafiurrahman01/enveda-exp002-c118-vtmf`),
the compliant successors of child-116 (public 0.513). Host rules that apply:

- 753662 (4 + 11 Nov): weights and intermediate files need public generating code, or the solution may be disqualified.
- 22 Nov (753502 / 753775 / 753900 / 756893): one disqualified pick does not remove the other, but the leaderboard
  reflects only eligible submissions; bit-identical reproduction is not required within a reasonable performance delta;
  own retrained weights and rebuilt tables are allowed with code.

## Inputs and their generating code

| Input (Kaggle source) | What it is | Generating code | Status |
| --- | --- | --- | --- |
| ishankarnick/casmi26-vt0 | 47.7M one-step derive.py products of the v2 pool | `EXP/EXP002/vtregen/vt_regen_shard.py` (ours): all published product hashes recovered (100 %); filter = product-mass window | covered |
| vt_lp_own.npy (kernel output `rafiurrahman01/g-enveda-vtlp-vtlp-train-1125-2025-s0`) | own virtual-tier prior replacing ishankarnick/casmi26-vtlp | `EXP/EXP002/vtlp/vtlp_pos_shard.py` (stage A, dataset `rafiurrahman01/enveda-vtlp-pos`) + `EXP/EXP002/vtlp/vtlp_train.py` (stage B) | covered (ours) |
| samartalwar/casmi-2026-spectral-library-massbankharmonized | MassBank MS/MS library, 139,744 spectra | `EXP/EXP002/compliance/massbank/massbank_rebuild.py` (ours): 139,744 / 139,744 rows identical at MassBank-data commit befc8a1e (7 Aug 2026), D-2026-11-25-05 | covered (exact) |
| taeyangg4/casmi26-extlib-gnps-full | ExtLib overlay reference spectra, 198,581 rows | `EXP/EXP002/compliance/extlib/extlib_rebuild.py` (ours), GNPS library MGFs + MassBank-data; local test on partition 6: 9,542 / 9,542 identical, choice rule = first spectrum per (InChIKey-14, adduct) | full run pending |
| bgunshui/casmi26-scorer-v2-model | spectrum-structure scorer (VT re-order weight 0.125; pipeline blend) | public Saner kit (sanpier/catalogue-experiment-saner train code) + the shipped `config_used.json`, competition train.parquet only; our retrain with that recipe (expA191, D-2026-11-03-05) passed its guard (member - A >= -0.005) | covered by recipe + retrain |
| ishankarnick/casmi-scorer-x1full | second VT scorer (weight 0.375) | bgunshui's public training notebook (same kit), trained on train.parquet | covered (public code) |
| sanpier/casmi-spectrum-model-v1, sanpier/catalogue-experiment-saner | spectrum model + kit | train.py shipped in the datasets | covered |
| dmitriigluzdov/* (attributed v4g reproduction assets, fold-safe FPNet, NP knowledge table, NP panel benchmark, PubChem popularity prior) | frozen pipeline assets, FPNets, NP tables, popularity prior | code shipped or linked in each dataset; popularity prior allowed (750461, 760328) | covered |
| deepernet/casmi26-c3gen | one-step products used by g2m | code shipped | covered |
| taeyangg4/casmi26-fr3to25-clean | FR 3-25 cell assets | code shipped | covered |
| popwenman/casmi26-scorer-train-v80 (kernel) | scorer training notebook | the kernel is the code | covered |
| rafiurrahman01/enveda-exp223-gen100m-index (kernel) | RNN candidate index for g2m (Tay et al. 2023 model, CC) | our kernel | covered (ours) |
| metric/rdkit-2026-3-3-wheel | RDKit wheel | software | n/a |

## Still to close

1. ExtLib rebuild full run (`E:\runs\enveda-compliance\extlib-rebuild-1125-2244-s0`): pass = >= 99 % of published rows rebuilt
   from the record with the same id with identical arrays; plus the MULTIPLEX group filter (which (InChIKey-14, adduct)
   groups were left out) explained.
2. Before final selection (14 Dec): re-run the host-rule check on any input added after 25 Nov.
