"""child-013: v18 fork (parent c001, public 0.433) + one lever.

When lib_max < 0.5, promote a same-formula isomer from the top 5 only if both ICEBERG and GLACIER
beat the current rank 1 by more than 0.02. Confident library hits are not touched.

Fold-safe fold0_np, tautomer InChIKey14, popularity prior on, v18 config, paired bootstrap:
  lib      0.0000  [+0.0000, +0.0000]   0 flips / 241
  nospec   0.0000  [-0.0068, +0.0075]   6 flips / 244
  dbdrop  +0.0238  [+0.0089, +0.0407]  16 flips / 244

Margin 0 moves lib down (CI entirely below 0). This margin leaves every lib list unchanged.
lib_max < 0.9 makes the lib interval entirely negative, so the gate stays at 0.5.

    python EXP/EXP002/children/child-013/build.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from v18_child import build  # noqa: E402

FN_OLD = "    return [smi_of[k] for k in order], order, [sc[k] for k in order]\n\nif ENG:"
FN_NEW = """    return [smi_of[k] for k in order], order, [sc[k] for k in order]

def _iso_agree(smis, ice, gl, formula, score_key, topk=5, margin=0.02):
    # child-013: both forward models must beat rank 1 by more than margin. A missing score blocks the swap.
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

if ENG:"""

INIT_OLD = "    changed = n_ice = 0; out = []"
INIT_NEW = "    changed = n_ice = 0; out = []; _ISO_FLIPS = 0   # child-013"

CALL_OLD = "            vs = fsm[:25]\n        out.append((mid, ';'.join(vs[:25]) if vs else 'CCO'))"
CALL_NEW = """            vs = fsm[:25]
        _iso_row = BASE.get(mid, BASE.get(str(mid)))
        _iso_lib = _iso_row[2] if isinstance(_iso_row, (list, tuple)) and len(_iso_row) > 2 else None
        if _iso_lib is not None and _iso_lib < 0.5:   # child-013: weak library evidence only
            _iso_ice = ICE_SCORES.get(str(mid), {}) if isinstance(ICE_SCORES, dict) else {}
            _iso_new = _iso_agree(vs, _iso_ice, gl_of(mid), _form2, chem.score_key)
            _ISO_FLIPS += int(bool(vs) and bool(_iso_new) and _iso_new[0] != vs[0])
            vs = _iso_new
        out.append((mid, ';'.join(vs[:25]) if vs else 'CCO'))"""

PRINT_OLD = "    fs.to_csv('submission.csv', index=False)\n\n# ── DreaMS Safe Tail Injection for Candidate-Sparse Queries"
PRINT_NEW = ("    fs.to_csv('submission.csv', index=False)\n"
             "    print('child-013 isomer agreement swaps', _ISO_FLIPS)\n\n"
             "# ── DreaMS Safe Tail Injection for Candidate-Sparse Queries")


def main():
    print("built", build(
        "enveda-exp002-c013-iso-agree",
        [(FN_OLD, FN_NEW), (INIT_OLD, INIT_NEW), (CALL_OLD, CALL_NEW), (PRINT_OLD, PRINT_NEW)],
    ))


if __name__ == "__main__":
    main()
