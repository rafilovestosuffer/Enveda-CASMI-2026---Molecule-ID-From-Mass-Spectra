"""child-054 = <base> + DreamsFP-v2 (our DreaMS fine-tune, EXP/EXP002/dreamsfp) in the PubChem-only channel, ORDERING ONLY.

One change (D-2026-10-19-03): the PubChem-only candidate list is ordered by zE = mean of the logits of FPNet A, FPNet B
and DreamsFP-v2 (= the A+B+ours logit-sum ensemble of the pre-registered evaluation; f.z ranking and the channel's
z-scored score are scale-free), over the union of the A+B and zE pass-1 shortlists. Every gate quantity keeps its
FPNet A+B value exactly as before (best_pool_fz, fz_top -> rel for the slot / promotion gates, S and top_pop for the
popularity promotion): the raw f.z thresholds (150 / 600) would otherwise move with the logit scale. When the unchanged
gate promotes, the promoted structure is the head of the new ordering. Same window, depths, popularity, fusion, overlays.

    .venv/Scripts/python.exe EXP/EXP002/children/child-054/build.py --ckpt-name FILE.pt (--kernel-source OWNER/SLUG | --ckpt-dataset OWNER/SLUG) [--base c053_c027]

DreamsFP-v2 is loaded with the training-code package's dreams_model.py (ahmedberatozer/casmi26-training-code, MIT)
plus the exact-phase Fourier features it was trained with; an instrument-conditioned checkpoint is run as timsTOF.
Outputs: EXP/EXP002/kernels/c054_<base>_dfp/ (Rafi id) and/or tmp/c054_<base>_dfp_rhrh/.
"""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
BASES = {"c053_c027": "c053_c027_pcl", "c053_c028": "c053_c028_pcl"}
TC_DATASET = "ahmedberatozer/casmi26-training-code"
OLD_BANK = ("    models = sorted(glob.glob(os.path.join(V3MOD, 'fpnet_*.pt')))\n"
            "    assert len(models) == 2, models\n"
            "    dev = 'cuda' if torch.cuda.is_available() else 'cpu'\n"
            "    bank = fpnet.ModelBank(models, device=dev)\n")
NEW_BANK = ("    models = sorted(glob.glob(os.path.join(V3MOD, 'fpnet_*.pt')))\n"
            "    assert len(models) == 2, models\n"
            "    dev = 'cuda' if torch.cuda.is_available() else 'cpu'\n"
            "    bank = fpnet.ModelBank(models, device=dev)\n"
            "    # child-054: DreamsFP-v2 (DreaMS SSL backbone, CC BY 4.0, fine-tuned by us on train.parquet) orders the list\n"
            "    import importlib.util, math as _m\n"
            "    _dfp = sorted(glob.glob('/kaggle/input/**/{ckpt}', recursive=True), key=len)\n"
            "    assert _dfp, 'DreamsFP-v2 checkpoint {ckpt} not attached'\n"
            "    _dmp = sorted(glob.glob('/kaggle/input/**/dreams_ft/dreams_model.py', recursive=True), key=len)[0]\n"
            "    _sp = importlib.util.spec_from_file_location('dreams_model', _dmp); _dm = importlib.util.module_from_spec(_sp)\n"
            "    sys.modules['dreams_model'] = _dm; _sp.loader.exec_module(_dm)\n"
            "    def _ff(self, x):                      # exact-phase Fourier features, as in training (dfp_train.py)\n"
            "        with torch.autocast(device_type=x.device.type, enabled=False):\n"
            "            t = _dm._hi(x) * self.b\n"
            "            r = t - torch.round(t)\n"
            "            a = (2 * _m.pi) * r\n"
            "            return torch.cat((torch.cos(a), torch.sin(a)), dim=-1)\n"
            "    _dm.FourierFeatures.forward = _ff\n"
            "    class _DFPI(_dm.DreamsFP):             # instrument-conditioned variant, run as timsTOF (family 0)\n"
            "        def __init__(self, fcfg, bcfg):\n"
            "            super().__init__(fcfg, bcfg); self.instr_emb = torch.nn.Embedding(6, self.backbone.d_model)\n"
            "        def forward_spec(self, spec, ad, ce, ce_known, merged, mode, return_emb=False):\n"
            "            cond, tok = self.condition(ad, ce, ce_known, merged, mode)\n"
            "            cond = cond + self.instr_emb.weight[0].to(cond.dtype)\n"
            "            x = self.backbone(spec, prec_add=cond, tok_add=tok)\n"
            "            real = spec[..., 0] != 0\n"
            "            real = torch.cat([torch.zeros_like(real[:, :1]), real[:, 1:]], 1)\n"
            "            mm = real.unsqueeze(-1).to(x.dtype)\n"
            "            emb = torch.cat([x[:, 0], (x * mm).sum(1) / mm.sum(1).clamp(min=1.0)], -1)\n"
            "            z = self.head(emb); el = self.elem_head(emb)\n"
            "            return (z, el, emb) if return_emb else (z, el)\n"
            "    _orig_load = fpnet.load_model\n"
            "    def _load(path, device='cuda'):\n"
            "        ck = torch.load(path, map_location='cpu', weights_only=False)\n"
            "        if isinstance(ck, dict) and ck.get('arch') in ('dreams_fp', 'dreams_fp_instr'):\n"
            "            assert ck.get('fourier') == 'exact_phase', ck.get('fourier')\n"
            "            bc = dict(ck['bcfg']); bc['ssl_heads'] = False\n"
            "            cls = _DFPI if ck['arch'] == 'dreams_fp_instr' else _dm.DreamsFP\n"
            "            mdl = cls(_dm.FPCfg(**ck['fcfg']), _dm.BackboneCfg(**bc)); mdl.load_state_dict(ck['model'])\n"
            "            return mdl.to(device).eval()\n"
            "        del ck\n"
            "        return _orig_load(path, device)\n"
            "    fpnet.load_model = _load\n"
            "    bank_O = fpnet.ModelBank([_dfp[0]], device=dev)\n"
            "    print('child-054 DreamsFP-v2:', _dfp[0], type(bank_O.models[0]).__name__, flush=True)\n"
            "    n_zE = 0\n")
