"""Patch EXP/EXP002/children/probes/build_lean_v12.py (25 Oct): run each molecule's generation in a forked worker (crash isolation,
600 s alarm, 4 workers), compute the same features in V0 and V2, add a __NMOL__ placeholder for diagnostic runs."""
from pathlib import Path

p = Path('EXP/EXP002/children/probes/build_lean_v12.py')
t = p.read_text(encoding='utf-8')
a = t.index("_vrows, _vstat = {}, dict(molecules=0, with_cands=0, cands=0, parents_spec=0, parents_ms2=0, logits_failed=0)\n")
b = t.index("_lss = pd.read_csv(os.path.join(COMP, 'sample_submission.csv'), dtype=str, keep_default_na=False)\n")
NEW = (Path('tmp/v12_fork_loop.py.txt').read_text(encoding='utf-8'))
t = t[:a] + NEW + t[b:]
old_rep = 'lean["cells"].append(mk(V_CELL.replace("__RANK__", "R2" if CFG == "V2" else "r2b").replace("__CFG__", CFG)))'
assert t.count(old_rep) == 1
t = t.replace(old_rep, 'NMOL = sys.argv[2] if len(sys.argv) > 2 else "0"\n'
              'lean["cells"].append(mk(V_CELL.replace("__RANK__", "R2" if CFG == "V2" else "r2b").replace("__CFG__", CFG).replace("__NMOL__", NMOL)))')
p.write_text(t, encoding='utf-8')
print('patched', len(t))
