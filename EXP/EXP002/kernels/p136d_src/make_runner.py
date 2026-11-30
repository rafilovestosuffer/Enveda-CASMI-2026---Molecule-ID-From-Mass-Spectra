"""Writes p136d_src/vt_runner.py = the public 0.512 tier runner (ps512_src, embedded) + our r2b in the molecule logits
(D-2026-12-01-01). Exact anchored replacements; every anchor must occur once. Without cfg DFP the runner behaves as the public one."""
import ast, base64, hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ps = (HERE.parent / 'ps512_src' / 'tier_cell_ps512.py').read_text(encoding='utf-8')
line = [l for l in ps.split('\n') if l.startswith('_VT_FILES = ')]
assert len(line) == 1
files = {k: base64.b64decode(v) for k, v in ast.literal_eval(line[0][len('_VT_FILES = '):]).items()}
src = files['vt_runner.py'].decode('utf-8')
assert '\r' not in src

A1 = "    assert bank.nbits == nbits, (bank.nbits, nbits)\n"
B1 = A1 + '''    # D-2026-12-01-01: our DreamsFP-v2 r2b in the molecule logits, z = (1 - w) z_bank + w z_r2b (cfg DFP = dict(ckpt, dm, sha, w, loud))
    DFP = CFG.pop('DFP', None); bank_O = None; n_dfp = 0; n_dfp_err = 0; t_dfp = 0.0; ddev = None
    if DFP:
        try:
            import hashlib as _hl, importlib.util as _ilu, math as _m
            assert _hl.sha256(open(DFP['dm'], 'rb').read()).hexdigest() == DFP['sha'], 'dreams_model.py differs from the pinned file'
            _sp = _ilu.spec_from_file_location('dreams_model', DFP['dm']); _dm = _ilu.module_from_spec(_sp)
            sys.modules['dreams_model'] = _dm; _sp.loader.exec_module(_dm)

            def _ff(self, x):                     # exact-phase Fourier features, as in training (dfp_train.py; child-054 / -062 loader)
                with torch.autocast(device_type=x.device.type, enabled=False):
                    t = _dm._hi(x) * self.b
                    r = t - torch.round(t)
                    a = (2 * _m.pi) * r
                    return torch.cat((torch.cos(a), torch.sin(a)), dim=-1)
            _dm.FourierFeatures.forward = _ff

            def _load_dfp(path, device='cuda'):
                ck = torch.load(path, map_location='cpu', weights_only=False)
                assert isinstance(ck, dict) and ck.get('arch') == 'dreams_fp' and ck.get('fourier') == 'exact_phase', 'not a dreams_fp checkpoint'
                bc = dict(ck['bcfg']); bc['ssl_heads'] = False
                mdl = _dm.DreamsFP(_dm.FPCfg(**ck['fcfg']), _dm.BackboneCfg(**bc)); mdl.load_state_dict(ck['model'])
                return mdl.to(device).eval()
            _orig_load = fpnet.load_model
            fpnet.load_model = _load_dfp
            try:
                ddev = 'cuda' if torch.cuda.is_available() else 'cpu'
                try:
                    bank_O = fpnet.ModelBank([DFP['ckpt']], device=ddev)
                except Exception as _e:
                    if ddev == 'cpu':
                        raise
                    print('dfp: GPU load failed, CPU instead:', repr(_e), flush=True); ddev = 'cpu'
                    bank_O = fpnet.ModelBank([DFP['ckpt']], device=ddev)
            finally:
                fpnet.load_model = _orig_load
            assert bank_O.nbits == nbits, (bank_O.nbits, nbits)
            assert type(bank_O.models[0]).__name__ == 'DreamsFP', type(bank_O.models[0]).__name__
            print(f"dfp: r2b loaded on {ddev}: {DFP['ckpt']} (w {float(DFP['w']):.4f})", flush=True)
        except Exception:
            import traceback; traceback.print_exc()
            if MAXM or DFP.get('loud'):
                raise
            bank_O = None; print('DFP FAILED: plain logits kept', flush=True)
'''
A2 = ("        try:\n"
      "            z = vc.molecule_logits(bank, spectra)\n"
      "        except Exception as e:\n"
      "            print('ERROR logits', mid, repr(e), flush=True); z = None\n")
B2 = A2 + '''        if z is not None and bank_O is not None:
            _t = time.time(); zO = None
            for _try in (0, 1):
                try:
                    zO = vc.molecule_logits(bank_O, spectra)
                    break
                except Exception as e:
                    print('ERROR dfp logits', mid, ddev, repr(e), flush=True); zO = None
                    if MAXM or ddev == 'cpu' or _try:
                        break
                    bank_O.models = [_mm.to('cpu') for _mm in bank_O.models]; bank_O.device = ddev = 'cpu'   # CUDA trouble: CPU from here on
                    torch.cuda.empty_cache(); print('dfp: moved to CPU', flush=True)
            if zO is not None and np.isfinite(zO).all():
                _w = float(DFP['w']); z = ((1.0 - _w) * z.astype(np.float64) + _w * zO.astype(np.float64)).astype(np.float32); n_dfp += 1
            else:
                n_dfp_err += 1
                if MAXM:
                    raise RuntimeError(f'dfp logits missing for {mid}')
            t_dfp += time.time() - _t
'''
A3 = "    del bank\n"
B3 = '''    if DFP:
        print(f'dfp: r2b logits for {n_dfp} of {len(tasks)} molecules ({n_dfp_err} missing, {t_dfp:.0f}s on {ddev})', flush=True)
        if bank_O is not None:
            del bank_O
            if ddev == 'cuda':
                torch.cuda.empty_cache()
        if MAXM or DFP.get('loud'):
            assert n_dfp >= 0.8 * max(1, len(tasks)), f'r2b logits missing for too many molecules ({n_dfp} of {len(tasks)})'
''' + A3
for a, b in ((A1, B1), (A2, B2), (A3, B3)):
    assert src.count(a) == 1, a
    src = src.replace(a, b, 1)
compile(src, 'vt_runner.py', 'exec')
out = HERE / 'vt_runner.py'
out.write_bytes(src.encode('utf-8'))
print('vt_runner.py', len(src), hashlib.sha256(src.encode('utf-8')).hexdigest())
