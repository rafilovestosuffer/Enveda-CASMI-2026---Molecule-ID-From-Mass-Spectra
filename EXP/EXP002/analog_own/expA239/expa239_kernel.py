"""expA239: two cheap feature families for our own analog ranker (pre-registration: expA239/README.md).

Same framework as expA238 (library, held-out library queries, FPNet fold-0 logits for both fp channels, candidates and
the 19 channel features with the query's own InChIKey14 excluded, LightGBM lambdarank with the analog_ranker3.txt
parameters). Adds per candidate:
  F1 shifted-peak site localisation: frag_sh, frag_sh_rank, frag_sh_gap, n_sh
  F2 edit-environment library frequency (leave-one-out): env_min, env_mean, env_n0
Trains base / F1 / F2 / F12 on the same groups and reports held-out MRR deltas with paired bootstrap CIs.
Queries = the 2,347 expA238 queries with a positive (EMBED_QUERIES), split unchanged.

Local re-evaluation of a finished run: python expa239_kernel.py --eval <dir with rows.parquet and analog_ranker3.txt>
"""
import base64
import glob
import hashlib
import io
import json
import lzma
import os
import subprocess
import sys
import time

import numpy as np
import pandas as pd

MODE = "smoke"                 # set by build_kernel.py: 'smoke' or 'full'
N_QUERIES = 30                 # set by build_kernel.py (full: all embedded queries)
SEED = 239
GEN_BUDGET_H = 8.0             # stop starting new queries after this many hours
EMBED = {}                     # name -> (sha256, b85(lzma(bytes))), filled by build_kernel.py
EMBED_QUERIES = ""             # b85(lzma(queries_pos.csv)), filled by build_kernel.py

FEATS19 = ["n_nb", "max_sc", "sum_sc", "min_rank", "max_nm", "min_steps", "n_alt", "frag", "frag_rank",
           "frag_gap", "n_cands", "path_code", "q_best_sc", "sc_gap", "atoms", "fp_ab_z", "fp_ab_rank",
           "fp_f0_z", "fp_f0_rank"]
F1 = ["frag_sh", "frag_sh_rank", "frag_sh_gap", "n_sh"]
F2 = ["env_min", "env_mean", "env_n0"]
VARIANTS = {"base": FEATS19, "F1": FEATS19 + F1, "F2": FEATS19 + F2, "F12": FEATS19 + F1 + F2}
PARAMS = dict(objective="lambdarank", metric="map", learning_rate=0.05, num_leaves=31, min_data_in_leaf=20,
              bagging_fraction=0.8, bagging_freq=1, bagging_seed=3, feature_fraction=0.8, feature_fraction_seed=2,
              lambdarank_truncation_level=25, verbosity=-1)
NUM_ROUNDS = 300
MAX_NB_SPEC = 30               # F1: neighbour library spectra used per (neighbour, adduct)
N_BOOT = 10000
WORK = "/kaggle/working"
T0 = time.time()


def log(*a):
    print(f"[{(time.time() - T0) / 60:7.1f} min]", *a, flush=True)


def find(pat):
    return sorted(glob.glob("/kaggle/input/**/" + pat, recursive=True))


# ---------------------------------------------------------------- setup
def ensure_rdkit():
    try:
        import rdkit  # noqa: F401
        log("rdkit present", rdkit.__version__)
    except ImportError:
        tag = "cp%d%d" % sys.version_info[:2]
        whl = [w for w in find("rdkit-*.whl") if tag in w]
        assert whl, "no rdkit wheel for " + tag
        subprocess.run([sys.executable, "-m", "pip", "install", "--no-index", "--no-deps", whl[0]], check=True)
        log("rdkit installed from", whl[0])


def write_channel_files(dst):
    os.makedirs(dst, exist_ok=True)
    for name, (sha, payload) in EMBED.items():
        data = lzma.decompress(base64.b85decode(payload))
        assert hashlib.sha256(data).hexdigest() == sha, name + " sha256 mismatch"
        with open(os.path.join(dst, name), "wb") as fh:
            fh.write(data)
    log("channel files written + sha256 ok:", sorted(EMBED))
    sys.path.insert(0, dst)


