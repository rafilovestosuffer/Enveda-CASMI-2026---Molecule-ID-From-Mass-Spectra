# EXP002 children

`child-NNN/` = exactly one change against its parent. Required files:

- `README.md`: parent, the one change, the hypothesis, which class (lib / nospec / dbdrop) it should move
- `config.json`: the knob dict or the patch json
- `result.json`: `npx_harness.py` output (per-class MRR@25, top-1, paired-bootstrap delta and 95% CI vs parent, mix score)

Keep or kill on the mix-weighted harness with all three classes reported. Then add one row to `EXP_SUMMARY.md`.
