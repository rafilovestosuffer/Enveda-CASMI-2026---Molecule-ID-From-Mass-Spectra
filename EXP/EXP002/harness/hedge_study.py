"""expA80: rank-2 hedge for the head that fusion overrode (CPU replay on the child-028 stack, aggregates only).

expA79: on every panel the commonest lost head is the PRE-FUSION top-1 (engine 1 base list after the PubChem merge /
promotion): it is right and the fused list puts something else first (NPX dbdrop 47 promoted-PubChem + 17 generated,
class-3 sim 35 generated, fold0_np nospec 90 pool). Engine 2 is the reason fusion overrides it, and most panels lack
engine-2 truths (blind spot), so this study is decided only with the nospece2 panel (both pools hold the truth).

Variants (fixed 16 Oct 2026 before any nospece2 number exists), each a last step after E2R2 on child-028 (e1all_lock):
  pre2_all  : if the pre-fusion top-1 is not the final top-1, insert it at final rank 2
  pre2_gen  : only when it is engine 1's generated base top-1 (= child-029's rule)
  pre2_pc   : only when it is a promoted PubChem-only candidate (not in the engine-1 base list)
  pre2_pool : only when it is an engine-1 pool candidate
  pclock    : promoted PubChem-only pre-fusion top-1 locked at final rank 1
PRE-REGISTERED RULE: a variant is a candidate iff NPX lib, fold0_np lib and **nospece2** deltas are all >= -0.003 and the
NPX dbdrop delta has paired CI low > 0 (fold0_np nospec is reported but not used: its engine 2 lacks the truth by
construction). Without the nospece2 panel the study only prints a preview and never declares a candidate.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import production_replay as PR  # noqa: E402
import npx_validation as NV  # noqa: E402
import c027_stack_study as S  # noqa: E402
import gen_study as G  # noqa: E402

NOSPECE2 = ("nospece2", "enveda-exp002-npx-nospece2-ccby", False)
VARIANTS = ("pre2_all", "pre2_gen", "pre2_pc", "pre2_pool", "pclock")
HEDGE_BLOCK = """
if HEDGE_MODE:
    _hs = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
    _hrows = []
    for _hm, _hv in zip(_hs.molecule_id, _hs.smiles):
        _ht = _hv.split(';')
        _hp = (PREFUSION_LISTS.get(_hm) or [None])[0]
        _hb = BASE_TAIL_CANDIDATES.get(_hm) or []
        if _hp and _ht and metric_identity(_ht[0]) != metric_identity(_hp):
            _src = 'gen' if GEN_TOP.get(_hm) == _hp else ('pool' if _hp in _hb else 'pc')
            _want = {'pre2_all': True, 'pre2_gen': _src == 'gen', 'pre2_pc': _src == 'pc',
                     'pre2_pool': _src == 'pool', 'pclock': _src == 'pc'}[HEDGE_MODE]
            if _want:
                _hk = metric_identity(_hp)
                _rest = [t for t in _ht if metric_identity(t) != _hk]
                _ht = ([_hp] + _rest)[:25] if HEDGE_MODE == 'pclock' else (_rest[:1] + [_hp] + _rest[1:])[:25]
                HEDGE_TAGS[_src] = HEDGE_TAGS.get(_src, 0) + 1
        _hrows.append((_hm, ';'.join(_ht)))
    pd.DataFrame(_hrows, columns=['molecule_id', 'smiles']).to_csv('submission.csv', index=False)
    json.dump(HEDGE_TAGS, open(HEDGE_TAG_PATH, 'w'))
"""


def run(tag, panel, class3):
    data, frag_path = G.load(panel, class3)
    truth = {m: data["key"](s) for m, s in data["lab"]["smiles"].items()}
    gpath = S.CACHE / f"gentop_{tag}.json"
    gpath.write_text(json.dumps(G.gen_top(data)))
    out, rr = dict(panel=tag, molecules=len(truth)), {}
    for mode in (None,) + VARIANTS:
        name = mode or "e1all_lock"
        cells = S.cells_for(S.VARIANTS["e1all_lock"])
        cov, tags = S.CACHE / f"cov_h_{tag}_{name}.json", S.CACHE / f"e2r2_h_{tag}_{name}.json"
        htag = S.CACHE / f"htag_{tag}_{name}.json"
        cells["overlay"] = (f"FRAG_ALL = json.load(open(r'{frag_path}'))\nFRAG_MISSING = [0]\nE2R2_TAGS = {{}}\n"
                            f"FRAG_COV_PATH = r'{cov}'\nE2R2_TAG_PATH = r'{tags}'\n") + cells["overlay"]
        cells["consensus"] += (f"\nHEDGE_MODE = {mode!r}\nGEN_TOP = json.load(open(r'{gpath}'))\nHEDGE_TAGS = {{}}\n"
                               f"HEDGE_TAG_PATH = r'{htag}'\n" + HEDGE_BLOCK)
        sub, _, _ = PR.replay(data, "c009", cells)
        lists = dict(zip(sub.molecule_id.astype(str), sub.smiles.str.split(";")))
        out[name], rr[name] = NV.score_lists(lists, truth, data["key"])
        if mode:
            out[name]["applied"] = json.loads(htag.read_text()) if htag.exists() else {}
    for mode in VARIANTS:
        dl, lo, hi = PR.H.bootstrap_delta(rr[mode], rr["e1all_lock"])
        d = rr[mode] - rr["e1all_lock"]
        out[f"{mode}_vs_e1all_lock"] = dict(delta=dl, ci=[lo, hi], wins=int((d > 0).sum()), losses=int((d < 0).sum()))
    return out


def main():
    panels = list(G.PANELS)
    have_n2 = (S.VAL / NOSPECE2[1] / "npx" / "stage_cache").exists()
    if have_n2:
        panels.append(NOSPECE2)
    res = [run(*p) for p in panels]
    pan = {r["panel"]: r for r in res}
    verdict = {}
    for mode in VARIANTS:
        d = {k: v[f"{mode}_vs_e1all_lock"] for k, v in pan.items()}
        ok = (have_n2 and d["npx-lib"]["delta"] >= -0.003 and d["f0-lib"]["delta"] >= -0.003
              and d["nospece2"]["delta"] >= -0.003 and d["npx-dbdrop"]["ci"][0] > 0)
        verdict[mode] = dict(candidate=bool(ok), **{k: round(v["delta"], 4) for k, v in d.items()})
    out = dict(nospece2_present=have_n2, panels=res, verdict=verdict)
    dest = Path(os.environ.get("OUT", S.VAL / ("hedge_study.json" if have_n2 else "hedge_study_preview.json")))
    dest.write_text(json.dumps(out, indent=1, default=float))
    print(("FINAL" if have_n2 else "PREVIEW (no nospece2: no candidate can be declared)"), json.dumps(verdict, indent=1))


if __name__ == "__main__":
    main()
