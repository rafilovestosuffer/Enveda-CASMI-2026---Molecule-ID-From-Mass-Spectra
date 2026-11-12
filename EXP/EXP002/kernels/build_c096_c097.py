"""D-2026-11-08-05: expA195 arm M45 PASS (rule D-2026-11-08-04) -> the 4.5 ppm PubChem mass band goes into Pick B's frozen
PubChem channel. Pick B (child-094 or child-095, rule D-2026-11-08-03) is decided by public scores that are still pending, and
both embed the same frozen pipeline (child-086's), so the identical edit is built on both parents; only Pick B's is submitted.

    python EXP/EXP002/kernels/build_c096_c097.py
      -> c096_m1_midx_nens_mass_mb45   child-096 = child-094 + M45   (rafiurrahman01, COMMIT_MODE 'fast')
      -> k4_c096_smoke                 child-096 smoke                (shahedtheboss, COMMIT_MODE 'smoke'; runtime check)
      -> c097_v22mass_pcn15k_mb45      child-097 = child-095 + M45   (rafiurrahman01, popwenman's COMMIT_MODE 'fast')

The one change, asserted: inside FROZEN_B64, frozen code cell 24 gets one inserted block (before probe_core2.py is written) that
edits the V17_PATCH string: probe_one drops window rows whose |ppm - (-1.5)| > 4.5 from `ok` before the pass-1 shortlist and
the popularity union (exactly expA195's shortlist(band=4.5)), and _window_bundle is wrapped to keep the window masses in the
same row order. FROZEN_SHA256 is re-pinned. Every other code cell is byte-identical to the parent build."""
import base64, hashlib, json, re
from pathlib import Path

K = Path(__file__).resolve().parent
PARENTS = [  # (parent dir, parent slug, out dir, out slug, owner, message)
    ('c094_m1_midx_nens_mass', 'enveda-exp002-c094-m1-midx-nens-mass',
     'c096_m1_midx_nens_mass_mb45', 'enveda-exp002-c096-m1-midx-nens-mass-mb45', 'rafiurrahman01',
     'exp002 child-096 = child-094 (child-086 + v8 timsTOF mass prior) + PubChem-channel mass band: window rows outside 4.5 ppm '
     'of -1.5 ppm leave the pass-1 shortlist and popularity union (expA195 M45 PASS on HOLD-180: +0.0039 [+0.0023, +0.0055], '
     'rank-1 0/0); D-2026-11-08-05'),
    ('k4_c094_smoke', 'enveda-exp002-c094-m1-midx-nens-mass-smoke',
     'k4_c096_smoke', 'enveda-exp002-c096-m1-midx-nens-mass-mb45-smoke', 'shahedtheboss', None),
    ('c095_v22mass_pcn15k', 'enveda-exp002-c095-v22mass-pcn15k',
     'c097_v22mass_pcn15k_mb45', 'enveda-exp002-c097-v22mass-pcn15k-mb45', 'rafiurrahman01',
     'exp002 child-097 = child-095 (popwenman 0482 Gold Apex V22 + PC_N1 15,000) + PubChem-channel mass band: window rows '
     'outside 4.5 ppm of -1.5 ppm leave the pass-1 shortlist and popularity union (expA195 M45 PASS on HOLD-180: +0.0039 '
     '[+0.0023, +0.0055], rank-1 0/0); attributed fork; D-2026-11-08-05'),
]

INSERT = r'''# ---- child-096/097 (D-2026-11-08-05): expA195 arm M45 in the PubChem-only channel ----
# Window rows whose mass is more than 4.5 ppm from the timsTOF offset -1.5 ppm leave `ok` before the pass-1 shortlist and the
# popularity union (EXP/EXP002/pc_ranker/expA195/probe_arms_mband.py, shortlist(band=4.5)).
MB_OLD = "    sc1 = E @ z_e\n    sc1[~ok] = -np.inf\n    n1 = min(PC_N1, int(ok.sum()))\n"
MB_NEW = ("    _pm = np.asarray(_W['last_window_mass'], np.float64)\n"
          "    assert _pm.shape == (n,), 'window mass alignment'\n"
          "    ok &= np.abs((_pm - float(target)) / float(target) * 1e6 - MB_CENTER) <= MB_BAND\n") + MB_OLD
MB_WRAP = """

# ---- expA195 M45: window masses in _window_bundle's row order ----
MB_CENTER, MB_BAND = -1.5, 4.5
_window_bundle_nomass = _window_bundle


def _window_bundle(target):
    smis, priors = _window_bundle_nomass(target)
    tol = float(target) * PPM * 1e-6
    ms = []
    for store in _W['pc_stores']:
        a = int(np.searchsorted(store['mass'], float(target) - tol, 'left'))
        b = int(np.searchsorted(store['mass'], float(target) + tol, 'right'))
        if b > a:
            ms.append(np.asarray(store['mass'][a:b], np.float64))
    _W['last_window_mass'] = np.concatenate(ms) if ms else np.zeros(0)
    assert len(_W['last_window_mass']) == len(smis), 'window mass alignment'
    return smis, priors
"""
assert V17_PATCH.count(MB_OLD) == 1 and V17_PATCH.count('def _window_bundle(target):') == 1
V17_PATCH = V17_PATCH.replace(MB_OLD, MB_NEW, 1) + MB_WRAP
print('expA195 M45 band patched into the PubChem channel (centre -1.5 ppm, band 4.5 ppm)')
'''
ANCHOR_LINE = "open('/kaggle/working/probe_core2.py', 'w').write(CORE + V17_PATCH)\n"


