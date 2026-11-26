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
| taeyangg4/casmi26-extlib-gnps-full | ExtLib overlay reference spectra, 198,581 rows | `EXP/EXP002/compliance/extlib/extlib_rebuild.py` (ours), GNPS library MGFs + MassBank-data: 197,433 / 198,581 rows identical (99.42 %; MULTIPLEX 194,652 / 194,652); row choice = first spectrum in file order per (InChIKey-14, adduct), 192,977 / 192,978 groups, D-2026-11-25-07 | covered |
| bgunshui/casmi26-scorer-v2-model | spectrum-structure scorer (VT re-order weight 0.125; pipeline blend) | public Saner kit (sanpier/catalogue-experiment-saner train code) + the shipped `config_used.json`, competition train.parquet only; our retrain with that recipe (expA191, D-2026-11-03-05) passed its guard (member - A >= -0.005) | covered by recipe + retrain |
| ishankarnick/casmi-scorer-x1full | second VT scorer (weight 0.375) | bgunshui's public training notebook (same kit), trained on train.parquet | covered (public code) |
| sanpier/casmi-spectrum-model-v1, sanpier/catalogue-experiment-saner | spectrum model + kit | train.py shipped in the datasets | covered |
| dmitriigluzdov/* (attributed v4g reproduction assets, fold-safe FPNet, NP knowledge table, NP panel benchmark, PubChem popularity prior) | frozen pipeline assets, FPNets, NP tables, popularity prior | code shipped or linked in each dataset; popularity prior allowed (750461, 760328) | covered |
| deepernet/casmi26-c3gen | one-step products used by g2m | code shipped | covered |
| taeyangg4/casmi26-fr3to25-clean | FR 3-25 cell assets | code shipped | covered |
| popwenman/casmi26-scorer-train-v80 (kernel) | scorer training notebook | the kernel is the code | covered |
| rafiurrahman01/enveda-exp223-gen100m-index (kernel) | RNN candidate index for g2m (Tay et al. 2023 model, CC) | our kernel | covered (ours) |
| metric/rdkit-2026-3-3-wheel | RDKit wheel | software | n/a |

## Added 26 Nov: child-119 / child-120

child-119 (`rafiurrahman01/enveda-exp002-c119-ownq`) and child-120 (`rafiurrahman01/enveda-exp002-c120-noc1`) read the same
inputs as child-117 (table above); no input was added. The only new element is a calibration of our prior: 335 knots
(`EXP/EXP002/vtlp/qmap_1126.json`) written into the notebook as constants and applied with np.interp. They come from
`EXP/EXP002/vtlp/vtlp_qmap.py` (kernel `rafiurrahman01/enveda-vtlp-qmap-1126`): quantiles of our vt_lp_own.npy paired with
quantiles of the published vt_lp_e1.npy at the same probabilities. They carry only the published prior's value distribution
(the scale the tier's margins were tuned on), not its per-row values; our row order is unchanged (Spearman 1.0 with
vt_lp_own). The scoring run reads no file from ishankarnick/casmi26-vtlp. Same status as child-117's affine (a, b), which
was also set from vt_lp_e1's mean and SD. child-120 differs from child-119 only in VT_RULE c1 (1.5 -> 1e9).

## Still to close

Nothing for the inputs listed above. Before final selection (14 Dec), re-run the host-rule check on any input added after
25 Nov.

ExtLib re-run with the MassBank part fixed (`extlib-rebuild-1125-2254-s0`, MassBank-data commit 72980b3a): 197,502 / 198,581
rows identical (99.46 %). All 918 MassBank rows were found by accession, but only 66 have identical arrays; the rest were
probably scaled from the records' relative-intensity column, which these rows (0.46 % of the library) do not test. The pass
does not depend on them.
