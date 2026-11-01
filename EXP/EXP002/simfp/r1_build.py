"""expA188 SIM-FP reading R1 (D-2026-11-01-05 / -06): one CPU kernel that replays the PubChem window on the 250 NPX
molecules (dreamsfp/dfp_pcwin_eval.py, unchanged) twice, with identical code, data and order: phase 0 = r2b's production
snapshot (dfp_v2_r2b_s18000.pt) as z_O, phase 1 = SIM-FP's in-kernel selected snapshot as z_O. Each phase writes its
own pcwin_per_molecule.csv; simfp/rule.py reads them.

    python EXP/EXP002/simfp/r1_build.py --best STEP     (STEP from the S2 eval log; 36000 -> dfp_v2_simfp.pt)
"""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DFP = os.path.join(HERE, '..', 'dreamsfp')
SLUG = 'enveda-exp002-dfp-pcwin-simfp'


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--best', type=int, required=True); a = ap.parse_args()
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
    sys.argv = ['build_kernel.py', '--slug', SLUG, '--owner', 'rafiurrahman01', '--phases', pj, '--cpu',
                '--extra_src', 'dfp_pcwin_eval.py', '--extra_ds', ','.join(extra),
                '--kernel_sources', 'rafiurrahman01/enveda-exp002-dfp-v2-r2b,rafiurrahman01/enveda-exp002-dfp-v2-simfp']
    BK.main()
    meta = json.load(open(os.path.join(DFP, 'kernels', SLUG, 'kernel-metadata.json')))
    assert meta['dataset_sources'] == meta0['dataset_sources'] and meta['enable_internet'] == meta0['enable_internet']
    print('SIM snapshot', sim_ck)


if __name__ == '__main__':
    main()
