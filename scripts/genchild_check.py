"""genchild commit checks (copied from research-score-improvement-915e07/scripts/genchild_chain_wt.sh, 30 Nov 2026) as a
stand-alone script. usage: python scripts/genchild_check.py DIR REFDIR TAG VARIANT SLUG FRAG [--lists-advisory]
--lists-advisory: the lists_same >= 0.97 item is reported, not failed (a different base pipeline, D-2026-11-30-02)."""
import json, sys
import pandas as pd
d, ref, tag, var, slug, frag = sys.argv[1:7]
adv = '--lists-advisory' in sys.argv
want_frag = (frag == '1') if frag in ('0', '1') else ('genmf' in slug)
bad, info = [], {}
try:
    rd = lambda f: pd.read_csv(f, dtype=str, keep_default_na=False)
    s, r = rd(f'{d}/submission.csv'), rd(f'{ref}/submission.csv')
    a = json.load(open(f'{d}/gens_audit.json'))
    if list(s.columns) != ['molecule_id', 'smiles']: bad.append(f'columns {list(s.columns)}')
    if len(s) != 400 or s.molecule_id.nunique() != 400: bad.append(f'rows {len(s)}')
    if s.molecule_id.tolist() != r.molecule_id.tolist(): bad.append('molecule order differs from the reference')
    L, R = s.smiles.str.split(';'), r.smiles.str.split(';')
    if L.map(len).min() < 1 or L.map(len).max() > 25: bad.append('list length')
    same = sum(x == y for x, y in zip(L, R)) / len(s)
    if same < 0.97 and not adv: bad.append(f'lists equal to the reference commit lists only {same:.3f}')
    if 'status' in a: bad.append(f"cell failed: {a.get('status')}")
    if a.get('variant') != var or a.get('molecules') != 400: bad.append(f"audit variant/molecules {a.get('variant')}/{a.get('molecules')}")
    if a.get('rdkit') != '2026.03.3' or a.get('topk') != 500 or a.get('beta') != 0.25: bad.append(f"rdkit/topk/beta {a.get('rdkit')}/{a.get('topk')}/{a.get('beta')}")
    sm = a.get('smoke') or {}
    dg = sm.get('diag') or {}
    if dg.get('models', 0) < 2 or sm.get('molecules', 0) < 1 or sm.get('finite_share', 0) < 0.9: bad.append(f'smoke {sm}')
    if var.startswith('g2m') and (a.get('gen_smoke') or {}).get('products', 0) < 1: bad.append(f"gen-M smoke made no products {a.get('gen_smoke')}")
    if a.get('frag') != want_frag: bad.append(f"MetFrag flag {a.get('frag')} does not match the expected {want_frag}")
    if want_frag and ((a.get('gen_smoke') or {}).get('frag_head', 0) < 1 or (a.get('gen_smoke') or {}).get('frag_errors')): bad.append(f"MetFrag smoke {a.get('gen_smoke')}")
    info = {k: a.get(k) for k in ('variant', 'k', 'frag', 'n_ins', 'with_formula', 'requested', 'chosen', 'inserted', 'inserted_items', 'arb_fired',
                                  'gen_smoke', 'seconds', 'smoke', 'left_s_before_smoke')}
    info['lists_same'] = round(same, 4)
except Exception as e:
    bad.append(repr(e)[:200])
json.dump(info, open(f'{d}/{tag}_check.json', 'w'))
print(('OK ' if not bad else 'BAD ' + '; '.join(bad) + ' ') + json.dumps(info))
