"""D-2026-11-02-02 PASS branch: child-087 = child-086 with bgunshui's retrained scorer bundle replaced by expA189's
SIM-SCORER final_model.pt (same 0.5 z + 0.5 z blend, same outsider scoring). The notebook source is child-086's,
byte-identical; only the attached bundle changes (kernel source bgunshui/casmi26-scorer-train-public -> private dataset
rafiurrahman01/enveda-exp189-simscorer holding casmi_spectrum_model_simscorer/{final_model.pt, config_used.json}).
child-086's _swap_to_ours() picks the one final_model.pt + config_used.json outside the public kit.
    python EXP/EXP002/kernels/build_c087.py"""
import json, os, shutil
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
SRC = R + '/EXP/EXP002/kernels/c086_m1_pcn15k_midx_nens'; OUT = R + '/EXP/EXP002/kernels/c087_m1_midx_nens_simscorer'
s86 = 'enveda-exp002-c086-m1-pcn15k-midx-nens'; slug = 'enveda-exp002-c087-m1-midx-nens-simscorer'
os.makedirs(OUT, exist_ok=True)
shutil.copyfile(f'{SRC}/{s86}.ipynb', f'{OUT}/{slug}.ipynb')
m = json.load(open(f'{SRC}/kernel-metadata.json'))
assert m['kernel_sources'] == ['bgunshui/casmi26-scorer-train-public']
m.update(id='rafiurrahman01/' + slug, title=slug.replace('-', ' '), code_file=slug + '.ipynb', kernel_sources=[],
         dataset_sources=m['dataset_sources'] + ['rafiurrahman01/enveda-exp189-simscorer'])
json.dump(m, open(f'{OUT}/kernel-metadata.json', 'w'), indent=2)
open(f'{OUT}/message.txt', 'w').write('exp002 child-087 = child-086 with the retrained scorer replaced by our expA189 SIM-SCORER '
    '(public Saner kit, bgunshui config + 131,924 E1-simulated NP spectra as external_paths; offline PASS on bgunshui\'s '
    'validation sets), same 0.5 z + 0.5 z blend; D-2026-11-02-02')
print('built', OUT)
