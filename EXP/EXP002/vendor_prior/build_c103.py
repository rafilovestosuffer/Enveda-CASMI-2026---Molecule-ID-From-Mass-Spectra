"""Build child-103 = child-100 unchanged + the expA217 vendor-prior cell after the ExtLib overlay (D-2026-11-17-02).
python EXP/EXP002/vendor_prior/build_c103.py"""
import json, copy
from pathlib import Path

R = Path(__file__).resolve().parents[3]
src = R / 'EXP/EXP002/kernels/c100_net_lam035'
dst = R / 'EXP/EXP002/kernels/c103_vendor_prior'
dst.mkdir(parents=True, exist_ok=True)
nb = json.loads((src / 'enveda-exp002-c100-net-lam035.ipynb').read_text(encoding='utf-8'))
cells = nb['cells']

# header: replace child-100's added note with child-103's
h = ''.join(cells[0]['source'])
assert h.startswith('# enveda exp002 child-100'), h[:80]
cells[0]['source'] = [
    '# enveda exp002 child-103 (CUET_AL_Masaar)\n', '\n',
    'child-100 (unchanged copy of Rogers Johnson\'s public `rogersjohnson/casmi26-l4-lam035`, public LB 0.492: alex chilton\'s\n',
    '`casmi26-lb-0-488-peaks-to-structures-network` with N-1c `LAM` 0.35) plus one last cell: a vendor reference-standard prior\n',
    '(AnalytiCon Discovery NPs + PhytoLab phyproof keys from COCONUT 2026-11, CC0; idea from Heliosli\'s MEGx prior). Molecules\n',
    'with a strong library match (>= 0.90) or an ExtLib rank-1 change are left alone; otherwise a catalogue member at rank 2 or 3\n',
    'moves to rank 1 when rank 1 is not in the catalogue. All credits and licences of the upstream notebooks and datasets are\n',
    'kept below unchanged.\n']

# insert the overlay cell right after the ExtLib overlay cell
idx = [i for i, c in enumerate(cells) if c['cell_type'] == 'code' and '_apex_extlib_overlay()' in ''.join(c['source'])]
assert len(idx) == 1, idx
code = (R / 'EXP/EXP002/vendor_prior/overlay_cell.py').read_text(encoding='utf-8')
new = dict(cell_type='code', execution_count=None, metadata={}, outputs=[],
           source=[l for l in code.splitlines(keepends=True)])
cells.insert(idx[0] + 1, new)
(dst / 'enveda-exp002-c103-vendor-prior.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding='utf-8')

meta = json.loads((src / 'kernel-metadata.json').read_text())
meta['id'] = 'rafiurrahman01/enveda-exp002-c103-vendor-prior'
meta['title'] = 'enveda exp002 c103 vendor prior'
meta['code_file'] = 'enveda-exp002-c103-vendor-prior.ipynb'
meta['dataset_sources'] = meta['dataset_sources'] + ['rafiurrahman01/casmi26-vendor-catalogue']
(dst / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2))
(dst / 'message.txt').write_text(
    'exp002 child-103 = child-100 (public rogersjohnson l4-lam035, 0.492) + vendor reference-standard prior: '
    'AnalytiCon MEGx + PhytoLab keys (COCONUT 2026-11), rank 2-3 member -> rank 1 when rank 1 is not in it, '
    'library_max < 0.90 and no ExtLib rank-1 change; expA217 pre-registered; D-2026-11-17-02')
print('cells', len(cells), 'inserted at', idx[0] + 1, '->', dst)