# ---------------------------------------------------------------- queries (expA238 queries with a positive)
def select_queries():
    q = pd.read_csv(io.BytesIO(lzma.decompress(base64.b85decode(EMBED_QUERIES))))
    q["held"] = q.held.astype(bool)
    q["is_np"] = q.is_np.astype(bool)
    if MODE == "smoke":
        rng = np.random.default_rng(SEED)
        q = q.iloc[rng.permutation(len(q))[:N_QUERIES]].reset_index(drop=True)
    log(f"queries {len(q)} (held {int(q.held.sum())}, np {int(q.is_np.sum())})")
    return q


def load_query_spectra(train_path, keys):
    import pyarrow.parquet as pq

    cols = ["ingest_lib", "inchikey14", "adduct", "ionization_mode", "precursor_mz", "ms2_mzs",
            "ms2_normalized_intensities", "collision_energy_ev", "base_peak_intensity"]
    pf = pq.ParquetFile(train_path)
    keys = set(keys)
    parts = []
    for g in range(pf.num_row_groups):
        df = pf.read_row_group(g, columns=cols).to_pandas()
        df = df[(df.ingest_lib != "enveda-180") & df.inchikey14.isin(keys)]
        if len(df):
            parts.append(df)
    out = pd.concat(parts, ignore_index=True)
    out["file_order"] = np.arange(len(out))
    return out


def build_qspecs(ac, spec):
    s = spec.sort_values(["base_peak_intensity", "file_order"], ascending=[False, True], kind="mergesort")
    qspecs = {}
    for r in s.itertuples(index=False):
        m, i = ac.top_peaks(r.ms2_mzs, r.ms2_normalized_intensities, r.precursor_mz)
        if len(m) >= 3:
            qspecs.setdefault(r.inchikey14, []).append((r.adduct, float(r.precursor_mz), m, i))
    return qspecs


def fpnet_logits(src_dir, spec):
    code = os.path.dirname(os.path.dirname(find("casmi26-v3-models/code/casmi/fpnet.py")[0]))
    fold0 = find("fpnet_fold0.pt")[0]
    bits = np.load(find("casmi26-v2-pool/fp_bits.npy")[0])
    pq_path = os.path.join(WORK, "query_spectra.parquet")
    spec.sort_values("file_order").assign(molecule_id=lambda d: d.inchikey14).to_parquet(pq_path)
    out_npz = os.path.join(WORK, "query_logits.npz")
    wrapper = os.path.join(WORK, "fpnet_f0_only.py")
    open(wrapper, "w").write(FPNET_WRAPPER)
    t = time.time()
    r = subprocess.run([sys.executable, wrapper, src_dir, pq_path, out_npz, code, fold0],
                       capture_output=True, text=True, timeout=6 * 3600)
    txt = (r.stdout + r.stderr).strip().splitlines()
    log("fpnet subprocess rc", r.returncode, "in %.0fs:" % (time.time() - t), txt[-3:])
    z = np.load(out_npz)
    logits = {k: (a.astype(np.float32), b.astype(np.float32)) for k, a, b in zip(z["keys"], z["ab"], z["f0"])}
    os.remove(pq_path)
    os.remove(out_npz)
    return logits, bits, dict(fp_ab_source="fpnet_fold0.pt (z_ab = z_f0, as expA238)", fpnet_rc=r.returncode,
                              fpnet_seconds=round(time.time() - t), n_logits=len(logits))


FPNET_WRAPPER = """import sys
import numpy as np
import pandas as pd
src, pq_path, out, code, fold0 = sys.argv[1:6]
sys.path.insert(0, code)
sys.path.insert(0, src)
from casmi import chem, fpnet
from casmi.spectra import merge_spectra
import analog_fpnet as af
bank = fpnet.ModelBank([fold0], device="cpu")
df = pd.read_parquet(pq_path)
keys, zs = [], []
for mid, sub in df.groupby("molecule_id", sort=False):
    sp = af.spectra_of(sub)
    try:
        z = af.molecule_logits(bank, sp, chem, fpnet, merge_spectra)
    except Exception as exc:
        print("logits failed", mid, repr(exc), flush=True)
        continue
    if z is None:
        continue
    keys.append(str(mid))
    zs.append(z.astype(np.float16))
np.savez(out, keys=np.array(keys), ab=np.stack(zs), f0=np.stack(zs))
print("fpnet fold0 logits", len(keys), "molecules on cpu", flush=True)
"""


