"""Parity check for child-054: the PubChem channel's inference path (casmi.fpnet.ModelBank on fpnet.collate items, i.e.
DreamsFP.forward -> fp_to_dreams_spec on the device) must give the same logits as the training-time evaluation path
(dfp_train.dreams_batch_np -> forward_spec) for the same frozen evaluation items, and the same window ranks.

usage (CPU kernel with casmi26-training-code, spec-cache, v2-pool attached and the training kernel as kernel source):
    python dfp_parity.py <ckpt_path> <training_code_dir> <work_dir_with_work/> [n_items]
Writes parity.json: max |dz|, rank agreement on np items, and the ModelBank logits' model types.
"""
import os, sys, json, time, math, importlib.util
import numpy as np, torch

ckpt, TC, WORK = sys.argv[1:4]
N = int(sys.argv[4]) if len(sys.argv) > 4 else 256
sys.path.insert(0, TC)
os.chdir(WORK)
spec = importlib.util.spec_from_file_location('dfp_train', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dfp_train.py'))
T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)
cfg = dict(T.DEFAULTS, tc=TC, work=WORK, device='cpu')
dm, v2 = T.setup_modules(cfg)
from casmi.traindata import Data
from casmi import fpnet
D = Data('cpu', holdout_folds=('np', 'nplib', 'syn', 'plusk', 'twin'))
ev = T.make_evaluator(v2, D, extra=False)
sel = np.flatnonzero(ev.Q.qset.values == 'np')[:N]
items = [ev.items[i] for i in sel]
ck = torch.load(ckpt, map_location='cpu', weights_only=False)
arch = ck['arch']
# path 1: training-time evaluation
bc = dict(ck['bcfg']); bc['ssl_heads'] = False
m1 = (dm.DreamsFPI if arch == 'dreams_fp_instr' else dm.DreamsFP)(dm.FPCfg(**ck['fcfg']), dm.BackboneCfg(**bc))
m1.load_state_dict(ck['model']); m1.eval()
instr = [0] * len(items) if arch == 'dreams_fp_instr' else None
Z1 = T.eval_logits(m1, dm, items, dict(cfg, eval_bs=64), torch.device('cpu'), None, instr)
# path 2: the child-054 runner code (copied from children/child-054/build.py NEW block, generic loader)
import re
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'children', 'child-054', 'build.py'), encoding='utf-8').read()
ns = {}
exec(compile(src.split('\nNEW = ')[0] + '\n', 'b', 'exec'), ns)            # module header + OLD
block = re.search(r'\nNEW = \((.*?)\)\n\n\n', src, re.S).group(1)
new_code = eval('(' + block + ')').replace('{ckpt}', os.path.basename(ckpt))
new_code = new_code.replace("sorted(glob.glob('/kaggle/input/**/" + os.path.basename(ckpt) + "', recursive=True), key=len)", repr([ckpt]))
new_code = new_code.replace("sorted(glob.glob('/kaggle/input/**/dreams_ft/dreams_model.py', recursive=True), key=len)[0]",
                            repr(os.path.join(TC, 'dreams_ft', 'dreams_model.py')))
V3MOD = os.path.dirname(cfg.get('fpnet_a', '')) if cfg.get('fpnet_a') else None
lines = [l[4:] for l in new_code.splitlines()]
code = '\n'.join(l for l in lines if not l.startswith('models = sorted(glob.glob(os.path.join(V3MOD') and not l.startswith('assert len(models) == 2'))
code = 'models = []\n' + code
g = dict(torch=torch, glob=__import__('glob'), os=os, sys=sys, fpnet=fpnet, np=np)
exec(code, g)
bank = g['bank']
Z2 = torch.from_numpy(bank.logits_el(items, bs=64)[0])
dz = (Z1 - Z2).abs().max().item()
# rank agreement inside each item's pool window
agree = 0
for k, i in enumerate(sel):
    lo, hi = int(ev.lo[i]), int(ev.hi[i]); t = int(ev.Q.pid.values[i]) - lo
    FPw = fpnet.unpack_gpu(D.PFP[lo:hi], D.nbits)
    r1 = int((FPw @ Z1[k] > (FPw @ Z1[k])[t]).sum()); r2 = int((FPw @ Z2[k] > (FPw @ Z2[k])[t]).sum())
    agree += int(r1 == r2)
out = dict(arch=arch, n=len(items), max_abs_dz=dz, rank_agree=agree / len(items),
           bank_types=[type(m).__name__ for m in bank.models])
print(json.dumps(out))
json.dump(out, open('/kaggle/working/parity.json' if os.path.isdir('/kaggle/working') else 'parity.json', 'w'))
