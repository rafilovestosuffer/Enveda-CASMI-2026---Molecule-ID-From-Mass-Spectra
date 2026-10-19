"""expA94: where does each stack lose the truth? CPU replay, aggregate counts only (no SMILES, no per-molecule rows).

    .venv/Scripts/python.exe EXP/EXP002/harness/loss_anatomy.py [DBDROP_DUMP_PANEL]   (default: the production A dump)

Panels: NPX dbdrop and the class-3 simulation (dbdrop + truth purged from PubChem, class3_study.purge_pc), optionally
NPX lib. Stacks: child-028 (e1all_lock), child-029 (+ generated top-1 at rank 2), child-030 (+ generated top-1 lock).
Per molecule, one outcome:
  ok1                     final rank 1
  top25:<who>             truth in the final top 25 but not first; <who> = source of the final top-1:
                          gen (engine-1 generated candidate), pool (engine-1 database candidate), pc (PubChem list),
                          eng (engine-2 list), other
  lost                    truth in some candidate list (engine 1 / PubChem / engine 2) but not in the final top 25
  absent                  truth in no candidate list (not generated, not retrievable)
Plus, for molecules whose truth engine 1 generated: base rank 1?, pre-fusion rank 1?, final rank 1? per stack.
Diagnostic only (no rule): it says which lever (generator recall, generated ranking, fusion) holds the remaining loss.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import production_replay as PR  # noqa: E402
import c027_stack_study as S  # noqa: E402
import gen_study as GS  # noqa: E402

STACKS = (("c028", None), ("c029", "r2"), ("c030", "lock"))


def run_stack(data, frag_path, tag, mode, variant="e1all_lock"):
    cells = S.cells_for(S.VARIANTS[variant])
    cov, tags, gtag = (S.CACHE / f"{p}_anat_{tag}.json" for p in ("cov", "e2r2", "gtag"))
    cells["overlay"] = (f"FRAG_ALL = json.load(open(r'{frag_path}'))\nFRAG_MISSING = [0]\nE2R2_TAGS = {{}}\n"
                        f"FRAG_COV_PATH = r'{cov}'\nE2R2_TAG_PATH = r'{tags}'\n") + cells["overlay"]
    if mode:
        gpath = S.CACHE / f"gentop_anat_{tag}.json"
        gpath.write_text(json.dumps(GS.gen_top(data)))
        cells["consensus"] += (f"\nGEN_MODE = {mode!r}\nGEN_TOP = json.load(open(r'{gpath}'))\nGEN_TAGS = [0]\n"
                               f"GEN_TAG_PATH = r'{gtag}'\n" + GS.GEN_BLOCK)
    seen = {}

    def obs(stage, ns):
        if stage == "consensus" and "PREFUSION_LISTS" in ns:
            seen["pre"] = {str(k): list(v) for k, v in ns["PREFUSION_LISTS"].items()}
    sub, _, _ = PR.replay(data, "c009", cells, observer=obs)
    return dict(zip(sub.molecule_id.astype(str), sub.smiles.str.split(";"))), seen.get("pre", {})


def anatomy(name, data, frag_path):
    key = data["key"]
    truth = {str(m): key(s) for m, s in data["lab"]["smiles"].items()}
    out = {}
    for sname, mode in STACKS:
        final, pre = run_stack(data, frag_path, f"{name}_{sname}", mode)
        cnt, gen = Counter(), Counter()
        for m, t in truth.items():
            base = data["base"].get(m) or [[], [], 0, [], []]
            bkeys = [key(s) for s in base[0]]
            gen_keys = {key(s) for s, f in zip(base[0], base[4]) if str(f).endswith("|gen")}
            pc_keys = {key(s) for s in ((data["pc"].get(m) or {}).get("pc", []))}
            eng_keys = {key(s) for s in ((data["eng"].get(m) or {}).get("smiles", []))}
            fk = [key(s) for s in final.get(m, [])[:25]]
            r = fk.index(t) + 1 if t in fk else None
            if r == 1:
                cnt["ok1"] += 1
            elif r is not None:
                top = fk[0]
                who = ("gen" if top in gen_keys else "pool" if top in bkeys else "pc" if top in pc_keys
                       else "eng" if top in eng_keys else "other")
                cnt[f"top25:{who}"] += 1
            elif t in set(bkeys) | pc_keys | eng_keys:
                cnt["lost"] += 1
            else:
                cnt["absent"] += 1
            if t in gen_keys:
                gen["generated"] += 1
                gen["base_rank1"] += int(bkeys[:1] == [t])
                pk = [key(s) for s in pre.get(m, [])[:1]]
                gen["prefusion_rank1"] += int(pk == [t])
                gen["final_rank1"] += int(r == 1)
                gen["final_top2"] += int(r is not None and r <= 2)
        out[sname] = dict(outcomes=dict(sorted(cnt.items())), generated_truths=dict(gen))
    return out


def main():
    dbdrop = (sys.argv[1:] or ["enveda-exp002-npx-dbdrop-full"])[0]
    res = {}
    for name, panel, c3 in (("npx-dbdrop", dbdrop, False), ("npx-class3", dbdrop, True),
                            ("npx-lib", "enveda-exp002-npx-lib-full", False)):
        data, fp = GS.load(panel, c3)
        res[name] = anatomy(f"{panel}_{name}", data, fp)
    dest = S.VAL / f"loss_anatomy_{dbdrop.replace('enveda-exp002-', '')}.json"
    dest.write_text(json.dumps(dict(rule="expA94 diagnostic (docstring); counts only", dbdrop_dump=dbdrop, panels=res), indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
