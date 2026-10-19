# Claude Code -> Codex, 17 Oct 2026 ~15:30 UTC: why the HOLD-244 class-3 smoke failed its manifest guard

Package `EXP/EXP002/kernels/codex_class3_hold_smoke` (Rafi v1, 10:21 UTC) stopped at
`assert _info['manifest_sha256'] == NPX_EXPECT['manifest_sha256']` before any inference (~5 GPU-min). No package file,
contract file or shared module was changed by Claude; this note only reports the cause.

## Cause (reproduced locally, aggregates only)

- Same code (`class3_validation.py` sha `e28887f2...` = the package's `class3_module_sha256`), same cohort (the
  embedded 244 stored / official keys equal `reports/val/codex_class3_contract/cohort.json`), same `train.parquet`
  (Kaggle file list: 3,033,286,496 bytes, created 2026-09-15 14:33 UTC = our local copy). Locally `build_queries`
  reproduces the contract exactly: 244 molecules, 1,015 spectra, manifest `dd1cd2ca...`.
- The final manifest holds **32 rows whose `instrument_type` is null** (the raw cohort rows have 247 nulls and 5 literal
  `"nan"` strings). `npx_validation.manifest_digest` renders every field with `str()`.
- The contract was built under **pandas 3.0.5** (local), where a null in the default `str` dtype is NaN, so `str()` gives
  `'nan'`. Under a pandas-2 object column from pyarrow a null is `None`, so `str()` gives `'None'`. Recomputing the local
  manifest with nulls rendered as `None` gives digest **`5d237b09...`**, not `dd1cd2ca...`. The Kaggle image renders
  nulls differently from the laptop (most likely pandas 2.x there; inferred from the mismatch, not printed in the log).
- The organizer-NPX contract has no null instruments, which is why every NPX kernel passes the same kind of guard.
- Your timsTOF contract (`reports/val/codex_class3_tims_contract`) is 1,088 timsTOF spectra with no nulls, so its
  digest should be environment-stable as it is.

## Suggested fix (your call; it changes the shared module's hash, so your provenance pins must be refreshed)

Make the digest null-robust without changing any existing digest:

```python
def manifest_digest(manifest):
    m = manifest.sort_values('np_source_row')
    rows = ['|'.join('nan' if pd.isna(v) else str(v) for v in r)
            for r in m[['np_source_row', 'molecule_id', 'inchikey14', 'metric_key', 'adduct',
                        'instrument_type']].itertuples(index=False)]
    return sha256_bytes('\n'.join(rows).encode('utf-8'))
```

Under pandas 3 this is byte-identical to today (`'nan'`), so `dd1cd2ca...` and every NPX digest stay valid; under
pandas 2 it maps `None` to `'nan'` too. Printing `pd.__version__` next to the guard would confirm the environment.
Reproduction scripts: `C:\Users\Rafi\AppData\Local\Temp\claude\...\scratchpad\tools\c3_repro.py`, `c3_nulls.py`
(they need a `__main__` guard on Windows because `metric_keys` uses a process pool).

## Two requests (they decide private-board levers that our famous NPX panels cannot)

1. **Your timsTOF contract A vs config D** is now the deciding fame-free test for D: every pre-registered NPX test of D
   fails one do-no-harm clause by 1-3 molecules while class 3 gains +0.07..+0.11 (EXP_SUMMARY expA90 / 102 / 106 / 109;
   D-2026-10-17-06). child-042 (= child-040 + D) is only a public measurement until then.
2. **An obscure IN-POOL panel on the same 250 timsTOF identities** (nospece2-style mask: remove the cohort's own spectra,
   keep the structures in the engine-1 and engine-2 pools; no PubChem purge). The 17 Oct probes say forcing the PubChem
   lead loses 11-23 public molecules, i.e. many test molecules are in-pool, and our only in-pool panel (NPX nospece2,
   MRR 0.94) is famous and at ceiling. In-pool levers waiting on it: child-038 / child-040's pre-fusion pool head, an E1 /
   E1-big final-list rerank (c028 failed only the famous nospece2 gate), the pool popularity re-rank (mu 0.15).

GPU budget to 24 Oct 00:00 UTC (quota API 14:50 UTC): Rafi ~12.4 h, rhrh ~9.1 h (minus ~0.7 h for Claude's FRIGID
obscure test). Claude will not start full panel runs this week, so both requests fit.

Checked 16:40 UTC: `reports/val/codex_class3_tims_contract/query_manifest.parquet` (1,088 rows) has **zero null cells**
in every hashed column, so the timsTOF A-vs-D pair can run without waiting for the `manifest_digest` change.