# ---------------------------------------------------------------- F1: shifted-peak site localisation
def struct_rows_index(lib):
    order = np.argsort(lib.struct, kind="stable")
    starts = np.searchsorted(lib.struct[order], np.arange(len(lib.structs) + 1))
    return order, starts


def shifted_subspectra(lib, q, ns, ac):
    """Sub-spectra (frag_rescore format) of the query peaks that match neighbour `ns` only after the precursor shift."""
    order, starts = G["srows"]
    rows = order[starts[ns]:starts[ns + 1]]
    out = []
    for adduct, p, qm, qi in q[:ac.MAX_QUERY_SPECTRA]:
        a = lib.add_codes.get(adduct)
        if a is None:
            continue
        rr = rows[lib.adduct[rows] == a][:MAX_NB_SPEC]
        if not len(rr):
            continue
        sh = np.zeros(len(qm), bool)
        un = np.zeros(len(qm), bool)
        for r in rr:
            lm, _ = lib.peaks(r)
            d = qm[:, None].astype(np.float64) - lm[None, :].astype(np.float64)
            un |= (np.abs(d) <= ac.FRAG_TOL).any(1)
            sh |= (np.abs(d - (p - float(lib.prec[r]))) <= ac.FRAG_TOL).any(1)
        m = sh & ~un
        if m.any():
            out.append(dict(mz=qm[m].astype(float), it=qi[m].astype(float) ** 2, adduct=adduct, prec=float(p),
                            mode=1 if adduct.endswith("+") else -1))
    return out


def add_f1(f, cands, nb, q, lib, ac, fr, cache):
    smi = dict(zip(f.ik14, f.smiles))
    best, nsh = {}, {}
    for ns, _sc, _nm, _d in nb:
        sub = shifted_subspectra(lib, q, int(ns), ac)
        if not sub:
            continue
        n = int(sum(len(s["mz"]) for s in sub))
        keys = [k for k in pd.unique(cands.ik14[cands.nb == ns]) if k in smi]
        vals = fr.score_molecule(sub, [smi[k] for k in keys], cache=cache)
        for k, v in zip(keys, vals):
            if v is not None and v > best.get(k, -1.0):
                best[k], nsh[k] = float(v), n
    f = f.copy()
    f["frag_sh"] = f.ik14.map(best).astype(float)
    f["frag_sh_rank"] = f.frag_sh.rank(ascending=False)
    f["frag_sh_gap"] = f.frag_sh - f.frag_sh.max()
    f["n_sh"] = f.ik14.map(nsh).astype(float)
    return f


# ---------------------------------------------------------------- F2: edit-environment frequency (leave-one-out)
_GEN = {}


def env_ids(smi):
    from rdkit import Chem
    from rdkit.Chem import rdFingerprintGenerator as g

    if "g" not in _GEN:
        _GEN["g"] = g.GetMorganGenerator(radius=2)
    m = Chem.MolFromSmiles(smi) if isinstance(smi, str) else None
    if m is None:
        return None
    return np.fromiter(_GEN["g"].GetSparseCountFingerprint(m).GetNonzeroElements().keys(), np.uint64)


def build_env_df(lib):
    ids = []
    bad = 0
    for s in lib.structs.smiles:
        e = env_ids(s)
        if e is None:
            bad += 1
            continue
        ids.append(e)
    allids = np.concatenate(ids)
    u, c = np.unique(allids, return_counts=True)   # document frequency: env sets are unique per structure
    return u, c.astype(np.int64), bad


def env_counts(e):
    u, c = G["env_df"]
    i = np.searchsorted(u, e)
    i = np.minimum(i, len(u) - 1)
    return np.where(u[i] == e, c[i], 0)


