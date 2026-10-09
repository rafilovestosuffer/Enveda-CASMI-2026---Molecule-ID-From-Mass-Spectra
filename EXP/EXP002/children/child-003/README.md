# child-003: v18 fork + PubChem join

- **Parent:** `kernels/c001_v18_fork`, public 0.433.
- **Build:** `python EXP/EXP002/children/child-003/build.py` writes `kernels/c003_pcjoin` (slug `enveda-exp002-c003-pcjoin`).
- **One lever: the PubChem join** (`vendor/fork_src/pc_join.py`, embedded in cell 12, written to `/kaggle/working/ours/pc_join.py`). It uses the same wiring as `kernels/val_fold0np_nospec_fs`:
  - The PubChem-only channel lists 50 structures instead of 25 (`K` of `probe_core2`).
  - On the scoring rerun, molecules whose engine `lib_max` is below 0.7 get the first 50 of that list as extra v1-engine candidates. The public ranker places them like any other candidate. Order is `'first'`: the generator treats injected keys as pool keys.
  - Injected rows keep their PubChem SMILES in the base list.
  - `PC_JOIN_N = 50`, `PC_JOIN_MAX_LIB = 0.7`, `PC_JOIN_ORDER = 'first'`.
- **Unchanged:** the 25-long PubChem list that ICEBERG (`ICE_PC`) and the gated merge / promotion read. It is the first 25 of the deep list, which is the same list v18 produced, because the probe walks the same order and only stops later. Everything else is v18 as it was, plus the RDKit metric pin from `v18_child.py`.
- **Fallback (scoring rerun):** each failure falls back to v18 behaviour.
  - Join setup fails: the v18 engine runs.
  - Record building fails for a molecule: that molecule gets no injection.
  - A joined engine run fails: the molecule is re-run without injection.
  - The K line is not found: the join is off.
- **Commit run:** the 12 smoke molecules are library hits, so all of them are joined without the gate. Any join error raises, so a bug fails the commit before a submit.
- **Evidence:**
  - Single-submission lineage (`external/public_nb/senanuretin__casmi26-val-testlike`, v4n-0.421 line): the PubChem join is worth +0.011 LB, with N 50 and max lib 0.7.
  - That lineage, and our validation kernels, ran the PubChem channel with the popularity prior off (`PC_POP_LAM = 0`). v18 orders the PubChem list with the v17 popularity prior (z(f.z) + 0.25 pop), so the 50 injected structures here are not the same set as in the evidence.
- **Expected effect:** the pool-absent / dbdrop class (truth not in the pool, low `lib_max`). Library hits (`lib_max >= 0.7`) are unchanged.
- **Runtime:**
  - Validation `val-fold0np-nospec-fs`: base lists took 1554 s for 244 molecules, with 165 joined and 8197 injected rows.
  - v18 commit without the join: about 3.8 s per molecule. That gives roughly +4 s per joined molecule.
  - Hidden test (about 400 molecules): +15 to 30 min for the base lists. Add a few minutes for the deeper PubChem list, and some more ICEBERG / GLACIER work, which their budgets cap.
  - Total: about 4.3 to 4.7 h of the 9 h limit.
  - There is no no-join validation log on the same molecules, so the per-molecule baseline is an estimate.

Result: (pending)