OLD_Z = ("        try:\n"
         "            z = pc.molecule_logits(bank, spectra)\n"
         "        except Exception as e:\n"
         "            print('ERROR logits', mid, repr(e), flush=True); z = None\n"
         "        if z is None:\n"
         "            continue\n")
NEW_Z = OLD_Z + ("        zE = None\n"
                 "        try:\n"
                 "            zO = pc.molecule_logits(bank_O, spectra)\n"
                 "            if zO is not None:\n"
                 "                zE = ((2.0 * z.astype(np.float64) + zO.astype(np.float64)) / 3.0).astype(np.float32); n_zE += 1\n"
                 "        except Exception as e:\n"
                 "            print('ERROR dfp logits', mid, repr(e), flush=True)\n")
OLD_TASK = "        tasks.append((mid, target, z))\n    del bank; torch.cuda.empty_cache()\n"
NEW_TASK = ("        tasks.append((mid, target, z) if zE is None else (mid, target, z, zE))\n"
            "    del bank, bank_O; torch.cuda.empty_cache()\n"
            "    print(f'child-054: zE for {n_zE} of {len(tasks)} molecules', flush=True)\n")
OLD_RES = "fz_top=d.get('fz_top'), S=d.get('S'), top_pop=d.get('top_pop', 0.0), **extra[mid])"
NEW_RES = ("fz_top=d.get('fz_top'), S=d.get('S'), top_pop=d.get('top_pop', 0.0), S_E=d.get('S_E'), "
           "top1_changed=d.get('top1_changed'), **extra[mid])")
OLD_DONE = "    json.dump(res, open(OUT, 'w'))\n"
NEW_DONE = ("    print('child-054: PubChem head changed for', sum(1 for v in res.values() if v.get('top1_changed')), 'of', len(res),"
            " 'molecules', flush=True)\n" + OLD_DONE)


def pc_cell(nb):
    hit = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code" and "RUNNER = " in "".join(c["source"])
           and "V17_PATCH" in "".join(c["source"])]
    assert len(hit) == 1, hit
    return hit[0]


def _replace_literal(cell_src: str, name: str, fn) -> str:
    tree = ast.parse("\n".join(l for l in cell_src.splitlines() if not l.lstrip().startswith(("!", "%"))))
    node = [n for n in ast.walk(tree) if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == name for t in n.targets)]
    assert len(node) == 1, name
    seg = ast.get_source_segment(cell_src, node[0].value)
    assert seg is not None and cell_src.count(seg) == 1, name
    return cell_src.replace(seg, repr(fn(ast.literal_eval(node[0].value))))


def new_bank(ckpt: str, fourier: str) -> str:
    nb = NEW_BANK.replace("{ckpt}", ckpt)
    if fourier == "original":                       # checkpoint trained with the unpatched DreaMS code (e.g. public fe_D)
        a = "    _dm.FourierFeatures.forward = _ff\n"
        b = "            assert ck.get('fourier') == 'exact_phase', ck.get('fourier')\n"
        assert nb.count(a) == 1 and nb.count(b) == 1
        nb = nb.replace(a, "    pass  # original DreaMS Fourier features: this checkpoint was trained with them\n")
        nb = nb.replace(b, "            assert ck.get('fourier', 'original') == 'original', ck.get('fourier')\n")
    return nb


