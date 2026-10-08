# Public GNPS OOF error analysis (child-002 → child-003)

Not a competition / leaderboard score. `userHasEntered=False`. No SMILES or peak lists.

Protocol: leave-InChIKey14-out on the public GNPS slice (**4004** spectra, **1463** InChIKey14). **Stratified 400** queries (polarity × precursor-mz quartile, seed 17, one spectrum per compound). Match is InChIKey14. ChEBI isomer extras allowed; spectral identity of the held-out compound is blocked.

## Entry

`kaggle competitions list -s CASMI -v`: **userHasEntered=False**. Field size **268** teams (not a rank). No train download. No freeze confirm. No submit.

## Child-002 fusion baseline

| metric | value |
| --- | --- |
| MRR@25 | **0.172** |
| hit (rank ≤ 25) | 170 / 400 (**42.5%**) |
| miss | 230 / 400 (**57.5%**) |

All eight fusion weightings had tied at 0.172. Overlapping flag: **0 / 400** queries had any MS2 neighbor with modified-cosine > 0, so spectral / fingerprint weights were inert on this OOF. Every query with **formula OK and true SMILES in the isomer index** was a hit (170 / 170).

## Exclusive miss buckets (of 400 queries)

| bucket | n | % of 400 | % of 230 misses |
| --- | --- | --- | --- |
| hit | 170 | 42.5 | — |
| **wrong_formula** | **108** | **27.0** | **47.0** |
| formula_ok_not_in_isomer_index | 64 | 16.0 | 27.8 |
| formula_ppm_miss (>10 ppm vs labeled adduct) | 32 | 8.0 | 13.9 |
| formula_bounds_overflow (C/H/N/O/P/S caps) | 10 | 2.5 | 4.3 |
| formula_enum_empty | 7 | 1.8 | 3.0 |
| unrecognized_adduct (`[M+2H]` only) | 6 | 1.5 | 2.6 |
| formula_truncated_max_results | 3 | 0.8 | 1.3 |
| formula_ok_in_index_poor_rank | 0 | 0.0 | 0.0 |
| ms2_window_empty (exclusive) | 0 | 0.0 | 0.0 |

Overlapping flags (of 400): formula OK 58.5%; in isomer index 49.2%; in ranked candidates 42.5%; ppm > 10 8.2%; bounds overflow 2.8%; unrecognized adduct 1.5%.

## Wrong-formula sub-mix (108 exclusive)

| sub | n | % of 108 |
| --- | --- | --- |
| **non-CHNOPS true formula** (RDKit formula has extra elements) | **104** | **96.3** |
| CHNOPS parse fail | 2 | 1.9 |
| implausible_true (RDBE / SENIOR / N-rule / ratios) | 2 | 1.9 |
| recovered by trying a different |z|=1 adduct | 0 | 0.0 |

Extra-element counts among those 104 (a molecule can have more than one): **Cl 74**, **F 29**, **Br 6**, I 2, B 2, K 1, Na 1, Se 1.

Largest bucket support: extend H01 enum from CHNOPS-only to **F/Cl/Br** (tight bounds F≤6, Cl≤4, Br≤2) and rebuild the **local** ChEBI parquet so halogenated formulas are lookup keys. Not extra adducts, not looser ppm, not entropy, not neighbor *k*, not C/H/N/O/P/S count caps. Did not re-fetch ChEBI/GNPS.

## One fix (child-003) and after

| | before | after |
| --- | --- | --- |
| MRR@25 | 0.172 | **0.241** |
| isomer index | 24,916 compounds / 12,735 formulas | 27,461 / 15,007 (local SDF rebuild, 88.8 s) |
| keep_or_kill | — | **keep** |

Same 400-query protocol. Identity-in-library tests remain green. Residual misses after this fix were not fully re-bucketed in this turn (kill switch); the remaining large hole is still **formula OK but SMILES not in the ChEBI slice** (was 16% of 400) plus ppm / bounds / `[M+2H]`.

## One fix (child-004) — expand isomer index

`kaggle competitions list -s CASMI -v` (2026-09-17, tenth re-check): **userHasEntered=False**. Field size **268** teams (not a rank). No train download. No freeze confirm. No submit.

One fix only: ChEBI **all-star lite** SDF (`chebi_lite.sdf.gz`, 67,490,905 bytes, CC BY 4.0). Parse **capped** at 240 s (44,041 parents → 34,135 unique). That prefix is not a 3-star superset, so the parquet is the **union** of child-003 3-star (first) plus the capped all-star extras. Index **27,461 → 39,958** compounds / **15,007 → 20,654** formulas. Halogen enum and fusion weights unchanged.

| | before (child-003 3-star) | after (union) |
| --- | --- | --- |
| MRR@25 | 0.241 | **0.263** |
| formula OK, not in index (overlapping, % of 400) | 69 / **17.2%** | 44 / **11.0%** |
| exclusive miss formula-ok-not-in-index | 16.0% of 400 / 27.8% of misses (child-002 bucket; child-003 not re-bucketed) | 44 / **11.0%** of 400 / **22.3%** of 197 misses |
| hits | — | 203 / 400 |
| keep_or_kill | — | **keep** |

Child-002's 16% / 27.8% was pre-halogen. On the child-003 3-star index with F/Cl/Br enum held fixed, overlapping formula-OK-not-in-index is **17.2%** of 400 (more formulas now enumerate). After the index expansion it is **11.0%**, and every one of those 44 was a miss (exclusive bucket matches overlapping).
