"""child-062 = child-060 (gluzdov v18 fork) + our DreamsFP-v2 r2b ordering the PubChem-only list (D-2026-10-22-02).

The child-054 mechanism ported to the v18 PubChem worker, which differs from our lineage's (five fold-safe FPNets in a
residual bank, extra documentation priors inside probe_one, supplementary PubChem stores):
  * v18 scores with z = z_AB + 0.5 * mean(z_fold0..4). The ordering score is zE = z + (z_r2b - z_AB) / 3
    = (2 z_AB + z_r2b) / 3 + 0.5 * mean(z_folds): the A+B part becomes the validated A+B+r2b mean (expA139: +0.024 over
    A+B, +0.0066 [+0.0018, +0.0115] over A+B+D2), the author's fold term is kept. molecule_logits is linear in the bank
    logits (0.5 * (mean single + mean merged)), so z_AB from bank.ab is exact.
  * every gate quantity keeps its v18 value (fz_top, S, top_pop from the z path, best_pool_fz from z); only the
    returned list is re-ordered: zE pass-1 shortlist united with the z pass-1 shortlist and the popularity union, then
    the same z-score + popularity score and the same pool-key / duplicate filtering.
  * a molecule whose zE fails keeps the v18 list exactly.
Checkpoint: dfp_v2_r2b_s18000.pt in the output of rafiurrahman01/enveda-exp002-dfp-v2-r2b (Rafi account only).

    .venv/Scripts/python.exe EXP/EXP002/children/child-062/build.py [a|b]      (base child-060a / child-060b)
Outputs: EXP/EXP002/kernels/c062<base>_r2b/ (Rafi id).
"""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
BASE = sys.argv[1] if len(sys.argv) > 1 else "a"
assert BASE in ("a", "b")
SRC_DIR = ROOT / f"EXP/EXP002/kernels/c060{BASE}_gluzdov_v18"
CKPT = "dfp_v2_r2b_s18000.pt"
KSRC = "rafiurrahman01/enveda-exp002-dfp-v2-r2b"
# optional seed ensemble (22 Oct): argv[2] = extra checkpoint names, argv[3] = their kernel sources (comma lists),
# argv[4] = slug / folder tag. ModelBank averages the logits of all listed checkpoints.
XCK = [c for c in (sys.argv[2] if len(sys.argv) > 2 else "").split(",") if c]
XKS = [k for k in (sys.argv[3] if len(sys.argv) > 3 else "").split(",") if k]
TAG = sys.argv[4] if len(sys.argv) > 4 else "r2b"
TC_DATASET = "ahmedberatozer/casmi26-training-code"
_c54 = (ROOT / "EXP/EXP002/children/child-054/build.py").read_text(encoding="utf-8")
# Re-use child-054's DreamsFP loader text verbatim (lines after its first four bank lines).
_tree = ast.parse(_c54)
NEW_BANK54 = [ast.literal_eval(n.value) for n in _tree.body if isinstance(n, ast.Assign)
              and any(getattr(t, "id", None) == "NEW_BANK" for t in n.targets)][0]
LOADER = NEW_BANK54.split("    bank = fpnet.ModelBank(models, device=dev)\n", 1)[1].replace("{ckpt}", CKPT)
assert LOADER.startswith("    # child-054: DreamsFP-v2") and LOADER.rstrip().endswith("n_zE = 0")
if XCK:
    _g = f"    _dfp = sorted(glob.glob('/kaggle/input/**/{CKPT}', recursive=True), key=len)\n"
    assert LOADER.count(_g) == 1
    LOADER = LOADER.replace(_g, "    _dfp = [sorted(glob.glob('/kaggle/input/**/' + _n, recursive=True), key=len)[0] for _n in "
                            + repr([CKPT] + XCK) + "]\n")
    _b = "    bank_O = fpnet.ModelBank([_dfp[0]], device=dev)\n"
    assert LOADER.count(_b) == 1
    LOADER = LOADER.replace(_b, "    bank_O = fpnet.ModelBank(_dfp, device=dev)\n")
LOADER = LOADER.replace("# child-054: DreamsFP-v2", "# child-062: DreamsFP-v2 r2b").replace("child-054 DreamsFP-v2:", "child-062 DreamsFP-v2:")