def patch_cell(cell_src: str, ckpt: str, fourier: str = "exact") -> str:
    def runner(v):
        for old, new in ((OLD_BANK, new_bank(ckpt, fourier)), (OLD_Z, NEW_Z), (OLD_TASK, NEW_TASK),
                         (OLD_RES, NEW_RES), (OLD_DONE, NEW_DONE)):
            assert v.count(old) == 1, old[:60]
            v = v.replace(old, new)
        compile(v, "runner", "exec")
        return v

    def v17(v):
        i = v.index("def probe_one(task):")
        assert v.count("def probe_one(task):") == 1
        new = (HERE / "probe_one_v054.py").read_text(encoding="utf-8")
        return v[:i] + new
    s = _replace_literal(cell_src, "RUNNER", runner)
    return _replace_literal(s, "V17_PATCH", v17)


def build(base, ckpt_dataset, ckpt_name, kernel_source=None, fourier="exact", tag="dfp"):
    folder = ROOT / "EXP/EXP002/kernels" / BASES[base]
    src_nb = next(folder.glob("*.ipynb"))
    before = json.loads(src_nb.read_text(encoding="utf-8"))
    nb = json.loads(src_nb.read_text(encoding="utf-8"))
    k = pc_cell(nb)
    s = "".join(nb["cells"][k]["source"])
    nb["cells"][k]["source"] = patch_cell(s, ckpt_name, fourier).splitlines(keepends=True)
    nb["cells"][0]["source"] = ("child-054: " + base + " + DreamsFP-v2 (our DreaMS fine-tune; DreaMS SSL weights CC BY 4.0, "
                                "Bushuiev et al. 2025; training recipe ahmedberatozer casmi26-training-code, MIT) orders the "
                                "PubChem-only list (FPNet A + B + DreamsFP-v2 logit mean); every gate keeps its FPNet A + B "
                                "value. Everything else is " + base + ".\n\n" + "".join(nb["cells"][0]["source"])).splitlines(keepends=True)
    changed = [j for j, (a, b) in enumerate(zip(before["cells"], nb["cells"])) if a["source"] != b["source"]]
    assert changed == sorted({0, k}), changed
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("\n".join(l for l in "".join(c["source"]).splitlines() if not l.lstrip().startswith(("!", "%"))),
                    "cell", "exec")
    meta = json.loads((folder / "kernel-metadata.json").read_text(encoding="utf-8"))
    outs = []
    for owner, out in (("rafiurrahman01", ROOT / "EXP/EXP002/kernels" / f"c054_{base}_{tag}"),
                       ("rhrhrhrhrh", ROOT / "tmp" / f"c054_{base}_{tag}_rhrh")):
        if kernel_source and kernel_source.split("/")[0] != owner:
            continue                              # the checkpoint lives in that account's training-kernel output
        m = dict(meta)
        slug = f"enveda-exp002-c054-{base.replace('_', '-')}-{tag}"
        m["id"] = f"{owner}/{slug}"; m["title"] = slug.replace("-", " "); m["code_file"] = f"{slug}.ipynb"
        m["dataset_sources"] = list(dict.fromkeys(list(m["dataset_sources"]) + [d for d in (TC_DATASET, ckpt_dataset) if d]))
        if kernel_source:
            m["kernel_sources"] = sorted(set(m.get("kernel_sources", []) + [kernel_source]))
        out.mkdir(parents=True, exist_ok=True)
        (out / m["code_file"]).write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
        (out / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
        outs.append(out)
    print("built", [str(o) for o in outs], "changed cells", changed)
    return outs


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="c053_c027", choices=sorted(BASES))
    ap.add_argument("--ckpt-dataset", default=""); ap.add_argument("--ckpt-name", required=True)
    ap.add_argument("--kernel-source", default="", help="owner/slug of the training kernel whose output holds the ckpt")
    ap.add_argument("--attached", action="store_true", help="the checkpoint file is in a dataset the base already attaches")
    ap.add_argument("--fourier", default="exact", choices=["exact", "original"])
    ap.add_argument("--tag", default="dfp", help="slug / folder suffix")
    a = ap.parse_args()
    assert a.ckpt_dataset or a.kernel_source or a.attached
    build(a.base, a.ckpt_dataset, a.ckpt_name, a.kernel_source or None, a.fourier, a.tag)
