"""28 Nov 2026 builds (D-2026-11-28-00), one edit each on a pinned source.

  child-126 (account 1, final-pick candidate): child-116 (enveda-exp002-v509-genmf-rank3, public 0.513) with the virtual
      tier's VT_RULE 'kmax' 10 -> 1: at most one tier candidate is inserted by the score rule (it can still take rank 1
      by the 1.5 margin, or a lower rank by the 1.0 margin); the tier's other best new candidates go to the fill block
      (ranks 3-10) as before. With kmax 10, several tier inserts can sit above the pipeline's rank-2 answer and push it
      to rank 4 or lower; kmax 1 allows at most one. Public evidence: koushikrudra's 0.509 notebook + kmax 1 is that
      team's best, 0.510 (board 19:40 UTC 27 Nov; team best was 0.509 before).
  p126a / p126b (rhrh, measurement probes, never final picks): the pinned 0.509 notebook in VT_RULE mode 'vnew' (the
      tier's new candidates alone, ranks 1-25, stratum molecules only, 'C' elsewhere; LOUD), with the tier keeping
      K = 300 survivors instead of 50 and re-ordering the first NEURAL_K = 300 instead of 40 by the two neural scorers.
      p126a keeps the published weights (scorer v2 0.125, x1full 0.375); p126b multiplies both by 4 (0.5, 1.5), so the
      scorers can lift a candidate from deep in the 300. Read against VNEWO = 0.020 (same notebook, K 50 / NEURAL_K 40).
usage: python build_p126.py
"""
import hashlib
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULE_OLD = "VT_RULE = {'mode': 'score', 'c': 1.0, 'c1': 1.5, 'pmin': 1, 'kmax': 10, 'strat': 'notrestpos', 'fill': [3, 8], 'cmp1': True}"
RULE_K1 = ("VT_RULE = {'mode': 'score', 'c': 1.0, 'c1': 1.5, 'pmin': 1, 'kmax': 1, 'strat': 'notrestpos', 'fill': [3, 8], 'cmp1': True}"
           "   # child-126 (D-2026-11-28-00): at most one score insert per molecule; the rest go to the fill block")
RULE_VNEW = ("VT_RULE = {'mode': 'vnew', 'c': 1.0, 'c1': 1.5, 'pmin': 1, 'kmax': 10, 'strat': 'notrestpos', 'fill': [3, 8], 'cmp1': True}"
             "   # probe D-2026-11-28-00: the tier's new candidates alone (stratum only, 'C' elsewhere)")
CFG_OLD = ("VT_CFG = {'BUDGET_S': 6000, 'NEURAL': [['casmi26-scorer-v2-model/**/final_model.pt', 0.125], "
           "['casmi-scorer-x1full/**/final_model.pt', 0.375]], 'W_TF': 0, 'W_NP': 0, 'W_LP': 0.25, 'LP': 'vt_lp_e1.npy'}")


def cfg_wide(w2, wx):
    return ("VT_CFG = {'LOUD': True, 'BUDGET_S': 6000, 'NEURAL': [['casmi26-scorer-v2-model/**/final_model.pt', "
            f"{w2}], ['casmi-scorer-x1full/**/final_model.pt', {wx}]], 'W_TF': 0, 'W_NP': 0, 'W_LP': 0.25, "
            "'LP': 'vt_lp_e1.npy', 'K': 300, 'NEURAL_K': 300}")


SRC509 = HERE / 'src_ishankarnick_0509_1124'
SRC116 = HERE / 'enveda-exp002-v509-genmf-rank3'
VMSG = ("exp002 PROBE {tag} (D-2026-11-28-00): the 0.509 notebook's virtual tier, new candidates only (VT_RULE mode vnew), "
        "tier keeps K 300 survivors and re-orders the first 300 by the two neural scorers at weights {w2} / {wx} "
        "(published: K 50, first 40, 0.125 / 0.375); stratum molecules only, C elsewhere; read against VNEWO 0.020. "
        "Not a final pick.")
