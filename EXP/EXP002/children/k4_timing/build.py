"""k4 full-size timing copies (D-2026-10-23-03). Never submitted, never queued (k4 = shahedtheboss).

Commit runs of the lineage score only SMOKE_N = 12 molecules, so no 24 Oct child has ever run the whole test. These
copies force IS_RERUN = True (whole visible test, rerun budgets: ICE_BUDGET 5400, N1_BUDGET 1200, SW_BUDGET_S 5400):
  t-c063b-r3-full : child-063b r3 verbatim (D2 SWAP ranker)          -> runtime proxy for child-064b r3 and child-065
  t-c066-d2-full  : child-066 with D2 in place of r2b as SWAP ranker  -> runtime of child-066 (same DreaMS architecture;
                    r2b is a private Rafi kernel output that k4 cannot attach)
usage: python EXP/EXP002/children/k4_timing/build.py
"""
import json, os, shutil

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))
OLD_RERUN = "IS_RERUN = bool(os.getenv('KAGGLE_IS_COMPETITION_RERUN')) or _sig != '654e030e4173780e945252b4a5adf70b'"
NEW_RERUN = ("IS_RERUN = True  # k4 FULL-SIZE TIMING RUN (D-2026-10-23-03): whole visible test at the rerun budgets; "
             "never submitted")
D2_BLOCK = ("_swd2 = sorted(glob.glob('/kaggle/input/**/dreamsfp_d2.pt', recursive=True))\n"
            "assert _swd2, 'dreamsfp_d2.pt not attached'\n"
            "sys.path.insert(0, os.path.dirname(_swd2[0]))\n"
            "import dreams_model as _swdm\n"
            "_swdm.patch_fpnet_load_model()\n"
            "_SWB = fpnet.ModelBank([_swd2[0]], device=dev)\n"
            "print('child-066 SWAP ranker D2 (k4 timing stand-in for r2b):', _swd2[0], flush=True)\n")


def load(p):
    return json.load(open(p, encoding='utf-8'))


def save(nb, meta, out, fn):
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(out)
    meta['code_file'] = fn
    json.dump(nb, open(os.path.join(out, fn), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    json.dump(meta, open(os.path.join(out, 'kernel-metadata.json'), 'w'), indent=2)


def force_rerun(nb):
    n = 0
    for c in nb['cells']:
        s = ''.join(c['source'])
        if OLD_RERUN in s:
            c['source'] = s.replace(OLD_RERUN, NEW_RERUN).splitlines(keepends=True); n += 1
    assert n == 1, n


def note(nb, text):
    c = nb['cells'][0]
    c['source'] = (f'> **k4 full-size timing run (D-2026-10-23-03), never submitted:** {text}\n\n'
                   + ''.join(c['source'])).splitlines(keepends=True)


def t063():
    src = os.path.join(ROOT, 'tmp', 'k4_c063b_r3')
    nb = load(os.path.join(src, 'enveda-exp002-c063b-c3sr3-k4.ipynb')); meta = load(os.path.join(src, 'kernel-metadata.json'))
    force_rerun(nb); note(nb, 'child-063b r3 on the whole visible test.')
    slug = 'enveda-exp002-t-c063b-r3-full-k4'
    meta.update(id=f'shahedtheboss/{slug}', title=slug.replace('-', ' '))
    save(nb, meta, os.path.join(ROOT, 'tmp', 'k4_t_c063b_r3_full'), slug + '.ipynb')


def t066():
    src = os.path.join(ROOT, 'EXP', 'EXP002', 'kernels', 'c066_c060b_swap_r2b')
    nb = load(os.path.join(src, 'enveda-exp002-c066-c060b-swap-r2b.ipynb')); meta = load(os.path.join(src, 'kernel-metadata.json'))
    c = nb['cells'][37]; s = ''.join(c['source'])
    a = s.index('# child-054: DreamsFP-v2'); b = s.index("print('child-066 SWAP ranker r2b:'"); e = s.index('\n', b) + 1
    assert s.count('dfp_v2_r2b_s18000') == 2 and s.count('# child-054: DreamsFP-v2') == 1
    c['source'] = (s[:a] + D2_BLOCK + s[e:]).splitlines(keepends=True)
    assert 'r2b_s18000' not in json.dumps(nb)
    force_rerun(nb); note(nb, 'child-066 with DreamsFP D2 standing in for r2b as the SWAP ranker (same architecture), whole visible test.')
    slug = 'enveda-exp002-t-c066-d2-full-k4'
    ds = [d for d in meta['dataset_sources'] if d != 'rafiurrahman01/enveda-swaplib']
    meta.update(id=f'shahedtheboss/{slug}', title=slug.replace('-', ' '), kernel_sources=[],
                dataset_sources=ds + ['ahmedberatozer/casmi26-dreamsfp-d2', 'shahedtheboss/enveda-swaplib'])
    save(nb, meta, os.path.join(ROOT, 'tmp', 'k4_t_c066_d2_full'), slug + '.ipynb')


if __name__ == '__main__':
    t063(); t066(); print('built tmp/k4_t_c063b_r3_full and tmp/k4_t_c066_d2_full')