R_BANK = "    bank = ResidualBank()\n"
R_Z = ("        if z is None:\n"
       "            continue\n")
R_ZE = R_Z + ("        zE = None\n"
              "        try:\n"
              "            zO = pc.molecule_logits(bank_O, spectra)\n"
              "            zA = pc.molecule_logits(bank.ab, spectra)\n"
              "            if zO is not None and zA is not None:\n"
              "                zE = (z.astype(np.float64) + (zO.astype(np.float64) - zA.astype(np.float64)) / 3.0).astype(np.float32); n_zE += 1\n"
              "        except Exception as e:\n"
              "            print('ERROR dfp logits', mid, repr(e), flush=True)\n")
R_TASK = "        tasks.append((mid, target, z))\n    del bank; torch.cuda.empty_cache()\n"
R_TASK_N = ("        tasks.append((mid, target, z) if zE is None else (mid, target, z, zE))\n"
            "    del bank, bank_O; torch.cuda.empty_cache()\n"
            "    print(f'child-062: zE for {n_zE} of {len(tasks)} molecules', flush=True)\n")
R_RES = "fz_top=d.get('fz_top'), S=d.get('S'), top_pop=d.get('top_pop', 0.0), **extra[mid])"
R_RES_N = ("fz_top=d.get('fz_top'), S=d.get('S'), top_pop=d.get('top_pop', 0.0), S_E=d.get('S_E'), "
           "top1_changed=d.get('top1_changed'), **extra[mid])")
R_DONE = "    json.dump(res, open(OUT, 'w'))\n"
R_DONE_N = ("    print('child-062: PubChem head changed for', sum(1 for v in res.values() if v.get('top1_changed')), 'of', len(res),"
            " 'molecules', flush=True)\n" + R_DONE)

P_TASK = "    mid, target, z = task\n"
P_TASK_N = "    mid, target, z = task[:3]\n    zE = task[3] if len(task) > 3 else None   # child-062\n"
P_UNION = "        top1 = np.union1d(top1, np.argpartition(-pp, ku - 1)[:ku])\n"
P_UNION_N = P_UNION + ("    allidx = top1                                                      # child-062\n"
                       "    if zE is not None:\n"
                       "        sc1E = E @ zE[_W['sel_e']].astype(np.float32)\n"
                       "        sc1E[~ok] = -np.inf\n"
                       "        top1E = np.argpartition(-sc1E, n1 - 1)[:n1] if n1 < n else np.where(ok)[0]\n"
                       "        if use_pop and _POP_UNION > 0:\n"
                       "            top1E = np.union1d(top1E, np.argpartition(-pp, ku - 1)[:ku])\n"
                       "        allidx = np.union1d(top1, top1E)\n")
P_FZ0 = "    fz, idx = [], []\n    for i in top1:\n"
P_FZ0_N = "    fz, idx = [], []\n    _fpc = {}                                                          # child-062\n    for i in top1:\n"
P_FZ = "        fz.append(float(fp[bits].astype(np.float32) @ z)); idx.append(int(i))\n"
P_FZ_N = P_FZ + "        _fpc[int(i)] = fp                                              # child-062\n"
P_LIST = "    diag['n_listed'] = len(out)\n"
P_LIST_N = ("    if zE is not None:                                                 # child-062: re-order by zE, gates kept\n"
            "        try:\n"
            "            _kbi = {int(idx[j]): v for j, v in keyc.items()}\n"
            "            idE, fzE = [], []\n"
            "            for i in allidx:\n"
            "                fp = _fpc.get(int(i))\n"
            "                if fp is None:\n"
            "                    fp = chem.raw_fingerprint(smis[i])\n"
            "                if fp is None:\n"
            "                    continue\n"
            "                fzE.append(float(fp[bits].astype(np.float32) @ zE)); idE.append(int(i))\n"
            "            if idE:\n"
            "                fzE = np.asarray(fzE, np.float64); idE = np.asarray(idE)\n"
            "                zfE = (fzE - fzE.mean()) / (fzE.std() + 1e-9)\n"
            "                lamE = _lam if np.isscalar(_lam) else _POP_LAM\n"
            "                scE = zfE + lamE * pop[idE]\n"
            "                outE, out_sE, out_kE, seenE = [], [], [], set()\n"
            "                for j in np.argsort(-scE, kind='stable'):\n"
            "                    ii = int(idE[j])\n"
            "                    if ii not in _kbi:\n"
            "                        _kbi[ii] = chem.score_key(smis[ii])\n"
            "                    k = _kbi[ii]\n"
            "                    if k is None or k in seenE:\n"
            "                        continue\n"
            "                    seenE.add(k)\n"
            "                    if k in _W['pool_keys']:\n"
            "                        continue\n"
            "                    outE.append(smis[ii]); out_sE.append(float(scE[j])); out_kE.append(k)\n"
            "                    if len(outE) >= K:\n"
            "                        break\n"
            "                diag['n_pass2_E'] = len(idE); diag['S_E'] = float(out_sE[0]) if out_sE else 0.0\n"
            "                diag['top1_changed'] = bool(out and outE and out_k[0] != out_kE[0])\n"
            "                if outE:\n"
            "                    out, out_s, out_k = outE, out_sE, out_kE\n"
            "        except Exception as _e62:\n"
            "            diag['e62_error'] = repr(_e62)[:200]\n"
            + P_LIST)