JOBS = [
    dict(slug='enveda-exp002-c126-genmf-kmax1', owner='rafiurrahman01', src=SRC116, edits=[(RULE_OLD, RULE_K1)],
         msg=None),
    dict(slug='enveda-exp002-p126a-vnewk300', owner='rhrhrhrhrh', src=SRC509,
         edits=[(RULE_OLD, RULE_VNEW), (CFG_OLD, cfg_wide(0.125, 0.375))],
         msg=VMSG.format(tag='P126A', w2=0.125, wx=0.375)),
    dict(slug='enveda-exp002-p126b-vnewk300x4', owner='rhrhrhrhrh', src=SRC509,
         edits=[(RULE_OLD, RULE_VNEW), (CFG_OLD, cfg_wide(0.5, 1.5))],
         msg=VMSG.format(tag='P126B', w2=0.5, wx=1.5)),
    # p126c: p126b's tier on the WEAK group instead (strat 'restpos': library match < 0.825, no ExtLib change, positive
    # spectra only), where the published tier is off and the pipeline's ranks 2-25 hold ~0 (ishankarnick's reversal probe)
    dict(slug='enveda-exp002-p126c-vnewweak', owner='rhrhrhrhrh', src=SRC509,
         edits=[(RULE_OLD, RULE_VNEW.replace("'strat': 'notrestpos'", "'strat': 'restpos'").replace(
             "(stratum only", "(WEAK group only")), (CFG_OLD, cfg_wide(0.5, 1.5))],
         msg=VMSG.format(tag='P126C', w2=0.5, wx=1.5).replace(
             'stratum molecules only, C elsewhere; read against VNEWO 0.020',
             'WEAK-group molecules only (strat restpos: library < 0.825, no ExtLib change, positive spectra), C elsewhere; '
             'read against 0')),
]

for job in JOBS:
    nbf = next(job['src'].glob('*.ipynb'))
    raw = nbf.read_bytes()
    print(job['slug'], 'source', nbf.name, hashlib.sha256(raw).hexdigest()[:16])
    nb = json.loads(raw.decode('utf-8'))
    hits = 0
    for c in nb['cells']:
        if c['cell_type'] != 'code':
            continue
        s0 = ''.join(c['source']) if isinstance(c['source'], list) else c['source']
        if RULE_OLD not in s0:
            continue
        s = s0
        for old, new in job['edits']:
            assert s.count(old) == 1, (job['slug'], old[:40], s.count(old))
            s = s.replace(old, new)
        compile(s, 'vt_cell', 'exec')
        c['source'] = s if isinstance(c['source'], str) else s.splitlines(keepends=True)
        hits += 1
    assert hits == 1, hits
    txt = json.dumps(nb, ensure_ascii=False, indent=1)
    slug, owner = job['slug'], job['owner']
    dst = HERE / (f'rhrh-{slug}' if owner == 'rhrhrhrhrh' else slug)
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir()
    (dst / f'{slug}.ipynb').write_bytes((txt + chr(10)).encode('utf-8'))
    meta = json.loads((job['src'] / 'kernel-metadata.json').read_text(encoding='utf-8'))
    meta.pop('id_no', None)
    meta['id'] = f'{owner}/{slug}'
    meta['title'] = slug.replace('-', ' ')
    meta['code_file'] = f'{slug}.ipynb'
    meta['is_private'] = True
    (dst / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    msg = job['msg']
    if msg is None:
        base = (job['src'] / 'message.txt').read_text(encoding='utf-8').strip()
        assert base.startswith('exp002 child-116 = '), base[:40]
        msg = ("exp002 child-126 = child-116 with the virtual tier's kmax 10 -> 1 (one score insert per molecule, the rest "
               "in the fill block; D-2026-11-28-00); " + base[len('exp002 '):])
    (dst / 'message.txt').write_text(msg + '\n', encoding='utf-8')
    size = (dst / f'{slug}.ipynb').stat().st_size
    print('written', dst.name, size, 'bytes')
    assert size < 1_048_576, 'notebook over the 1 MiB push limit'
