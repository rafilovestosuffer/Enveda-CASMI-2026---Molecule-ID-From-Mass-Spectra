"""Write the patch JSON for the fold-safe validation kernels (EXP002 harness runs). Usage:
python EXP/EXP002/patches/val_fold0np.py <out.json> <VAL_SET> <VAL_PURGE> <FP_BANK> <PC_JOIN_N> <VAL_MAX_SPEC>
"""
import json
import sys

out, val_set, purge, bank, join_n, max_spec = sys.argv[1:7]
old_cfg = ("CFG.update({'VERSION': 'v12a-v4b-pcjoin50-lib07', 'POP_MU': 0.25, 'FRAG_LAM': 0.5, 'FRAG_MODE': 'gap', "
           "'ICE_LAM_LIB': 0.0, 'GL_LAM_LIB': 0.0, 'PC_JOIN_N': 50, 'PC_JOIN_MAX_LIB': 0.7})")
new_cfg = old_cfg + (
    f"\nCFG.update({{'VALIDATION': True, 'VAL_SET': '{val_set}', 'VAL_PURGE': '{purge}', 'FP_BANK': '{bank}', "
    f"'PC_JOIN_N': {int(join_n)}, 'PC_JOIN_MAX_LIB': 0.7 if {int(join_n)} else None, 'VAL_MAX_SPEC': {int(max_spec)}, "
    f"'DUMP_STAGES': True, 'VERSION': 'exp002-val-{val_set}-{purge}-{bank}-join{int(join_n)}'}})"
)
old_tail = "sub.head()"
new_tail = """# EXP002 harness export: forward-model glue + popularity array for local fusion replay
import shutil as _sh
os.makedirs(os.path.join(WORK, 'fwd'), exist_ok=True)
for _n in ('fuse.py', 'gl_fuse.py'):
    try:
        _sh.copy(find(f'**/{_n}'), os.path.join(WORK, 'fwd', _n))
    except Exception as _e:
        print('export', _n, 'failed', repr(_e))
if POOL_POP is not None:
    np.save(os.path.join(WORK, 'pool_pop.npy'), POOL_POP.astype(np.float32))
sub.head()"""
json.dump([[old_cfg, new_cfg], [old_tail, new_tail]], open(out, "w"), indent=1)
print("wrote", out)