def add_f2(f, cands, lib, loo_smiles):
    loo = env_ids(loo_smiles) if loo_smiles is not None else None
    loo = set(loo.tolist()) if loo is not None else set()
    parent = cands.sort_values("nb_rank", kind="mergesort").drop_duplicates("ik14").set_index("ik14").nb
    penv = {}
    emin, emean, en0 = [], [], []
    for k, s in zip(f.ik14, f.smiles):
        ns = int(parent[k])
        if ns not in penv:
            pe = env_ids(lib.structs.smiles[ns])
            penv[ns] = set(pe.tolist()) if pe is not None else set()
        ce = env_ids(s)
        new = [e for e in (ce.tolist() if ce is not None else []) if e not in penv[ns]]
        if not new:
            emin.append(np.nan); emean.append(np.nan); en0.append(np.nan)
            continue
        arr = np.array(new, np.uint64)
        cnt = env_counts(arr) - np.array([1 if e in loo else 0 for e in new], np.int64)
        assert cnt.min() >= 0, "leave-one-out count below 0"
        lc = np.log1p(cnt)
        emin.append(float(lc.min())); emean.append(float(lc.mean())); en0.append(float((cnt == 0).sum()))
    f = f.copy()
    f["env_min"], f["env_mean"], f["env_n0"] = emin, emean, en0
    return f


# ---------------------------------------------------------------- per-query rows (forked workers share globals)
G = {}


def one_query(args):
    key, held = args
    ac, lib, fr = G["ac"], G["lib"], G["fr"]
    if G.get("model") is None:   # loaded per worker: no OpenMP state crosses the fork
        import lightgbm as lgb
        G["model"] = lgb.Booster(model_file=G["model_path"])
    model = G["model"]
    t = time.time()
    rec = dict(ik14=key, held=held, status="", n_nb=0, n_cands=0, has_pos=False, seconds=0.0, sec_f1=0.0, sec_f2=0.0)
    try:
        q = G["qspecs"].get(key, [])
        if not q:
            rec["status"] = "no_spectra"
            return rec, None
        s = G["sidx"][key]
        nb = ac.neighbours(lib, q, exclude_struct=s)
        rec["n_nb"] = len(nb)
        if not nb:
            rec["status"] = "no_nb"
            return rec, None
        cands = ac.generate_candidates(lib, nb)
        if cands.empty:
            rec["status"] = "no_cands"
            return rec, None
        f = ac.features(cands, q, frag_cache=G["cache"])
        z = G["logits"].get(key)
        f = ac.add_fp_features(f, z[0] if z else None, z[1] if z else None, G["bits"])
        t1 = time.time()
        f = add_f1(f, cands, nb, q, lib, ac, fr, G["cache"])
        t2 = time.time()
        f = add_f2(f, cands, lib, lib.structs.smiles[s])      # leave-one-out: the query's own library structure
        t3 = time.time()
        rec["sec_f1"], rec["sec_f2"] = round(t2 - t1, 3), round(t3 - t2, 3)
        f["orig_pred"] = model.predict(f[G["feats"]], num_threads=1)
        f["label"] = (f.ik14 == key).astype(np.int8)
        f["query"] = key
        f["held"] = held
        f["has_fp"] = z is not None
        rec["n_cands"] = len(f)
        rec["has_pos"] = bool(f.label.any())
        rec["status"] = "ok"
        if len(G["cache"]) > 20000:
            G["cache"].clear()
        return rec, f[["query", "held", "has_fp", "ik14", "label", "orig_pred"] + FEATS19 + F1 + F2]
    except Exception as exc:  # noqa: BLE001
        rec["status"] = "error:" + repr(exc)[:200]
        return rec, None
    finally:
        rec["seconds"] = round(time.time() - t, 2)


# ---------------------------------------------------------------- train + evaluate
def rank_of_pos(pred, label):
    p = pred[label == 1][0]
    return 1 + int((pred > p).sum())


def boot_ci(d, rng):
    idx = rng.integers(0, len(d), size=(N_BOOT, len(d)))
    m = d[idx].mean(1)
    return float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))


