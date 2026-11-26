# Public notebook sweep, 26 Nov 2026 (~07:50 UTC)

18 public notebooks updated 24-25 Nov, most with titles claiming 0.510-0.516, pulled with the official CLI
(`kaggle kernels pull`) and diffed cell by cell against the pinned sources `src_ishankarnick_0509_1124`,
`src_pablodiegoo_0506_1123` and `src_goodpjw_0505_1123` (`tmp/nbpull_1126/make_diffs.py`, not tracked). The diffs were read
by Antigravity (agy, `--effort high`); Claude checked the VT_RULE, AXV and NPF lines against the diffs. Scores are the
"Public Score" on each notebook page, read in the built-in browser.

| notebook | page score | base | functional change vs base (checked lines in bold) |
| --- | ---: | --- | --- |
| govindupadhyay1307 V3 "0.511" | 0.509 | ishankarnick 0.509 | + NPF cell (NP family prior, ranks 2-25, lam 0.35) |
| govindupadhyay1307 V4 "0.512" | unscored | pablodiegoo v30 + VT | NPF, NPX_LAM 0.38, mass-sync sign flip, DUAL_MODE_MAX_PPM 4.5, v80 as 3rd tier scorer |
| govindupadhyay1307 V5 "0.512" | 0.508 | pablodiegoo v30 + VT | V4 + **c1 1.25, fill [2, 10]** + FORMULA rank-2 hedge |
| adityaraj0612 exp334 "0514" | 0.487 | pablodiegoo v30 + VT | ExtLib2 + cross-adduct on, EXTLIB_TAU 0.78 |
| adityaraj0612 exp336 | 0.508 | pablodiegoo v30 + VT | **c1 1.20, fill [2, 10]**, NPF, FORMULA, rule-based rerank of ranks 2-25 |
| jiyuhao1213 v142 "516" | 0.506 | pablodiegoo v30 + VT | **c1 1.15, fill [2, 10]**, NPF, FORMULA, mass-sync changes |
| junlaii v26 full stack | unscored | pablodiegoo v30 + VT | APRIOR lam 0.65 + base-peak intensity term, NPF, FORMULA |
| junlaii v29 vt115 | unscored | pablodiegoo v30 + VT | **c1 1.15, fill [2, 10]**, NPF |
| darkgobelin k192 "515" / ozertuu gold baseline | 0.509 / 0.509 | pablodiegoo v30 + VT | NPX_LAM 0.38 (identical code in both) |
| mathleteutd adduct-gated rank 1 | 0.509 | 0.509 (goodpjw VT + E180X) | **AXV gate: c1 per molecule 1.25 / 1.5 / 2.0 from APRIOR adduct evidence** |
| davinor bg509-gate / -mt2x | 0.505 / 0.505 | ishankarnick 0.509 | PubChem-channel FPNet member swapped to a multi-task FPNet (gated / unconditional 2x) |
| bingruiwoo encoder fusion | 0.459 | heliosli v4 | course-project encoder fusion |
| liuzewen123 vt-np-v17 | 0.129 | standalone | VT + NP-lib lookup with a shift-tolerant spectral index |

Readings:
- The public frontier is still **0.509**; child-116 (0.513) is above every public page.
- Nothing to stack: NPF on the 0.509 notebook = 0.509, the AXV c1 gate = 0.509, the multi-task FPNet = 0.505, ExtLib2 +
  cross-adduct = 0.487.
- Every notebook that made the tier more aggressive at the top (c1 1.15-1.25 with fill [2, 10]) reads 0.506-0.508, below
  0.509. Other changes are mixed in, so this is weak evidence, but it points the same way as child-118 (more tier
  structures at ranks 1-2 lose) and supports child-120's direction (tier never takes rank 1).
