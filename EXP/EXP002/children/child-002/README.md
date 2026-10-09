# child-002: v18 fork + E1 fine-tuned GLACIER on all test adducts

- **Parent:** `kernels/c001_v18_fork`, public 0.433.
- **One lever:**
  - `GL_PKG` → `rafiurrahman01/enveda-glacier-ft`, the timsTOF fine-tune (expA31).
  - Drop the v29 `[M+H]+ only` GLACIER filter, because the fine-tuned runner covers every test adduct, negative mode included.
- **Builds:**
  - `kernels/c002_glft_a0p6`: parent's α 0.6, a pure E1 test.
  - `kernels/c002_glft_a0p0`: stacked on child-001's α 0.
- **Also in both:** the metric RDKit wheel is chosen by name and asserted (`v18_child.py`). v18 relied on glob order.
- **Evidence before any submit:** `val_fold0np_nospec_fs_glft` vs `val_fold0np_nospec_fs` on the same 244 molecules, by stages replay. Submit only if the paired CI is above 0.
- **Calibration role:**
  - The pure E1 test is `c002_glft_a0p6`, paired against 0.433.
  - If child-001 (α 0) beats 0.433, submit `c002_glft_a0p0` instead and pair it against child-001.

Result: (pending)
