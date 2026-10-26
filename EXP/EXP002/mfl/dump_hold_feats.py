"""Dump the expA179 HOLD-180 per-candidate feature table (learned_fusion.build()) to reports/val/mfl/hold_feats.parquet
so later analyses (expA180) do not rebuild it.
    python EXP/EXP002/mfl/dump_hold_feats.py
"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
_s = importlib.util.spec_from_file_location('lf', ROOT / 'EXP/EXP002/mfl/learned_fusion.py')
LF = importlib.util.module_from_spec(_s); _s.loader.exec_module(LF)

if __name__ == '__main__':
    df = LF.build()
    df['key'] = df['key'].astype(str)
    out = ROOT / 'reports/val/mfl/hold_feats.parquet'
    df.to_parquet(out); print('written', out, df.shape, df.mol.nunique())