def json_lines(text):
    """The JSON-array element form of each source line, as the frozen notebook stores them."""
    return ''.join(json.dumps(l, ensure_ascii=False) + ',\n' for l in text.splitlines(True))


def patch_frozen(raw):
    nb = json.loads(raw)
    code = [c for c in nb['cells'] if c['cell_type'] == 'code']
    c24 = ''.join(code[24]['source'])
    assert c24.count(ANCHOR_LINE) == 1 and 'PC_N1 = 15000' in c24 and 'MB_BAND' not in c24
    anchor = json.dumps(ANCHOR_LINE, ensure_ascii=False).encode('utf-8')
    assert raw.count(anchor) == 1, raw.count(anchor)
    i = raw.index(anchor)
    assert raw.count(b'\n') == 0 and raw[i - 1:i] == b','               # compact JSON: source elements joined by ','
    block = ''.join(json.dumps(l, ensure_ascii=False) + ',' for l in INSERT.splitlines(True))
    new_raw = raw[:i] + block.encode('utf-8') + raw[i:]
    a, b = json.loads(raw), json.loads(new_raw)
    diff = [j for j, (x, y) in enumerate(zip(a['cells'], b['cells'])) if x != y]
    ca, cb = [c for c in a['cells'] if c['cell_type'] == 'code'], [c for c in b['cells'] if c['cell_type'] == 'code']
    assert len(a['cells']) == len(b['cells']) and len(diff) == 1 and ''.join(cb[24]['source']) == c24.replace(
        ANCHOR_LINE, INSERT + ANCHOR_LINE, 1)
    return new_raw, ''.join(cb[24]['source'])


def check_patch_executes(cell24):
    """Execute the edited cell's literals + inserted block (not the subprocess part) and compile the resulting module."""
    head = cell24[:cell24.index(ANCHOR_LINE)]
    g = {}
    exec(head, g)
    mod = g['CORE'] + g['V17_PATCH']
    compile(mod, 'probe_core2.py', 'exec')
    assert mod.count("ok &= np.abs((_pm - float(target)) / float(target) * 1e6 - MB_CENTER) <= MB_BAND") == 1
    assert mod.rindex('def _window_bundle(target):') > mod.index('_window_bundle_nomass = _window_bundle')
    return len(mod)


def main():
    for pdir, pslug, odir, oslug, owner, msg in PARENTS:
        nb = json.loads((K / pdir / f'{pslug}.ipynb').read_text(encoding='utf-8'))
        meta = json.loads((K / pdir / 'kernel-metadata.json').read_text(encoding='utf-8'))
        code0 = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']
        hits = [j for j, c in enumerate(nb['cells']) if c['cell_type'] == 'code' and 'FROZEN_B64 = ' in ''.join(c['source'])]
        assert len(hits) == 1
        cell = ''.join(nb['cells'][hits[0]]['source'])
        m_b64 = re.search(r"FROZEN_B64 = '([A-Za-z0-9+/=]+)'", cell)
        m_sha = re.search(r"FROZEN_SHA256 = '([0-9a-f]{64})'", cell)
        raw = base64.b64decode(m_b64.group(1))
        assert hashlib.sha256(raw).hexdigest() == m_sha.group(1) == 'dbafac73ccd153aa90fd084521361971b76536dc5ff2632bb336fdbc521eaa78'
        new_raw, c24 = patch_frozen(raw)
        nmod = check_patch_executes(c24)
        new_b64 = base64.b64encode(new_raw).decode('ascii'); new_sha = hashlib.sha256(new_raw).hexdigest()
        cell = cell.replace(m_b64.group(1), new_b64).replace(m_sha.group(1), new_sha)
        assert cell.count(new_b64) == 1 and cell.count(new_sha) == 1
        nb['cells'][hits[0]]['source'] = cell.splitlines(True)
        code1 = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']
        assert [j for j, (x, y) in enumerate(zip(code0, code1)) if x != y] == [code0.index(next(s for s in code0 if 'FROZEN_B64 = ' in s))]
        for s in code1:
            compile(s, 'cell', 'exec')
        out = K / odir; out.mkdir(exist_ok=True)
        (out / f'{oslug}.ipynb').write_text(json.dumps(nb, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        meta.update(id=f'{owner}/{oslug}', title=oslug.replace('-', ' '), code_file=f'{oslug}.ipynb', is_private=True)
        (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
        if msg:
            (out / 'message.txt').write_text(msg + '\n', encoding='utf-8')
        print('built', odir, '| owner', owner, '| FROZEN_SHA256 dbafac73ccd1 ->', new_sha[:12], '| probe_core2', nmod, 'chars')


if __name__ == '__main__':
    main()
