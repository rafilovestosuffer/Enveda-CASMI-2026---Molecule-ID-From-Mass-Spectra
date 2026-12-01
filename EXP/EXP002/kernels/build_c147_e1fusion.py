"""child-147 / child-148 (expA234 PASS branch, own D-entry before any number): E1 as the fusion's third re-scorer.

  child-147 = child-146 + E1 (rafiurrahman01/enveda-glacier-ft, our timsTOF GLACIER fine-tune) in the 0.514 block's fusion cell
  child-148 = child-145 (eligible twin) + the same change
Changes to the fusion cell only (exact-string patches, each asserted once):
  1. the public GLACIER package lookup skips enveda-glacier-ft (its path also contains 'glacier'); E1's package is found
     by the dataset name
  2. after the ICE / GL runs: E1 runs through the public gl_fuse.run_gl with E1's own runner on ALL mapped spectra
     (build_ice_input covered_only=False; the E1 runner scores negative mode too), budget from the cell's session guard
     (_fw_budget(1500)); any failure or a skipped run leaves E1 out (= the child-146 / child-145 order)
  3. rerank_multi gets E1 as a third score dict; lams = expA234's E* (--lams)
  3b. library guard (D-2026-12-01-13): E1 is left out (= the block's ICE + GL fusion) for molecules whose pipeline
     library_max >= 0.8 (frozen_candidate_evidence.parquet, as g2m's gate reads it) or whose rank 1 was set by the external-
     library overlay (rank 1 of submission_pre_apex_extlib.csv != rank 1 of submission_pre_aprior.csv; the cells between
     touch ranks 3-25 only); if either file cannot be read, E1 is left out for every molecule
  3c. (D-2026-12-01-14, v2) submission_pre_aprior.csv exists only when the aprior cell changed a list; when it is missing,
     the reference is the submission as the fusion cell reads it (every rank 1 changed since the external-library cell is
     guarded: a superset, never fewer guarded molecules). The evidence file and submission_pre_apex_extlib.csv stay required.
  4. the commit-only cleanup also removes e1_work
  5. for the push limit the fusion cell's comments are stripped (AST-checked against the patched cell); if still within
     2.5 KB of the limit, also the NNET and UNIQ cells' comments (AST-checked)
metadata: + dataset rafiurrahman01/enveda-glacier-ft (account 1). usage: python build_c147_e1fusion.py --lams 0.3333 0.3333 0.3333
"""
import argparse
import ast
import hashlib
import io
import json
import shutil
import tokenize
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIMIT = 1_048_576
FUSION_HEAD = '# ===== Forward MS/MS Isomer Fusion v2: ICEBERG 2.1 + GLACIER'
BASES = {'enveda-exp002-c146-icegl514-g2mpre': ('d486b90c91b2af95b931c749fc625a57bcf2b07d433a36d52fee8db49b80d533', 'enveda-exp002-c147-icegl514-e1', 147),
         'enveda-exp002-c145-icegl514-ownq': ('2dbdb95a15894749e6c673ca27f58e314cfa66d5a13fff5eb1c85ddca0680929', 'enveda-exp002-c148-icegl514-e1-ownq', 148)}

ap = argparse.ArgumentParser()
ap.add_argument('--lams', nargs=3, type=float, required=True)
ap.add_argument('--did', default='D-2026-12-01-14')
ap.add_argument('--nums', nargs=2, type=int, default=[147, 148])   # child numbers of the c146-based and c145-based builds
ap.add_argument('--suffix', default='e1')                            # slug suffix (child-149 / -150: e1w3)
ap.add_argument('--e1-first', action='store_true')   # D-2026-12-01-20: E1 runs before ICE / GL (the session guard then cuts ICE / GL, not E1)
a = ap.parse_args()
L = [round(x, 4) for x in a.lams]
BASES = {b: (sha, f'enveda-exp002-c{n}-icegl514-{a.suffix}' + ('-ownq' if 'ownq' in b else ''), n)
         for (b, (sha, _s, _n)), n in zip(BASES.items(), a.nums)}

P1_OLD = "_gl_hits = sorted([p for p in Path('/kaggle/input').rglob('gl_runner.py') if 'glacier' in str(p).lower()], key=lambda p: len(str(p)))"
P1_NEW = ("_gl_hits = sorted([p for p in Path('/kaggle/input').rglob('gl_runner.py') if 'glacier' in str(p).lower() and 'enveda-glacier-ft' not in str(p)], key=lambda p: len(str(p)))\n"
          "    _e1_hits = sorted([p for p in Path('/kaggle/input').rglob('gl_runner.py') if 'enveda-glacier-ft' in str(p)], key=lambda p: len(str(p)))")
P2_OLD = """            if not isinstance(_ice_out, dict):
                _ice_out = {}"""