def _replace_literal(cell_src, name, fn):
    tree = ast.parse(cell_src)
    node = [n for n in tree.body if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == name for t in n.targets)]
    assert len(node) == 1, name
    seg = ast.get_source_segment(cell_src, node[0].value)
    assert seg is not None and cell_src.count(seg) == 1, name
    return cell_src.replace(seg, repr(fn(ast.literal_eval(node[0].value))))


def sub(v, pairs):
    for old, new in pairs:
        assert v.count(old) == 1, old[:70]
        v = v.replace(old, new)
    return v


def runner(v):
    v = sub(v, [(R_BANK, R_BANK + LOADER), (R_Z, R_ZE), (R_TASK, R_TASK_N), (R_RES, R_RES_N), (R_DONE, R_DONE_N)])
    compile(v, "runner", "exec")
    return v


def patch(v):
    v = sub(v, [(P_TASK, P_TASK_N), (P_UNION, P_UNION_N), (P_FZ0, P_FZ0_N), (P_FZ, P_FZ_N), (P_LIST, P_LIST_N)])
    compile(v, "v17", "exec")
    return v


def build():
    nb_path = next(SRC_DIR.glob("*.ipynb"))
    before = json.loads(nb_path.read_text(encoding="utf-8"))
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    hit = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code" and "RUNNER = " in "".join(c["source"])
           and "V17_PATCH" in "".join(c["source"])]
    assert len(hit) == 1, hit
    k = hit[0]
    s = "".join(nb["cells"][k]["source"])
    s = _replace_literal(_replace_literal(s, "RUNNER", runner), "V17_PATCH", patch)
    nb["cells"][k]["source"] = s.splitlines(keepends=True)
    md = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "markdown"][0]
    nb["cells"][md]["source"] = ("> **child-062:** child-060" + BASE + " + our DreamsFP-v2 r2b (DreaMS SSL backbone, CC BY 4.0, "
                                 "Bushuiev et al.; fine-tuned by us on train.parquet with EXP/EXP002/dreamsfp/dfp_train.py, recipe "
                                 "from ahmedberatozer casmi26-training-code, MIT) orders the PubChem-only list; every gate keeps "
                                 "its value.\n\n" + "".join(nb["cells"][md]["source"])).splitlines(keepends=True)
    changed = [j for j, (a, b) in enumerate(zip(before["cells"], nb["cells"])) if a["source"] != b["source"]]
    assert changed == sorted({md, k}), changed
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("\n".join(l for l in "".join(c["source"]).splitlines() if not l.lstrip().startswith(("!", "%"))), "c", "exec")
    meta = json.loads((SRC_DIR / "kernel-metadata.json").read_text(encoding="utf-8"))
    slug = f"enveda-exp002-c062{BASE}-{TAG}"
    m = dict(meta, id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb")
    m["dataset_sources"] = list(dict.fromkeys(list(m["dataset_sources"]) + [TC_DATASET]))
    m["kernel_sources"] = sorted(set(list(m.get("kernel_sources") or []) + [KSRC] + XKS))
    out = ROOT / f"EXP/EXP002/kernels/c062{BASE}_{TAG}"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
    print("built", out.relative_to(ROOT), "| changed cells", changed)
    return out, nb, k


if __name__ == "__main__":
    build()
