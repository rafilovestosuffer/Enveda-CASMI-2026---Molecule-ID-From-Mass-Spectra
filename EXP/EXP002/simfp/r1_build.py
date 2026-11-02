"""expA188 SIM-FP reading R1 (D-2026-11-01-05 / -06): one CPU kernel that replays the PubChem window on the 250 NPX
molecules (dreamsfp/dfp_pcwin_eval.py, unchanged) twice, with identical code, data and order: phase 0 = r2b's production
snapshot (dfp_v2_r2b_s18000.pt) as z_O, phase 1 = SIM-FP's in-kernel selected snapshot as z_O. Each phase writes its
own pcwin_per_molecule.csv; simfp/rule.py reads them.

    python EXP/EXP002/simfp/r1_build.py --best STEP     (STEP from the S2 eval log; 36000 -> dfp_v2_simfp.pt)
    python EXP/EXP002/simfp/r1_build.py --best STEP --owner rhrhrhrhrh --r2b_ds rhrhrhrhrh/enveda-dfp-v2-r2b-s18000
        (when S2 ran on the team account: the same replay there, r2b's snapshot attached as a private dataset)
"""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DFP = os.path.join(HERE, '..', 'dreamsfp')
SLUG = 'enveda-exp002-dfp-pcwin-simfp'


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--best', type=int, required=True)
    ap.add_argument('--owner', default='rafiurrahman01'); ap.add_argument('--r2b_ds', default=''); a = ap.parse_args()
    assert (a.owner == 'rafiurrahman01') == (not a.r2b_ds)
    base = json.load(open(os.path.join(DFP, 'phases_pcwin_r2b.json')))
    assert len(base) == 1 and base[0]['ckpt'] == '__FIND__dfp_v2_r2b_s18000.pt'
    sim_ck = 'dfp_v2_simfp.pt' if a.best == 36000 else f'dfp_v2_simfp_s{a.best}.pt'
    ph = [dict(base[0], name='pcwin_r2b_ref', out_dir='/kaggle/working/dfp_out/r2b'),
          dict(base[0], name='pcwin_simfp', ckpt='__FIND__' + sim_ck, out_dir='/kaggle/working/dfp_out/simfp')]
    pj = os.path.join(HERE, 'phases_pcwin_simfp.json'); json.dump(ph, open(pj, 'w'), indent=1)
    meta0 = json.load(open(os.path.join(DFP, 'kernels', 'enveda-exp002-dfp-pcwin-r2b', 'kernel-metadata.json')))
    extra = [d for d in meta0['dataset_sources'] if d not in ('ahmedberatozer/casmi26-training-code',
             'ahmedberatozer/casmi26-spec-cache', 'ahmedberatozer/casmi26-v2-pool')]
    sys.path.insert(0, DFP)
    import build_kernel as BK
    anchor = 'T0 = time.time()\n'
    assert BK.LAUNCHER.count(anchor) == 1
    # both phases run with the same hash seed (expA141 was voided by hash-seeded set order differing between runs)
    BK.LAUNCHER = BK.LAUNCHER.replace(anchor, "os.environ['PYTHONHASHSEED'] = '0'\n" + anchor)
    if a.r2b_ds:
        extra, ks = extra + [a.r2b_ds], f'{a.owner}/enveda-exp002-dfp-v2-simfp'
    else:
        ks = 'rafiurrahman01/enveda-exp002-dfp-v2-r2b,rafiurrahman01/enveda-exp002-dfp-v2-simfp'
    out = os.path.join(DFP, 'kernels', ('' if a.owner == 'rafiurrahman01' else a.owner[:4] + '-') + SLUG)
    sys.argv = ['build_kernel.py', '--slug', SLUG, '--owner', a.owner, '--phases', pj, '--cpu',
                '--extra_src', 'dfp_pcwin_eval.py', '--extra_ds', ','.join(extra), '--kernel_sources', ks, '--out', out]
    BK.main()
    meta = json.load(open(os.path.join(out, 'kernel-metadata.json')))
    assert meta['dataset_sources'] == meta0['dataset_sources'] + ([a.r2b_ds] if a.r2b_ds else [])
    assert meta['enable_internet'] == meta0['enable_internet']
    print('SIM snapshot', sim_ck, '->', out)


if __name__ == '__main__':
    main()