def train_eval(rows, orig_model_path, out_dir, smoke_codepath=False):
    import lightgbm as lgb

    codes = json.loads(open(orig_model_path).read().split("pandas_categorical:")[1].strip())[0]
    rows = rows.copy()
    rows["path_code"] = pd.Categorical(rows.path_code.astype(object), categories=codes)
    pos = rows.groupby("query").label.transform("max") == 1
    tr = rows[~rows.held & pos].sort_values("query", kind="mergesort")
    ev = rows[(rows.held | smoke_codepath) & pos].copy()
    rd = dict(n_train_queries_with_pos=int(tr["query"].nunique()), n_train_rows=len(tr),
              n_eval_queries=int(ev["query"].nunique()), n_eval_rows=len(ev))
    log("train/eval", rd)
    if rd["n_train_queries_with_pos"] < 2 or rd["n_eval_queries"] < 1:
        rd["verdict"] = "NOT_APPLICABLE (too few queries with a positive)"
        return rd
    grp = tr.groupby("query", sort=False).size().to_numpy()
    rd["feature_nan_share_eval"] = {c: float(ev[c].isna().mean()) for c in F1 + F2}
    ranks = {}
    rd["models"] = {}
    for name, feats in VARIANTS.items():
        ds = lgb.Dataset(tr[feats], label=tr.label.to_numpy(), group=grp, categorical_feature="auto")
        mdl = lgb.train(dict(PARAMS), ds, num_boost_round=NUM_ROUNDS)
        mdl.save_model(os.path.join(out_dir, f"analog_ranker_{name}.txt"))
        ev["pred_" + name] = mdl.predict(ev[feats])
        imp = dict(zip(mdl.feature_name(), mdl.feature_importance("split").tolist()))
        rd["models"][name] = dict(n_feats=len(feats), importance_split=dict(sorted(imp.items(), key=lambda kv: -kv[1])))
    per = []
    for qk, g in ev.groupby("query", sort=False):
        lab = g.label.to_numpy()
        r = dict(query=qk, n=len(g), is_np=bool(g.is_np.iloc[0]), rank_orig=rank_of_pos(g.orig_pred.to_numpy(), lab))
        for name in VARIANTS:
            pr = g["pred_" + name].to_numpy()
            r["rank_" + name] = rank_of_pos(pr, lab)
            r["pospred_" + name] = float(pr[lab == 1][0])
        per.append(r)
    per = pd.DataFrame(per)
    per.to_csv(os.path.join(out_dir, "eval_per_query.csv"), index=False)
    rng = np.random.default_rng(SEED)

    def summ(rk, pp=None):
        rr = 1.0 / rk
        out = dict(mrr=float(rr.mean()), mrr25=float(np.where(rk <= 25, rr, 0).mean()),
                   top1=float((rk == 1).mean()), top3=float((rk <= 3).mean()))
        if pp is not None:
            out["truth_pred_ge_m1"] = float((pp >= -1).mean())
            out["truth_bonus_median"] = float(np.median(np.where(pp >= -1, 0.5 * (1 + np.clip(pp, -3, 3) / 3), 0)))
        return out
    rd["orig"] = summ(per.rank_orig.to_numpy())
    base_rr = 1.0 / per.rank_base.to_numpy()
    for name in VARIANTS:
        rd[name] = summ(per["rank_" + name].to_numpy(), per["pospred_" + name].to_numpy())
        npq = per[per.is_np]
        rd[name]["np_subset"] = dict(n=int(len(npq)), mrr=float((1.0 / npq["rank_" + name]).mean()) if len(npq) else None)
        if name != "base":
            d = 1.0 / per["rank_" + name].to_numpy() - base_rr
            lo, hi = boot_ci(d, rng)
            rd[name]["delta_mrr_vs_base"] = float(d.mean())
            rd[name]["delta_ci95"] = [lo, hi]
            rd[name]["queries_better_worse_same"] = [int((d > 0).sum()), int((d < 0).sum()), int((d == 0).sum())]
    rd["base_reproduces_expA238"] = dict(expA238_mrr_own=0.644139981110189, base_mrr=rd["base"]["mrr"],
                                         equal_to_1e9=abs(rd["base"]["mrr"] - 0.644139981110189) < 1e-9)
    f12 = rd["F12"]
    ok = rd["n_eval_queries"] >= 200 and f12["delta_mrr_vs_base"] >= 0.010 and f12["delta_ci95"][0] > 0
    rd["verdict"] = ("NOT_APPLICABLE (held-out queries with a positive < 200)" if rd["n_eval_queries"] < 200
                     else ("PASS" if ok else "FAIL"))
    return rd