P2_NEW = """            _e1_out = {}
            if _e1_hits:
                try:
                    _e1_items = _ice_fuse.build_ice_input(_test_df, _cands_by_mid, covered_only=False)
                    _b, _g = _fw_budget(1500.0)
                    if _b >= 120.0:
                        _e1_out = _gl_fuse.run_gl(str(_e1_hits[0].parent), _e1_items, workdir='/kaggle/working/e1_work', device=_dev, budget_s=_b, site=_FW_SITE, wheels=os.path.join(_ice_pkg, 'wheels'), grace_s=_g)
                        _FW['e1'] = dict(budget=round(_b), molecules=len(_e1_items), meta=_fw_meta('/kaggle/working/e1_work', 'gl_out.json'))
                    else:
                        _FW['e1'] = 'skipped: session guard'
                except Exception as _e:
                    _e1_out, _FW['e1'] = {}, f'failed ({type(_e).__name__}): {str(_e)[:160]}'
            else:
                _FW['e1'] = 'E1 package not attached'
            if not isinstance(_e1_out, dict):
                _e1_out = {}
            _FW['e1_mols'] = sum(1 for v in _e1_out.values() if isinstance(v, dict) and any(x is not None for x in v.values()))
            print(f"E1 finished (e1={len(_e1_out)}, scored {_FW['e1_mols']})", flush=True)
            if not isinstance(_ice_out, dict):
                _ice_out = {}"""
P2E_OLD = "            _dev = 'cuda' if torch.cuda.is_available() else 'cpu'" + chr(10)
P2E_NEW = P2E_OLD + P2_NEW[:P2_NEW.index('            if not isinstance(_ice_out, dict):')]
if a.e1_first:   # E1 block after the device line instead of after ICE / GL; the ICE / GL code is unchanged
    P2_OLD, P2_NEW = P2E_OLD, P2E_NEW
P25_OLD = """            _new_preds, _n_reranked, _n_r1_moved = [], 0, 0"""
P25_NEW = """            _e1_guard = set()
            try:
                _ev = pd.read_parquet(Path(ROOT) / 'frozen_candidate_evidence.parquet', columns=['molecule_id', 'library_max'])
                _e1_guard |= {str(m) for m, v in _ev.groupby('molecule_id', sort=False)['library_max'].max().items() if float(v) >= 0.8}
                _n_lib = len(_e1_guard)
                _pa = pd.read_csv(Path(ROOT) / 'submission_pre_apex_extlib.csv', dtype=str, keep_default_na=False)
                _pbp = Path(ROOT) / 'submission_pre_aprior.csv'
                _pb = pd.read_csv(_pbp, dtype=str, keep_default_na=False) if _pbp.exists() else _sub_df
                _ca, _cb = ('smiles' if 'smiles' in _pa.columns else 'predicted_smiles'), ('smiles' if 'smiles' in _pb.columns else 'predicted_smiles')
                _ra = {str(m): re.split('[; ]', s)[0] for m, s in zip(_pa.molecule_id, _pa[_ca])}
                _rb = {str(m): re.split('[; ]', s)[0] for m, s in zip(_pb.molecule_id, _pb[_cb])}
                assert len(_ra) == len(_rb) == len(_sub_df)
                _e1_guard |= {m for m in _rb if _ra.get(m) != _rb[m]}
                _FW['e1_guard'] = dict(library=_n_lib, total=len(_e1_guard), ref='pre_aprior' if _pbp.exists() else 'current')
            except Exception as _e:
                _e1_guard, _FW['e1_guard'] = None, f'unavailable ({type(_e).__name__}): E1 off for every molecule'
            _n_e1_used = 0
            _new_preds, _n_reranked, _n_r1_moved = [], 0, 0"""
P3_OLD = """                _ice_m, _gl_m = _ice_out.get(_mid, {}), _gl_out.get(_mid, {})
                _order = _gl_fuse.rerank_multi(_top25, None, _base_scores, _fms,
                                               [_ice_m if isinstance(_ice_m, dict) else {}, _gl_m if isinstance(_gl_m, dict) else {}],
                                               [0.5, 0.5], top_n=25, min_covered=2)"""
P3_NEW = f"""                _ice_m, _gl_m, _e1_m = _ice_out.get(_mid, {{}}), _gl_out.get(_mid, {{}}), _e1_out.get(_mid, {{}})
                if _e1_guard is None or _mid in _e1_guard:   # library-confident molecule (or guard unknown): the block's ICE + GL fusion
                    _e1_m = {{}}
                elif isinstance(_e1_m, dict) and _e1_m:
                    _n_e1_used += 1
                _order = _gl_fuse.rerank_multi(_top25, None, _base_scores, _fms,
                                               [_ice_m if isinstance(_ice_m, dict) else {{}}, _gl_m if isinstance(_gl_m, dict) else {{}},
                                                _e1_m if isinstance(_e1_m, dict) else {{}}],
                                               {L!r}, top_n=25, min_covered=2)   # {a.did}: + E1 (expA234)"""
P35_OLD = "            _FW.update(status='written', reranked=_n_reranked, r1_isomer_swaps=_n_r1_moved,"
P35_NEW = "            _FW.update(status='written', reranked=_n_reranked, r1_isomer_swaps=_n_r1_moved, e1_used=_n_e1_used,"
P4_OLD = "for _d in (_FW_SITE, '/kaggle/working/ice_work', '/kaggle/working/gl_work'):"
P4_NEW = "for _d in (_FW_SITE, '/kaggle/working/ice_work', '/kaggle/working/gl_work', '/kaggle/working/e1_work'):"


