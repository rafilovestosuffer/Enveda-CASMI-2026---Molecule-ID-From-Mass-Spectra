# child-001: v18 fork with a different engine-2 fusion weight (ALPHA)

- **Parent:** `kernels/c001_v18_fork`, public **0.433** (refs 56947135, 56953707).
- **Change:** `ALPHA, KRR = 0.6, 3.0` → `ALPHA = a`. Nothing else changes.
- **Hypothesis:** engine-2 RRF fusion overrides correct engine-1 rank-1 hits when no reference spectrum exists.
  - expA24 measured this on fold0_np: α 0 gives +0.228 (95% CI +0.195 to +0.262).
  - That run had empty forward-model scores, and its PubChem channel used the public A+B models, which are leaky (D-2026-10-09-07).
- **Expected class effect:** nospec goes up. lib is unknown, because fusion may help when other-library spectra exist. dbdrop should be roughly flat.
- **α is picked by** the stages replay of `val_fold0np_nospec_fs`, which has forward models and a fold-safe PubChem channel, over α ∈ {0, 0.2, 0.4, 0.6}.
  - If ICE/GLACIER reverse the expA24 result, this child is not submitted.
- **Calibration role:** this is a one-knob pair against 0.433, and the first point for the class-mix fit (D-2026-10-09-09).
- **Build:** `python EXP/EXP002/children/child-001/build.py <alpha>`. Built, not pushed: `kernels/c001a_alpha0p0`, `c001a_alpha0p2`, and `c001a_alpha0p4`.
- **Submit:** only after the forward-model replay and `scripts/submit_gate.py`. The forward kernel is still running, so this is not submitted yet.

Result: (pending)