# ---------------------------------------------------------------- main
def main():
    import multiprocessing as mp

    ensure_rdkit()
    src = os.path.join(WORK, "analog_src")
    write_channel_files(src)
    import analog_core as ac
    import frag_rescore as fr
    import lightgbm as lgb

    reading = dict(experiment="expA239", plan="EXP/EXP002/analog_own/expA239/README.md", mode=MODE,
                   n_queries_requested=N_QUERIES, seed=SEED, lightgbm=lgb.__version__, cpus=os.cpu_count())
    comp = [p for p in find("train.parquet") if "enveda" in p.lower() or "casmi" in p.lower()]
    train_path = comp[0]
    t = time.time()
    lib = ac.library_from_parquet(train_path)
    reading["library"] = dict(spectra=int(len(lib.prec)), structures=int(len(lib.structs)), seconds=round(time.time() - t))
    log("library", reading["library"])
    t = time.time()
    u, c, bad = build_env_df(lib)
    reading["env_df"] = dict(n_env_ids=int(len(u)), unparsable_structs=int(bad), seconds=round(time.time() - t))
    log("env df", reading["env_df"])

    queries = select_queries()
    spec = load_query_spectra(train_path, queries.ik14)
    log("query spectra", len(spec), "rows for", spec.inchikey14.nunique(), "molecules")
    qspecs = build_qspecs(ac, spec)
    logits, bits = {}, None
    try:
        logits, bits, info = fpnet_logits(src, spec)
        reading["fpnet"] = info
    except Exception as exc:  # noqa: BLE001
        reading["fpnet"] = dict(error=repr(exc)[:500])
        log("FPNET FAILED", repr(exc))
    del spec

    model_path = os.path.join(src, "analog_ranker3.txt")
    feats = [l for l in open(model_path).read().splitlines() if l.startswith("feature_names=")][0].split("=", 1)[1].split()
    assert feats == FEATS19, feats
    sidx = {k: i for i, k in enumerate(lib.structs.ik14)}
    fr.warmup()
    ac.modcos(np.ones(3, np.float32), np.ones(3, np.float32), np.ones(3, np.float32), np.ones(3, np.float32), 0.0, 0.02)
    G.update(ac=ac, fr=fr, lib=lib, model=None, model_path=model_path, feats=feats, qspecs=qspecs, sidx=sidx,
             logits=logits, bits=bits, cache={}, srows=struct_rows_index(lib), env_df=(u, c))

    recs, parts = [], []
    budget = GEN_BUDGET_H * 3600
    tasks = list(zip(queries.ik14, queries.held))
    with mp.get_context("fork").Pool(os.cpu_count()) as pool:
        it = pool.imap_unordered(one_query, tasks, chunksize=1)
        for n, (rec, f) in enumerate(it, 1):
            recs.append(rec)
            if f is not None:
                parts.append(f)
            if n % 100 == 0 or n == len(tasks) or MODE == "smoke":
                q = pd.DataFrame(recs)
                log(f"{n}/{len(tasks)} done; ok {int((q.status == 'ok').sum())}, pos {int(q.has_pos.sum())} "
                    f"(held {int((q.has_pos & q.held).sum())}); mean {q.seconds.mean():.1f}s/query, "
                    f"f1 {q.sec_f1.mean():.2f}s f2 {q.sec_f2.mean():.2f}s")
            if time.time() - T0 > budget:
                log("generation budget reached; not waiting for", len(tasks) - n, "queries")
                pool.terminate()
                break
    q = queries.merge(pd.DataFrame(recs).drop(columns="held"), on="ik14", how="left")
    st = q.status.fillna("not_run")
    q["has_pos"] = q.has_pos.fillna(False).astype(bool)
    q.to_csv(os.path.join(WORK, "queries.csv"), index=False)
    ok = st == "ok"
    reading["queries"] = dict(
        n=int(len(q)), n_run=int(st.ne("not_run").sum()), status=st.str.split(":").str[0].value_counts().to_dict(),
        with_pos=int(q.has_pos.sum()), held_with_pos=int((q.held & q.has_pos).sum()),
        train_with_pos=int((~q.held & q.has_pos).sum()),
        mean_seconds_per_query=float(q.seconds.mean()),
        mean_sec_f1_ok=float(q.sec_f1[ok].mean()), mean_sec_f2_ok=float(q.sec_f2[ok].mean()),
        p90_sec_f1_ok=float(q.sec_f1[ok].quantile(0.9)), p90_sec_f2_ok=float(q.sec_f2[ok].quantile(0.9)),
        wall_seconds_generation=round(time.time() - T0), errors=[s for s in st if s.startswith("error")][:5])
    reading["queries"]["inference_extra_minutes_290_mols_1cpu"] = round(
        290 * (reading["queries"]["mean_sec_f1_ok"] + reading["queries"]["mean_sec_f2_ok"]) / 60, 1)
    log("queries", reading["queries"])
    rows = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    if len(rows):
        rows = rows.merge(q[["ik14", "is_np"]].rename(columns={"ik14": "query"}), on="query", how="left")
        rows.assign(path_code=rows.path_code.astype(str)).to_parquet(os.path.join(WORK, "rows.parquet"), index=False)
        try:
            reading["result"] = train_eval(rows, model_path, WORK, smoke_codepath=(MODE == "smoke"))
            if MODE == "smoke":
                reading["result"]["note"] = "smoke: train = all queries with a positive, eval = same; code path only"
        except Exception as exc:  # noqa: BLE001 - rows.parquet is saved; train_eval can be rerun with --eval
            import traceback
            traceback.print_exc()
            reading["result"] = dict(error=repr(exc)[:500])
    reading["total_seconds"] = round(time.time() - T0)
    json.dump(reading, open(os.path.join(WORK, "reading.json"), "w"), indent=1, default=str)
    log("READING", json.dumps(reading.get("result", {}), default=str)[:4000])


