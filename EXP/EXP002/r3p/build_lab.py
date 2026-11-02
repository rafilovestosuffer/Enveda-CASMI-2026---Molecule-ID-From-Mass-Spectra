"""expA192 (D-2026-11-02-10): build the r3p lab kernel. heliosli's r3p helpers (public notebook heliosli/casmi26-0-481,
cell 24: R3P_MODS, modcos, site_edits, frags, annotate, align, evid_feats) are copied verbatim from the pulled notebook
(tmp/pub_1102/h481/code.py) into the kernel; the lab body is EXP/EXP002/r3p/lab_body.py.
    python EXP/EXP002/r3p/build_lab.py"""
import json, os, textwrap
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
src = open(R + '/tmp/pub_1102/h481/code.py', encoding='utf-8').read()
i = src.index('R3P_MODS = {'); j = src.index('\n}\n', i) + 3
mods = src[i:j]
f0 = src.index('    @numba.njit(cache=False)\n    def modcos'); f1 = src.index('    Z = np.load(os.path.join(lib_dir, "lib_peaks.npz"))')
g0 = src.index('    def site_edits('); g1 = src.index('    def atom_env(')
head = open(os.path.join(os.path.dirname(__file__), 'lab_head.py'), encoding='utf-8').read()
body = open(os.path.join(os.path.dirname(__file__), 'lab_body.py'), encoding='utf-8').read()
consts = ('rxn = {k: [AllChem.ReactionFromSmarts(f"{s}>>[*:1]{g}") for s, g in v[1]] for k, v in R3P_MODS.items()}\n'
          'HM, EM, NA = 1.00782503207, 0.00054858, 22.98976928\nPT = Chem.GetPeriodicTable()\n')
code = (head + '\n# ---- verbatim from heliosli/casmi26-0-481 cell 24\n' + mods + '\n' + textwrap.dedent(src[f0:f1]) + '\n' + consts +
        textwrap.dedent(src[g0:g1]) + '# ---- end of verbatim block\n\n' + body)
compile(code, 'lab', 'exec')
OUT = R + '/EXP/EXP002/r3p/kernels/enveda-exp193-lab'; os.makedirs(OUT, exist_ok=True)
open(OUT + '/enveda_exp193_lab.py', 'w', encoding='utf-8').write(code)
meta = dict(id='rafiurrahman01/enveda-exp193-lab', title='enveda exp193 lab', code_file='enveda_exp193_lab.py', language='python',
            kernel_type='script', is_private=True, enable_gpu=False, enable_tpu=False, enable_internet=False,
            dataset_sources=['sanpier/casmi-spectrum-model-v1', 'vedrinjeliazkov/casmi26-scorer-wheels-1028'], competition_sources=['enveda-CASMI26-molecule-id-mass-spectra'],
            kernel_sources=['rafiurrahman01/enveda-exp189-prep', 'bgunshui/casmi26-scorer-train-public'], model_sources=[],
            docker_image='gcr.io/kaggle-private-byod/python@sha256:9a6bcfda6d03b2cd9aa347ee8c1bae62043328ed0f4afe9bda014e4f8bbf9435')
json.dump(meta, open(OUT + '/kernel-metadata.json', 'w'), indent=2)
print('built', OUT, len(code), 'chars')
