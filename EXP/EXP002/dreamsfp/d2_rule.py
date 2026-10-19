"""Apply D-2026-10-19-10 to the D2 evaluation: (i) D-2026-10-19-03 on (A+B+D2) vs (A+B); (ii) mean clean-set difference
(A+B+D2) - (A+B+fe_D) > 0; (iii) NPX PubChem windows with popularity: (A+B+D2) - (A+B) CI90 upper bound >= 0.

    .venv/Scripts/python.exe EXP/EXP002/dreamsfp/d2_rule.py
Inputs: reports/val/dfp-eval-d2/dfp_out (d2_eval_*.parquet), reports/val/dfp-eval-fed20k/dfp_out (fed20k_eval_*.parquet),
reports/val/dfp-pcwin-d2/dfp_out/pcwin_eval.json. Output: reports/val/dfp-eval-d2/d2_rule.json.
"""
import json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import analyze_eval as AE  # noqa: E402

D2 = ROOT / 'reports/val/dfp-eval-d2/dfp_out'
FE = ROOT / 'reports/val/dfp-eval-fed20k/dfp_out'
PW = ROOT / 'reports/val/dfp-pcwin-d2/dfp_out/pcwin_eval.json'
ab = AE.load(D2 / 'd2_eval_A+B.parquet'); abd = AE.load(D2 / 'd2_eval_A+B+ours.parquet')
abf = AE.load(FE / 'fed20k_eval_A+B+ours.parquet')
r1 = AE.rule(ab, abd)
r2 = AE.rule(abf, abd)                       # base = A+B+fe_D, cand = A+B+D2 (same frozen query sets)
out = dict(i_d2_vs_ab=r1, ii_d2_vs_fed=dict(mean_clean_diff=r2['mean_clean_diff'], ci90=r2['ci90'],
                                             per_set={k: round(v['diff'], 4) for k, v in r2['per_set'].items()}))
iii = None
if PW.exists():
    pw = json.loads(PW.read_text())
    iii = pw['paired'].get('A+B+ours|fp+pop0.25 - A+B|fp+pop0.25')
    out['pcwin_fp_only'] = pw['paired'].get('A+B+ours|fp_only - A+B|fp_only')
out['iii_pcwin'] = iii
ok_i = r1['adopt']; ok_ii = r2['mean_clean_diff'] > 0
out['pass_i'] = ok_i; out['pass_ii'] = ok_ii
out['pass_iii'] = None if iii is None else bool(iii['ci90'][1] >= 0)
out['replace_fed20k'] = bool(ok_i and ok_ii and out['pass_iii'])
(ROOT / 'reports/val/dfp-eval-d2').mkdir(parents=True, exist_ok=True)
(ROOT / 'reports/val/dfp-eval-d2/d2_rule.json').write_text(json.dumps(out, indent=1, default=float))
print(json.dumps(out, indent=1, default=float))
