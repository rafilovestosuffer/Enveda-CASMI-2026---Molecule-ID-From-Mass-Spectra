"""child-014: child-009 plus the child-013 isomer swap, applied after the metric-fusion overlays.

child-009 rewrites submission.csv in later cells, so the swap is a final cell, not a mid-fusion edit.
When lib_max < 0.5, promote a same-formula top-5 isomer only if both forward models beat rank 1 by > 0.02.

    python EXP/EXP002/children/child-014/build.py
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "EXP/EXP002/kernels/c009_mfcb_fuse80_iceonly/enveda-exp002-c009-mfcb-fuse80-iceonly.ipynb"
SLUG = "enveda-exp002-c014-c009-iso"

CELL = r'''
# child-014: last pass. Overlays above have already written submission.csv.
def _iso_agree(smis, ice, gl, formula, score_key, topk=5, margin=0.02):
    if not smis or len(smis) < 2:
        return list(smis)
    def _fin(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and v not in (float('inf'), float('-inf'))
    def _fwd(d, smi):
        if not isinstance(d, dict) or not smi:
            return None
        v = d.get(smi)
        return float(v) if _fin(v) else None
    head = smis[0]
    try:
        f0 = formula(head)
    except Exception:
        return list(smis)
    hk = score_key(head) if score_key else head
    best, gain = head, margin
    for s in list(smis)[1:topk]:
        try:
            fs = formula(s)
        except Exception:
            continue
        if fs != f0:
            continue
        sk = score_key(s) if score_key else s
        if sk == hk:
            continue
        deltas, blocked = [], False
        for d in (ice, gl):
            a, b = _fwd(d, s), _fwd(d, head)
            if a is None or b is None:
                blocked = True
                break
            deltas.append(a - b)
        if blocked or not deltas or any(x <= margin for x in deltas):
            continue
        g = min(deltas)
        if g > gain:
            best, gain = s, g
    if best == head:
        return list(smis)
    return [best] + [s for s in smis if s != best]

_iso_sub = pd.read_csv('submission.csv')
_iso_rows, _ISO_FLIPS = [], 0
for _mid, _smi in zip(_iso_sub.molecule_id, _iso_sub.smiles):
    vs = [x for x in str(_smi).split(';') if x and x != 'CCO']
    _iso_row = BASE.get(_mid, BASE.get(str(_mid)))
    _iso_lib = _iso_row[2] if isinstance(_iso_row, (list, tuple)) and len(_iso_row) > 2 else None
    if _iso_lib is not None and _iso_lib < 0.5 and vs:
        _iso_ice = ICE_SCORES.get(str(_mid), {}) if isinstance(ICE_SCORES, dict) else {}
        _iso_gl = gl_of(_mid)
        _iso_new = _iso_agree(vs, _iso_ice, _iso_gl, _form2, chem.score_key)
        _ISO_FLIPS += int(bool(_iso_new) and _iso_new[0] != vs[0])
        vs = _iso_new
    _iso_rows.append((_mid, ';'.join(vs[:25]) if vs else 'CCO'))
_iso_out = pd.DataFrame(_iso_rows, columns=['molecule_id', 'smiles'])
assert list(_iso_out.molecule_id) == list(_iso_sub.molecule_id)
assert _iso_out.smiles.map(lambda s: 1 <= len(s.split(';')) <= 25).all()
_iso_out.to_csv('submission.csv', index=False)
print('child-014 isomer agreement swaps', _ISO_FLIPS, 'of', len(_iso_out))
'''


def main():
    nb = json.loads(SRC.read_text(encoding="utf-8"))
    nb["cells"].append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                        "source": [CELL]})
    nb["cells"].insert(0, {"cell_type": "markdown", "metadata": {}, "source": [__doc__]})
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("".join(c["source"]), SLUG, "exec")
    out = ROOT / "EXP/EXP002/kernels/c014_c009_iso"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{SLUG}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    meta = json.loads((SRC.parent / "kernel-metadata.json").read_text(encoding="utf-8"))
    meta.update(id=f"rafiurrahman01/{SLUG}", title=SLUG.replace("-", " "), code_file=f"{SLUG}.ipynb",
                is_private=True, enable_internet=False)
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print("built", out)


if __name__ == "__main__":
    main()
