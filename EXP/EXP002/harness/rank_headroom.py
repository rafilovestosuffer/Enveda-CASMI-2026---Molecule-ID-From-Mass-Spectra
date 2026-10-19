"""Where does the truth sit in child-035's final lists (arbiter + rank-2 hedge, c027 base)? Counts only."""
import os, sys, json
from collections import Counter
os.environ.setdefault("ARB_BASE_VARIANT", "c027r"); os.environ["ARB_R2"] = "1"
os.environ.setdefault("ARB_MODEL_OUT", "EXP/EXP002/children/child-033/arbiter_model.json")
sys.path.insert(0, "EXP/EXP002/harness")
import arbiter_parity as AP, arbiter_study as A, gen_study as GS
from pathlib import Path
model = json.loads(Path(os.environ["ARB_MODEL_OUT"]).read_text())
res = {}
for name, panel, c3 in A.PANELS:
    data, fp = GS.load(panel, c3)
    lists = AP.notebook_lists(data, fp, f"hr_{name}", model)
    key = data["key"]; c = Counter(); union_hit = 0
    for m, s in data["lab"]["smiles"].items():
        t = key(s); lst = lists.get(str(m), [])
        r = next((i for i, x in enumerate(lst[:25], 1) if key(x) == t), None)
        c["1" if r == 1 else "2" if r == 2 else "3-5" if r and r <= 5 else "6-10" if r and r <= 10 else "11-25" if r else "absent"] += 1
        b = data["base"].get(str(m)) or [[]]; pc = (data["pc"].get(str(m)) or {}).get("pc", []); eng = (data["eng"].get(str(m)) or {}).get("smiles", [])
        union_hit += int(any(key(x) == t for x in list(b[0]) + list(pc) + list(eng)))
    res[name] = dict(rank=dict(c), truth_in_any_source_list=union_hit)
print(json.dumps(res, indent=1))
Path("reports/val/rank_headroom_c035.json").write_text(json.dumps(res, indent=1))
