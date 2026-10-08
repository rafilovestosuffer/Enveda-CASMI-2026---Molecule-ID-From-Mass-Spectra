# EXP002 — forked public pipeline + own levers (from 8 Oct 2026)

Strategy: `docs/STRATEGY.md`. Results log: `EXP_SUMMARY.md` (expA16 onward). Terms: `GLOSSARY.md`.
Pipeline code lives in `vendor/fork_src` (tracked); kernels embed their own copy.

## kernels/ (Kaggle ids are `rafiurrahman01/<id>`)

| dir | Kaggle id | purpose | state |
| --- | --- | --- | --- |
| `c001_v18_fork` | `enveda-exp002-c001-v18-fork` | unchanged v18 sovereign-zenith fork; the public calibration point | v1 submitted twice, public **0.433** (refs 56947135, 56953707) |
| `val_fold0np_join50` | `enveda-exp002-val-fold0np-join50` | fold-safe fold0_np validation (nospec class), PubChem join 50 | done: MRR@25 0.538; ICE/GL failed to install |
| `val_fold0np_join0` | `enveda-exp002-val-fold0np-join0` | same, no join, no popularity, has the cp313 preseed | built |
| `val_fold0np_fwd` | `enveda-exp002-val-fold0np-fwd` | join50 setup with ICE/GL actually installed (preseed), α 0.6. Main ranker is fold-safe. PubChem channel is still public A+B | v1 pushed 9 Oct, running |
| `val_fold0np_nospec_fs` | `enveda-exp002-val-fold0np-nospec-fs` | same nospec slice, PubChem channel on the fold-safe checkpoint (`PC_FOLDSAFE`) | built, not pushed |
| `val_fold0np_dbdrop` | `enveda-exp002-val-fold0np-dbdrop` | same 244 molecules, structure treated as absent from the pool, fold-safe PubChem channel. Replay with `--drop-truth` | built, not pushed |
| `val_fold0np_lib` | `enveda-exp002-val-fold0np-lib` | same molecules, only `enveda-np-examples` spectra hidden; other libraries stay. Fold-safe PubChem channel | built, not pushed |

## children/

One folder per change from 9 Oct: `children/child-NNN/` with `README.md` (one change, hypothesis, expected class
effect), `config.json` (knobs or patch json), and `result.json` (harness output per class + mix, CI vs parent).

## other folders

| path | what |
| --- | --- |
| `harness/` | panel-mode studies (expA17–A19). **Leaky** (fpnet-full1 panel), kept for history only. `calibration_pairs.json` holds the LB↔harness pairs |
| `variants/` | knob ladders for `npx_harness.py` (`fusion_ladder.json`, `fuse_alpha.json`) |
| `patches/` | patch json applied by `scripts/fork_kernel.py` to build validation kernels (`val_fold0np.py` writes them) |
| `hard_window.py`, `train_fpnet_hardneg.py` | FPNet hard-negative trainer. **Killed** (expA21): do not spend GPU on it |