# ---------------------------------------------------------------- stress test of F2 (README section "Leak stress test")
STRESS_T = (0.7, 0.5)          # Tanimoto (Morgan r2, 2048 bits) thresholds for removing the query's relatives


def stress_one(args):
    key = args
    ac, lib = G["ac"], G["lib"]
    from rdkit import Chem, DataStructs
    t = time.time()
    try:
        q = G["qspecs"].get(key, [])
        s = G["sidx"][key]
        nb = ac.neighbours(lib, q, exclude_struct=s) if q else []
        if not nb:
            return dict(ik14=key, status="no_nb"), None
        cands = ac.generate_candidates(lib, nb)
        if cands.empty:
            return dict(ik14=key, status="no_cands"), None
        f = cands.groupby("ik14").agg(smiles=("smiles", "first")).reset_index()
        qfp = G["fpgen"].GetFingerprint(Chem.MolFromSmiles(lib.structs.smiles[s]))
        sims = np.array(DataStructs.BulkTanimotoSimilarity(qfp, G["libfps"]))
        nbset = {int(x[0]) for x in nb}
        out = f[["ik14"]].copy()
        rec = dict(ik14=key, status="ok")
        for tag, thr in [("r0", None)] + [("t%02d" % int(round(100 * x)), x) for x in STRESS_T]:
            rem = {s} if thr is None else ({s} | {int(i) for i in np.where(sims >= thr)[0]}) - nbset
            rec["n_removed_" + tag] = len(rem)
            sub = {}
            for i in rem:
                e = env_ids(lib.structs.smiles[i])
                if e is not None:
                    for x in e.tolist():
                        sub[x] = sub.get(x, 0) + 1
            g = add_f2_sub(f, cands, lib, sub)
            for c in F2:
                out[c + "_" + tag] = g[c].to_numpy()
        out["query"] = key
        rec["seconds"] = round(time.time() - t, 2)
        return rec, out
    except Exception as exc:  # noqa: BLE001
        return dict(ik14=key, status="error:" + repr(exc)[:200]), None


