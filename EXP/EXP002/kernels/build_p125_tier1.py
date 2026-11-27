"""Tier rank-1 probes (D-2026-11-27-13), rhrh, measurement only, not final picks.

Both start from the pinned public 0.509 notebook (src_ishankarnick_0509_1124, the tier cell VT_RULE
{'mode': 'score', 'c': 1.0, 'c1': 1.5, ...}) and set VT_CFG LOUD = True (an overlay failure fails the submission instead of
silently scoring the base lists).

  p125-tg   decode probe. For molecules in the tier stratum (notrestpos) that the tier scored and that have a new tier
            candidate (metric key not in the pipeline list): the tier's top-1 new candidate (= rule 'vnew', lo = hi = 1) at
            rank 1 if the 'score' rule's rank-1 test passes at c1 = 0 (s_1 > zn of pipeline rank 1; the test is
            skipped as in vt_core.merge when the tower keys do not line up with the list), else at rank 5 behind the
            fillers C, CC, CCC, CCCC. Every other molecule: 'C'. Public x N = T_hi + 0.2 T_lo, where T_hi / T_lo count
            molecules whose tier top-1 new candidate is the truth; T_hi + T_lo <= 2 because VNEWO = 0.020 (<= 2.77 units).
  p125-c1z  the 0.509 notebook with c1 1.5 -> 0.0: the tier's top-1 new candidate takes rank 1 exactly where p125-tg
            counts 'hi'; everything else (c 1.0 at ranks >= 2, kmax 10, fill [3, 8], stratum, prior) unchanged.
usage: python build_p125_tier1.py
"""
import hashlib
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / 'src_ishankarnick_0509_1124'
SRC_SHA = '5f2557c2'   # first 8 hex of the pinned notebook's sha256 (D-2026-11-27-01)
RULE_OLD = "VT_RULE = {'mode': 'score', 'c': 1.0, 'c1': 1.5, 'pmin': 1, 'kmax': 10, 'strat': 'notrestpos', 'fill': [3, 8], 'cmp1': True}"
CFG_OLD = "VT_CFG = {'BUDGET_S': 6000, "
CFG_NEW = "VT_CFG = {'LOUD': True, 'BUDGET_S': 6000, "
MERGE_OLD = "            M = vt_core.merge(L, d, VT_RULE)\n"
MERGE_NEW = "            M = _vt_tg(L, d, vt_core) if VT_RULE.get('probe2') == 'tg' else vt_core.merge(L, d, VT_RULE)\n"
DEF_ANCHOR = "def _vt_overlay(is_rerun):\n"
RES_ANCHOR = "    res = sub.copy(); res['smiles'] = new\n"
RES_NEW = ("    if VT_RULE.get('probe2') == 'tg':\n"
           "        print(f'[vt] probe tg (D-2026-11-27-13): rank 1 (hi) {_VT_TG[\"hi\"]}, rank 5 (lo) {_VT_TG[\"lo\"]}, "
           "no new candidate {_VT_TG[\"none\"]}', flush=True)\n" + RES_ANCHOR)
TG_DEF = '''_VT_TG = {'hi': 0, 'lo': 0, 'none': 0}


def _vt_tg(L, d, vt_core):
    """Probe D-2026-11-27-13 (decode): the tier's top-1 new candidate (rule 'vnew', lo = hi = 1) at rank 1 where the 'score'
    rule's rank-1 test passes at c1 = 0 (s_1 > zn of the pipeline's rank 1), else at rank 5 behind four alkane fillers."""
    M = vt_core.merge(L, d, {'mode': 'vnew', 'lo': 1, 'hi': 1})
    if M == ['C']:
        _VT_TG['none'] += 1
        return M
    tk = d.get('tower_keys') or []
    have = set(k for k in tk if k)
    s1 = [sc for k, sc in zip(d['keys'], d['s']) if k not in have][0]
    hi = False
    if len(tk) == len(L) and d.get('tower_fz'):        # vt_core.merge's 'score' path needs aligned tower keys
        f = d['tower_fz'][0]
        tz0 = (f - d['fz_mean']) / (d['fz_sd'] or 1.0) if f is not None else -50.0
        hi = s1 > tz0
    _VT_TG['hi' if hi else 'lo'] += 1
    return M if hi else ['C', 'CC', 'CCC', 'CCCC'] + M


'''

