"""Build child-107 = child-106 (taeyangg4 public 0.495, unchanged) + one appended LVR cell (expA221, D-2026-11-20-21).

The LVR cell is EXP/EXP002/libverify/lvr_cell_template.py with the threshold and the similarity source
(EXP/EXP002/libverify/lvr_sim.py, SHA-256 pinned) filled in. Every child-106 cell stays byte-identical.
usage: python EXP/EXP002/kernels/build_c107.py <T>
"""
import hashlib, json, sys
from pathlib import Path

HERE = Path(__file__).parent
LV = HERE.parent / 'libverify'
T = float(sys.argv[1])
assert T in (0.10, 0.15, 0.20, 0.25, 0.30), T

src_dir = HERE / 'c106_taeyang_0495'
src_nb = src_dir / 'enveda-exp002-c106-taeyang-0495.ipynb'
C106_SHA = hashlib.sha256(src_nb.read_bytes()).hexdigest()
nb = json.loads(src_nb.read_text(encoding='utf-8'))
n_parent = len(nb['cells'])

sim_src = (LV / 'lvr_sim.py').read_text(encoding='utf-8')
sim_sha = hashlib.sha256(sim_src.encode('utf-8')).hexdigest()
tpl = (LV / 'lvr_cell_template.py').read_text(encoding='utf-8')
assert tpl.count('__LV_T__') == 1 and tpl.count('__LV_SIM_SRC__') == 1 and tpl.count('__LV_SIM_SHA__') == 1
cell = tpl.replace('__LV_T__', repr(T)).replace('__LV_SIM_SRC__', repr(sim_src)).replace('__LV_SIM_SHA__', sim_sha)
compile(cell, 'lvr_cell', 'exec')

md = ("## Ours · 4: LVR, library-verified rejection on the final list (child-107, expA221)\n\n"
      "The data page defines class 2 and 3 answers as structures with no public reference spectra, and a class-1 answer "
      "has public spectra that match the query. So a guess whose own public reference spectra (train.parquet, same "
      "ionization mode) all match the query poorly is wrong in every class. Such guesses move below the others; nothing is "
      f"added or removed. Threshold {T} (weighted spectral-entropy similarity), calibrated on enveda-np-examples. "
      "Rank 1 is protected when library_max >= 0.90 or when the external-library overlay set it. Any error keeps the "
      "input file byte for byte.\n")
nb['cells'].append({'cell_type': 'markdown', 'metadata': {}, 'source': md.splitlines(keepends=True)})
nb['cells'].append({'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [],
                    'source': cell.splitlines(keepends=True)})

out = HERE / 'c107_lvr'
out.mkdir(exist_ok=True)
code_file = 'enveda-exp002-c107-lvr.ipynb'
(out / code_file).write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')

# checks: parent cells unchanged, one markdown + one code cell appended
back = json.loads((out / code_file).read_text(encoding='utf-8'))
parent = json.loads(src_nb.read_text(encoding='utf-8'))
assert len(back['cells']) == n_parent + 2
for a, b in zip(parent['cells'], back['cells'][:n_parent]):
    assert ''.join(a['source']) == ''.join(b['source']) and a['cell_type'] == b['cell_type'], 'parent cell changed'
assert ''.join(back['cells'][-1]['source']) == cell

meta = json.loads((src_dir / 'kernel-metadata.json').read_text(encoding='utf-8'))
meta.update(id='rafiurrahman01/enveda-exp002-c107-lvr', title='enveda exp002 c107 lvr', code_file=code_file,
            is_private=True)
assert meta['enable_gpu'] and not meta['enable_internet']
(out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
print(json.dumps(dict(c106_sha256=C106_SHA, sim_sha256=sim_sha, threshold=T, cells=len(back['cells']),
                      out=str(out / code_file)), indent=1))