def add_f2_sub(f, cands, lib, sub):
    """add_f2 with an arbitrary removal Counter (env id -> number of removed structures having it)."""
    parent = cands.sort_values("nb_rank", kind="mergesort").drop_duplicates("ik14").set_index("ik14").nb
    penv = {}
    emin, emean, en0 = [], [], []
    for k, smi in zip(f.ik14, f.smiles):
        ns = int(parent[k])
        if ns not in penv:
            pe = env_ids(lib.structs.smiles[ns])
            penv[ns] = set(pe.tolist()) if pe is not None else set()
        ce = env_ids(smi)
        new = [e for e in (ce.tolist() if ce is not None else []) if e not in penv[ns]]
        if not new:
            emin.append(np.nan); emean.append(np.nan); en0.append(np.nan)
            continue
        cnt = env_counts(np.array(new, np.uint64)) - np.array([sub.get(e, 0) for e in new], np.int64)
        assert cnt.min() >= 0
        lc = np.log1p(cnt)
        emin.append(float(lc.min())); emean.append(float(lc.mean())); en0.append(float((cnt == 0).sum()))
    return pd.DataFrame(dict(env_min=emin, env_mean=emean, env_n0=en0))


def stress_main():
    import multiprocessing as mp
    from rdkit import Chem
    from rdkit.Chem import rdFingerprintGenerator as rg

    ensure_rdkit()
    src = os.path.join(WORK, "analog_src")
    write_channel_files(src)
    import analog_core as ac
    reading = dict(experiment="expA239-stress", mode=MODE, thresholds=STRESS_T, cpus=os.cpu_count())
    train_path = [p for p in find("train.parquet") if "enveda" in p.lower() or "casmi" in p.lower()][0]
    lib = ac.library_from_parquet(train_path)
    u, c, bad = build_env_df(lib)
    fpgen = rg.GetMorganGenerator(radius=2, fpSize=2048)
    libfps = [fpgen.GetFingerprint(Chem.MolFromSmiles(x)) for x in lib.structs.smiles]
    log("library + env df + fps ready")
    q = pd.read_csv(io.BytesIO(lzma.decompress(base64.b85decode(EMBED_QUERIES))))
    q = q[q.held.astype(bool)].reset_index(drop=True)
    spec = load_query_spectra(train_path, q.ik14)
    qspecs = build_qspecs(ac, spec)
    del spec
    G.update(ac=ac, lib=lib, qspecs=qspecs, sidx={k: i for i, k in enumerate(lib.structs.ik14)},
             env_df=(u, c), fpgen=fpgen, libfps=libfps)
    ac.modcos(np.ones(3, np.float32), np.ones(3, np.float32), np.ones(3, np.float32), np.ones(3, np.float32), 0.0, 0.02)
    recs, parts = [], []
    with mp.get_context("fork").Pool(os.cpu_count()) as pool:
        for n, (rec, f) in enumerate(pool.imap_unordered(stress_one, list(q.ik14), chunksize=1), 1):
            recs.append(rec)
            if f is not None:
                parts.append(f)
            if n % 100 == 0 or n == len(q):
                log(n, "of", len(q))
    recs = pd.DataFrame(recs)
    recs.to_csv(os.path.join(WORK, "stress_queries.csv"), index=False)
    pd.concat(parts, ignore_index=True).to_parquet(os.path.join(WORK, "stress_rows.parquet"), index=False)
    reading["status"] = recs.status.str.split(":").str[0].value_counts().to_dict()
    for col in [c for c in recs.columns if c.startswith("n_removed_")]:
        reading[col] = recs[col].describe().to_dict()
    reading["total_seconds"] = round(time.time() - T0)
    json.dump(reading, open(os.path.join(WORK, "stress_reading.json"), "w"), indent=1, default=str)
    log("STRESS", reading)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--eval":
        d = sys.argv[2]
        WORK = d
        r = pd.read_parquet(os.path.join(d, "rows.parquet"))
        print(json.dumps(train_eval(r, os.path.join(d, "analog_ranker3.txt"), d), indent=1, default=str))
    elif MODE == "stress":
        stress_main()
    else:
        main()