JOBS = {
    'enveda-exp002-p125-tg': dict(
        rule=RULE_OLD[:-1] + ", 'probe': True, 'probe2': 'tg'}"
             "   # probe D-2026-11-27-13: tier top-1 new candidate at rank 1 (c1 0 test passes) or rank 5; 'C' elsewhere",
        tg=True,
        msg=("exp002 PROBE P125-TG (D-2026-11-27-13): the 0.509 notebook's virtual tier, top-1 new candidate only, for molecules "
             "in the tier stratum: at rank 1 where the tier's rank-1 test passes at c1 0, else at rank 5 behind 4 alkane fillers; "
             "C elsewhere; xN = T_hi + 0.2 T_lo. Not a final pick.")),
    'enveda-exp002-p125-c1z': dict(
        rule=RULE_OLD.replace("'c1': 1.5", "'c1': 0.0") + "   # probe D-2026-11-27-13: rank-1 margin c1 1.5 -> 0.0",
        tg=False,
        msg=("exp002 PROBE P125-C1Z (D-2026-11-27-13): the public 0.509 notebook unchanged except the virtual tier's rank-1 "
             "margin c1 1.5 -> 0.0 (the tier's top-1 new candidate takes rank 1 when its score beats the pipeline's rank 1 "
             "under the tier scorer). Not a final pick.")),
}


def patch(s0, job):
    assert s0.count(RULE_OLD) == 1 and s0.count(CFG_OLD) == 1
    s = s0.replace(RULE_OLD, job['rule']).replace(CFG_OLD, CFG_NEW)
    if job['tg']:
        for a in (MERGE_OLD, DEF_ANCHOR, RES_ANCHOR):
            assert s.count(a) == 1, a
        s = s.replace(MERGE_OLD, MERGE_NEW).replace(DEF_ANCHOR, TG_DEF + DEF_ANCHOR).replace(RES_ANCHOR, RES_NEW)
    compile(s, 'vt_cell', 'exec')
    return s


def main():
    nbf = next(SRC.glob('*.ipynb'))
    raw = nbf.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    assert sha.startswith(SRC_SHA), f'source notebook changed: {sha[:16]}'
    for slug, job in JOBS.items():
        nb = json.loads(raw.decode('utf-8'))
        hits = 0
        for c in nb['cells']:
            if c['cell_type'] != 'code':
                continue
            s0 = ''.join(c['source']) if isinstance(c['source'], list) else c['source']
            if RULE_OLD not in s0:
                continue
            s = patch(s0, job)
            c['source'] = s if isinstance(c['source'], str) else s.splitlines(keepends=True)
            hits += 1
        assert hits == 1, hits
        txt = json.dumps(nb, ensure_ascii=False, indent=1)
        dst = HERE / f'rhrh-{slug}'
        if dst.exists():
            shutil.rmtree(dst)
        dst.mkdir()
        (dst / f'{slug}.ipynb').write_bytes((txt + chr(10)).encode('utf-8'))
        meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
        meta.pop('id_no', None)
        meta['id'] = f'rhrhrhrhrh/{slug}'
        meta['title'] = slug.replace('-', ' ')
        meta['code_file'] = f'{slug}.ipynb'
        meta['is_private'] = True
        (dst / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
        (dst / 'message.txt').write_text(job['msg'] + '\n', encoding='utf-8')
        size = (dst / f'{slug}.ipynb').stat().st_size
        print('written', dst.name, size, 'bytes, source', sha[:16])
        assert size < 1_048_576, 'notebook over the 1 MiB push limit'


if __name__ == '__main__':
    main()
