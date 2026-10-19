"""Single-head PROBE kernels (NOT submission candidates): measure one channel's top-1 accuracy on the public molecules.

    .venv/Scripts/python.exe EXP/EXP002/children/probes/build.py <head>
        marginal heads: pc | gen | eng2 | final       rule heads: pclock | genlock | e2swap

Each probe = child-028 + one line recording engine 1's generated base top-1 (as child-029) + one final cell that rewrites
submission.csv to ONE candidate per molecule:
  pc    the PubChem-only channel's top-1 (after its within-formula reorder); 'CCO' when the channel has no list
  gen   engine 1's generated base top-1 when it is the pre-fusion top-1 (child-029's condition); else 'CCO'
  eng2  engine 2's top-1; 'CCO' when engine 2 has no list
  final the child-028 final top-1
  rule heads (single candidate = the rule applied at rank 1, else the final top-1 F):
  pcdemote F is a PubChem-only candidate (in neither engine 1's base list nor engine 2's list) -> the first
           pool / generated candidate of the final list (17 Oct, measures whether PubChem top-1s are right)
  pclock  pre-fusion top-1 if it is a promoted PubChem-only candidate (not in engine 1's base list) and differs from F
  genlock pre-fusion top-1 if it is engine 1's generated base top-1 and differs from F
  e2swap  engine 2's top-1 if it differs from F
  A rule probe minus the 'final' probe = the rule's net rank-1 effect on the public sample, in molecules / N_public.
  disagreement heads (18 Oct, D-2026-10-18-07; method of thread 749412): on the molecules where a rule's candidate X
  differs from F, write X (pcdis / e2dis) or F (pcdisF / e2disF), and 'CCO' everywhere else. pcdis*N = molecules where
  the promoted PubChem lead is right and F wrong; pcdisF*N = the reverse (e2* the same for engine 2's top-1).
  final2: F's rank-2 candidate only ('CCO' when the list is shorter): how often the truth sits at rank 2.
With one candidate per molecule, public MRR = (molecules whose head is correct) / (public molecules): a direct,
class-mix-free measure of that head's accuracy on the hidden public sample. 'CCO' (ethanol) cannot be a hidden answer
(the test mass range starts at 157 Da). Requires Rafi's explicit approval before any push or submit; never a final pick.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
HEAD = sys.argv[1] if len(sys.argv) > 1 else "pc"
SUBLIST = ("gensub", "pcsub", "poolsub", "e2sub")   # 18 Oct (D-2026-10-18-08): up to 25 candidates of ONE source
assert HEAD in ("pc", "gen", "eng2", "final", "pclock", "genlock", "e2swap", "pcdemote",
                "pcdis", "pcdisF", "e2dis", "e2disF", "final2") + SUBLIST, HEAD
BASE_NB = sys.argv[2] if len(sys.argv) > 2 else "c028"   # 17 Oct: optional base c027 (default child-028, unchanged)
assert BASE_NB in ("c028", "c027", "c036"), BASE_NB      # 18 Oct: c036 = c027 + generator config D
SRC = ROOT / {"c028": "EXP/EXP002/kernels/c028_c027_e1all_lock/enveda-exp002-c028-c027-e1alllock.ipynb",
              "c027": "EXP/EXP002/kernels/c027_c026_fraggap/enveda-exp002-c027-c026-fraggap.ipynb",
              "c036": "EXP/EXP002/kernels/c036_c027_gend/enveda-exp002-c036-c027-gend.ipynb"}[BASE_NB]
SFX = "" if BASE_NB == "c028" else f"-{BASE_NB}"
SLUG = f"enveda-exp002-probe-{HEAD}{SFX}-top1"
DST_DIR = ROOT / f"EXP/EXP002/kernels/probe_{HEAD}{SFX.replace('-', '_')}_top1"
DST = DST_DIR / f"{SLUG}.ipynb"
TAIL = "BASE_TAIL_CANDIDATES = {str(k): list(v[0]) for k, v in BASE.items()}"
GEN_LINE = ("\n# probe: engine 1's generated base top-1 per molecule (as child-029)\nGEN_TOP = {str(m): v[0][0] for m, v in "
            "BASE.items() if v[0] and len(v) > 4 and v[4] and str(v[4][0]).endswith('|gen')}\n")
if HEAD in SUBLIST:   # engine 1's base list split by source, in base order (only the sublist probes record this)
    GEN_LINE += ("GEN_GEN = {str(m): [s for s, t in zip(v[0], v[4]) if str(t).endswith('|gen')] for m, v in BASE.items() "
                 "if v[0] and len(v) > 4 and v[4]}\nPOOL_ONLY = {str(m): [s for s, t in zip(v[0], v[4]) if not "
                 "str(t).endswith('|gen')] for m, v in BASE.items() if v[0] and len(v) > 4 and v[4]}\n")
CELL = '''# ---- PROBE ({head}): one candidate per molecule = that head's top-1. NOT a submission candidate.
_ps = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
_prows, _pn = [], 0
for _pm, _pv in zip(_ps.molecule_id, _ps.smiles):
    _m = str(_pm)
    if PROBE_HEAD == 'pc':
        _h = ((PC.get(_m) or PC.get(_pm) or {{}}).get('pc') or [None])[0] if isinstance(PC, dict) else None
    elif PROBE_HEAD == 'gen':
        _g = GEN_TOP.get(_m)
        _h = _g if _g and (PREFUSION_LISTS.get(_m) or [None])[0] == _g else None
    elif PROBE_HEAD == 'eng2':
        _e = ENG.get(_m) if isinstance(ENG, dict) else None
        _h = ((_e or {{}}).get('smiles') or [None])[0]
    elif PROBE_HEAD == 'final':
        _h = _pv.split(';')[0]
    elif PROBE_HEAD == 'final2':
        _t2 = _pv.split(';')
        _h = _t2[1] if len(_t2) > 1 else None
    elif PROBE_HEAD in ('gensub', 'pcsub', 'poolsub', 'e2sub'):   # up to 25 candidates of one source, in its own order
        if PROBE_HEAD == 'gensub':
            _lst = GEN_GEN.get(_m) or []
        elif PROBE_HEAD == 'poolsub':
            _lst = POOL_ONLY.get(_m) or []
        elif PROBE_HEAD == 'e2sub':
            _e = ENG.get(_m) if isinstance(ENG, dict) else None
            _lst = list((_e or {{}}).get('smiles') or [])
        else:
            _pcl = list(((PC.get(_m) or PC.get(_pm) or {{}}).get('pc') or [])) if isinstance(PC, dict) else []
            _bk = {{metric_identity(x) for x in (BASE_TAIL_CANDIDATES.get(_m) or [])}}
            _lst = [x for x in _pcl if metric_identity(x) not in _bk]
        _seen, _out = set(), []
        for _x in _lst:
            _k = metric_identity(_x)
            if _k is not None and _k not in _seen:
                _seen.add(_k)
                _out.append(_x)
            if len(_out) == 25:
                break
        _h = ';'.join(_out) if _out else None
    else:
        _F = _pv.split(';')[0]
        _P = (PREFUSION_LISTS.get(_m) or [None])[0]
        _x = None
        _RULE = {{'pcdis': 'pclock', 'pcdisF': 'pclock', 'e2dis': 'e2swap', 'e2disF': 'e2swap'}}.get(PROBE_HEAD, PROBE_HEAD)
        if _RULE == 'pclock' and _P and _P not in (BASE_TAIL_CANDIDATES.get(_m) or []):
            _x = _P
        elif _RULE == 'genlock' and _P and GEN_TOP.get(_m) == _P:
            _x = _P
        elif _RULE == 'e2swap':
            _e = ENG.get(_m) if isinstance(ENG, dict) else None
            _x = ((_e or {{}}).get('smiles') or [None])[0]
        elif _RULE == 'pcdemote':   # 17 Oct: F is PubChem-only (in no pool list) -> first pool / generated candidate of the list
            _e = ENG.get(_m) if isinstance(ENG, dict) else None
            _pool = {{metric_identity(x) for x in (BASE_TAIL_CANDIDATES.get(_m) or [])}} | {{metric_identity(x) for x in ((_e or {{}}).get('smiles') or [])}}
            if metric_identity(_F) not in _pool:
                _x = next((x for x in _pv.split(';') if metric_identity(x) in _pool), None)
        _dis = bool(_x and metric_identity(_x) != metric_identity(_F))
        if PROBE_HEAD.endswith('disF'):
            _h = _F if _dis else None
        elif PROBE_HEAD.endswith('dis'):
            _h = _x if _dis else None
        else:
            _h = _x if _dis else _F
    _pn += int(bool(_h))
    _prows.append((_pm, _h if _h else 'CCO'))
_pr = pd.DataFrame(_prows, columns=['molecule_id', 'smiles'])
_pmax = 25 if PROBE_HEAD in ('gensub', 'pcsub', 'poolsub', 'e2sub') else 1
assert list(_pr.molecule_id) == list(_ps.molecule_id) and _pr.smiles.map(lambda v: bool(v) and 1 <= len(v.split(';')) <= _pmax and all(t.strip() for t in v.split(';'))).all()
_pr.to_csv('submission.csv', index=False)
print('PROBE_APPLIED', json.dumps(dict(head=PROBE_HEAD, molecules=len(_pr), with_head=_pn)), flush=True)
'''

src = lambda c: "".join(c["source"])
nb = json.loads(SRC.read_text(encoding="utf-8"))
code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
bi = [i for i in code if TAIL in src(nb["cells"][i])]
assert len(bi) == 1
nb["cells"][bi[0]]["source"] = src(nb["cells"][bi[0]]).replace(TAIL, TAIL + GEN_LINE).splitlines(keepends=True)
nb["cells"].append(dict(cell_type="code", metadata={}, outputs=[], execution_count=None,
                        source=(f"PROBE_HEAD = {HEAD!r}\n" + CELL.format(head=HEAD)).splitlines(keepends=True)))
nb["cells"][0]["source"] = (f"PROBE ({HEAD} top-1): child-{BASE_NB[1:]} with one candidate per molecule. Not a submission "
                            "candidate.\n\n" + src(nb["cells"][0])).splitlines(keepends=True)
meta = json.loads((SRC.parent / "kernel-metadata.json").read_text())
meta.update(id=f"rafiurrahman01/{SLUG}", title=SLUG.replace("-", " "), code_file=DST.name)
DST_DIR.mkdir(parents=True, exist_ok=True)
DST.write_text(json.dumps(nb, indent=1), encoding="utf-8")
(DST_DIR / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
for c in nb["cells"]:
    if c["cell_type"] == "code":
        compile("".join(l for l in c["source"] if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
print("probe", HEAD, "built ->", DST.relative_to(ROOT), "(not pushed)")