def strip_comments(src):
    """Remove comment tokens only: comment-only lines are dropped, trailing comments cut; string contents untouched."""
    lines = src.split('\n')
    drop, cut = set(), {}
    for t in tokenize.generate_tokens(io.StringIO(src).readline):
        if t.type == tokenize.COMMENT:
            r, c = t.start[0] - 1, t.start[1]
            if lines[r][:c].strip():
                cut[r] = c
            else:
                drop.add(r)
    out = []
    for i, l in enumerate(lines):
        if i in drop:
            continue
        out.append(l[:cut[i]].rstrip() if i in cut else l)
    s = '\n'.join(out)
    assert ast.dump(ast.parse(src)) == ast.dump(ast.parse(s)), 'comment strip changed the code'
    return s if s.endswith('\n') else s + '\n'


def cli_size(n):
    n = json.loads(json.dumps(n))
    for x in n['cells']:
        if x['cell_type'] == 'code' and 'outputs' in x:
            x['outputs'] = []
        if isinstance(x.get('source'), list):
            x['source'] = ''.join(x['source'])
    return len(json.dumps(n))


for base, (sha, slug, num) in BASES.items():
    src = HERE / base
    raw = (src / f'{base}.ipynb').read_bytes()
    assert hashlib.sha256(raw).hexdigest() == sha, f'{base} changed'
    nb = json.loads(raw.decode('utf-8'))
    nb0 = json.loads(raw.decode('utf-8'))
    fi = [i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'code' and ''.join(c['source']).startswith(FUSION_HEAD)]
    assert len(fi) == 1 and fi[0] == len(nb['cells']) - 1
    s = ''.join(nb['cells'][fi[0]]['source'])
    for old, new in ((P1_OLD, P1_NEW), (P2_OLD, P2_NEW), (P25_OLD, P25_NEW), (P3_OLD, P3_NEW), (P35_OLD, P35_NEW), (P4_OLD, P4_NEW)):
        assert s.count(old) == 1, old[:70]
        s = s.replace(old, new)
    head = s.split('\n', 1)[0] + f' + E1 third re-scorer ({a.did})\n'
    s = head + strip_comments(s)
    compile(s, 'fusion', 'exec')
    nb['cells'][fi[0]]['source'] = s.splitlines(keepends=True)
    changed = {0, fi[0]}
    if cli_size(nb) > LIMIT - 2500:   # push limit: strip the comments of two more base cells (AST-checked, same code)
        for j, c in enumerate(nb['cells']):
            t = ''.join(c['source'])
            if c['cell_type'] == 'code' and (t.startswith('_NNET_NOTEBOOK = True') or t.startswith('_UNIQ_NOTEBOOK = True')):
                c['source'] = strip_comments(t).splitlines(keepends=True)
                changed.add(j)
    for i, (x, y) in enumerate(zip(nb0['cells'], nb['cells'])):
        if i not in changed:
            assert x == y, i
    print(slug, 'cells changed', sorted(changed))
    nb['cells'][0]['source'] = [''.join(nb['cells'][0]['source']).replace(base, slug) + f' child-{num}: + E1 (our timsTOF GLACIER fine-tune) as the fusion\'s third re-scorer, lams {L} ({a.did}).']
    dst = HERE / slug
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir()
    (dst / f'{slug}.ipynb').write_bytes((json.dumps(nb, ensure_ascii=False, indent=1) + chr(10)).encode('utf-8'))
    meta = json.loads((src / 'kernel-metadata.json').read_text(encoding='utf-8'))
    meta['id'] = f'rafiurrahman01/{slug}'
    meta['title'] = slug.replace('-', ' ')
    meta['code_file'] = f'{slug}.ipynb'
    assert 'rafiurrahman01/enveda-glacier-ft' not in meta['dataset_sources']
    meta['dataset_sources'] = meta['dataset_sources'] + ['rafiurrahman01/enveda-glacier-ft']
    (dst / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    msg0 = (src / 'message.txt').read_text(encoding='utf-8').strip()
    msg = (f'exp002 child-{num} = {base.split("-")[2]} + E1 (our timsTOF GLACIER fine-tune, rafiurrahman01/enveda-glacier-ft) as the '
           f'third re-scorer of the ICE+GL same-formula fusion, lams {L}, all mapped spectra incl. negative mode ({a.did}); base: ' + msg0)
    (dst / 'message.txt').write_text(msg + '\n', encoding='utf-8')
    b = (dst / f'{slug}.ipynb').read_bytes()
    cli = cli_size(json.loads(b.decode('utf-8')))
    print(slug, 'file', len(b), 'CLI json', cli, 'headroom', LIMIT - cli, 'sha256', hashlib.sha256(b).hexdigest())
    assert cli < LIMIT, 'over the push limit'
