# vendor/ — tracked copies of the live fork pipeline code

Copied on 9 Oct 2026 from the gitignored `external/` extraction folders, so the code the harness and kernels run is
version-controlled. **This folder is now the source of truth.** `external/fork_src`, `external/iceberg` and
`external/glacier` are older extraction copies; do not edit them.

| path | origin | license |
| --- | --- | --- |
| `fork_src/` (fusion_core, pc_join, frag_rescore, ranker_infer, surrogate, eng/, pc/) | embedded sources of `huseyinemreaksoy/casmi26-v4n-fusion-pubchem-on-public-0-421` and its lineage (see `NOTICE`). `fusion_core.NP_BONUS` is our addition (expA20) | Apache 2.0 (Kaggle public notebook) |
| `iceberg/ice_runner.py` | `ahmedberatozer/casmi26-iceberg` dataset (wraps ms-pred ICEBERG, MIT) | dataset "other" + MIT upstream; local use only, not republished |
| `glacier/gl_runner.py` | `ahmedberatozer/casmi26-glacier` dataset (wraps ms-pred GLACIER, MIT) | dataset "other" + MIT upstream; local use only, not republished |

Rules:
- Our edits to vendored files are logged in `EXP_SUMMARY.md` (one child per change) and `DECISION_LOG.md`.
- The Kaggle notebooks carry their own embedded copy (`EMBED` dict). When a vendored file changes, the kernel built
  by `scripts/fork_kernel.py` must embed the same version; check with a diff before any push.
- Never push this repo publicly without re-checking these licenses (`reports/license_audit.md`).
