"""Paired tier-order probes (D-2026-11-27-02), rhrh, measurement only, not final picks.

  vnewo = the public 0.509 notebook (src_ishankarnick_0509_1124) with VT_RULE mode 'score' -> 'vnew'
  vnewm = child-122 (the same notebook + MetFrag-lite w 0.5 in the tier's top-40 re-order) with the same change

'vnew' (vt_core.merge, the tier author's own diagnostic): for molecules in the tier's stratum (notrestpos: library match
>= 0.825, an ExtLib change or a negative spectrum) the list is the tier's candidates whose metric key is not in the pipeline
list, in tier order, ranks 1-25; every other molecule (and any molecule the tier did not score) gets 'C'. So each probe's
public score = the reciprocal-rank mass of the new tier candidates under that order, and vnewm - vnewo = how far the
MetFrag term moves new tier truths up, independent of the merge margins. VT_CFG LOUD = True: an overlay failure fails the
submission instead of silently scoring the base lists.
usage: python build_p122_vnew.py
"""
import hashlib
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULE_OLD = "VT_RULE = {'mode': 'score', 'c': 1.0, 'c1': 1.5, 'pmin': 1, 'kmax': 10, 'strat': 'notrestpos', 'fill': [3, 8], 'cmp1': True}"
RULE_NEW = ("VT_RULE = {'mode': 'vnew', 'c': 1.0, 'c1': 1.5, 'pmin': 1, 'kmax': 10, 'strat': 'notrestpos', 'fill': [3, 8], 'cmp1': True}"
            "   # probe D-2026-11-27-02: the tier's new candidates alone (stratum only, 'C' elsewhere)")
CFG_OLD = "VT_CFG = {'BUDGET_S': 6000, "
CFG_NEW = "VT_CFG = {'LOUD': True, 'BUDGET_S': 6000, "

JOBS = [
    ('enveda-exp002-p122-vnewo', HERE / 'src_ishankarnick_0509_1124', 'the tier\'s published order (s, then the two scorers)'),
    ('enveda-exp002-p122-vnewm', HERE / 'rhrh-enveda-exp002-c122-v509mf', 'child-122\'s order (+ 0.5 z(MetFrag-lite))'),
]
for slug, src, what in JOBS:
    nbf = next(src.glob('*.ipynb'))
    raw = nbf.read_bytes()
    print(slug, 'source', nbf.name, hashlib.sha256(raw).hexdigest()[:16])
    nb = json.loads(raw.decode('utf-8'))
    hits = 0
    for c in nb['cells']:
        if c['cell_type'] != 'code':
            continue
        s0 = ''.join(c['source']) if isinstance(c['source'], list) else c['source']
        if RULE_OLD not in s0:
            continue
        assert s0.count(RULE_OLD) == 1 and s0.count(CFG_OLD) == 1
        s = s0.replace(RULE_OLD, RULE_NEW).replace(CFG_OLD, CFG_NEW)
        compile(s, 'vt_cell', 'exec')
        c['source'] = s if isinstance(c['source'], str) else s.splitlines(keepends=True)
        hits += 1
    assert hits == 1, hits
    txt = json.dumps(nb, ensure_ascii=False, indent=1)
    dst = HERE / f'rhrh-{slug}'
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir()
    (dst / f'{slug}.ipynb').write_bytes((txt + chr(10)).encode('utf-8'))
    meta = json.loads((src / 'kernel-metadata.json').read_text(encoding='utf-8'))
    meta.pop('id_no', None)
    meta['id'] = f'rhrhrhrhrh/{slug}'
    meta['title'] = slug.replace('-', ' ')
    meta['code_file'] = f'{slug}.ipynb'
    meta['is_private'] = True
    (dst / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    msg = (f'exp002 PROBE {slug.split("-")[-1].upper()} (D-2026-11-27-02): the 0.509 notebook\'s virtual tier, new candidates only '
           f'(VT_RULE mode vnew), in {what}, for molecules in the tier stratum; C elsewhere; xN = reciprocal-rank mass of '
           f'the new tier candidates. Not a final pick.')
    (dst / 'message.txt').write_text(msg + '\n', encoding='utf-8')
    size = (dst / f'{slug}.ipynb').stat().st_size
    print('written', dst.name, size, 'bytes')
    assert size < 1_048_576, 'notebook over the 1 MiB push limit'
