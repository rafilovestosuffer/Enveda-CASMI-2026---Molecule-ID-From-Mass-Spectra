"""expA238: retrain the V66AG analog ranker with our own code (pre-registration D-2026-12-03-03).

Runs as a Kaggle CPU kernel (built by build_kernel.py, which fills EMBED with the five channel files).
Steps: library (channel code) -> held-out library queries -> FPNet logits (channel subprocess) -> candidates and the
19 features per query with the query's own InChIKey14 excluded from the neighbour library -> label -> LightGBM
lambdarank with the analog_ranker3.txt parameters -> held-out MRR / Spearman vs the original -> reading.json.
The channel files (analog_core, analog_gen, analog_fpnet, frag_rescore, analog_ranker3.txt) are imported unchanged.

Local re-evaluation of a finished run: python expa238_kernel.py --eval <dir with rows.parquet and analog_ranker3.txt>
"""
import base64
import glob
import hashlib
import json
import lzma
import os
import subprocess
import sys
import time

import numpy as np
import pandas as pd

MODE = "smoke"                 # set by build_kernel.py: 'smoke' or 'full'
N_QUERIES = 30                 # set by build_kernel.py
SEED = 238
HELD_FRAC = 0.30
GEN_BUDGET_H = 10.0            # stop starting new queries after this many hours (full run)
EMBED = {}                     # name -> (sha256, b85(lzma(bytes))), filled by build_kernel.py

FEATS19 = ["n_nb", "max_sc", "sum_sc", "min_rank", "max_nm", "min_steps", "n_alt", "frag", "frag_rank",
           "frag_gap", "n_cands", "path_code", "q_best_sc", "sc_gap", "atoms", "fp_ab_z", "fp_ab_rank",
           "fp_f0_z", "fp_f0_rank"]
PARAMS = dict(objective="lambdarank", metric="map", learning_rate=0.05, num_leaves=31, min_data_in_leaf=20,
              bagging_fraction=0.8, bagging_freq=1, bagging_seed=3, feature_fraction=0.8, feature_fraction_seed=2,
              lambdarank_truncation_level=25, verbosity=-1)
NUM_ROUNDS = 300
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


# ---------------------------------------------------------------- queries
def select_queries(lib, split_path):
    sp = pd.read_parquet(split_path)
    in_lib = set(lib.structs.ik14)
    sp = sp[sp.inchikey14.isin(in_lib)].drop_duplicates("inchikey14")
    rng = np.random.default_rng(SEED)
    np_keys = sorted(sp.inchikey14[sp.fold == "np"])
    hold_keys = sorted(sp.inchikey14[sp.fold == "hold"])
    log(f"query pool: {len(hold_keys)} fold-0 'hold' + {len(np_keys)} 'np' library molecules")
    n_np = min(len(np_keys), N_QUERIES // 10) if MODE == "smoke" else len(np_keys)
    pick_np = list(rng.permutation(np_keys)[:n_np])
    pick_hold = list(rng.permutation(hold_keys)[:max(0, N_QUERIES - n_np)])
    keys = list(rng.permutation(pick_np + pick_hold))
    held = rng.random(len(keys)) < HELD_FRAC
    q = pd.DataFrame(dict(ik14=keys, held=held, is_np=[k in set(np_keys) for k in keys]))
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
    ab = find("casmi26-v3-models/fpnet_*.pt")
    fold0 = find("fpnet_fold0.pt")[0]
    bits = np.load(find("casmi26-v2-pool/fp_bits.npy")[0])
    assert len(ab) == 2, ab
    pq_path = os.path.join(WORK, "query_spectra.parquet")
    spec.sort_values("file_order").assign(molecule_id=lambda d: d.inchikey14).to_parquet(pq_path)
    out_npz = os.path.join(WORK, "query_logits.npz")
    # Honest logits only: the A+B bank (casmi26-v3-models) was trained on these library molecules, so its fp_ab
    # features would leak the answer. fpnet_fold0.pt never saw fold-0 / NP molecules; its logits feed BOTH fp
    # channels (z_ab = z_f0), computed with analog_fpnet's own spectra_of / molecule_logits (unchanged).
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
    return logits, bits, dict(fp_ab_source="fpnet_fold0.pt (honest stand-in for the A+B bank; z_ab = z_f0)",
                              fpnet_rc=r.returncode, fpnet_seconds=round(time.time() - t), n_logits=len(logits),
                              fpnet_inputs=dict(code=code, ab=ab, fold0=fold0))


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


# ---------------------------------------------------------------- per-query rows (forked workers share globals)
G = {}


def one_query(args):
    key, held = args
    ac, lib = G["ac"], G["lib"]
    if G.get("model") is None:   # loaded per worker: no OpenMP state crosses the fork
        import lightgbm as lgb
        G["model"] = lgb.Booster(model_file=G["model_path"])
    model = G["model"]
    t = time.time()
    rec = dict(ik14=key, held=held, status="", n_nb=0, n_cands=0, has_pos=False, seconds=0.0)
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
        return rec, f[["query", "held", "has_fp", "ik14", "label", "orig_pred"] + G["feats"]]
    except Exception as exc:  # noqa: BLE001
        rec["status"] = "error:" + repr(exc)[:200]
        return rec, None
    finally:
        rec["seconds"] = round(time.time() - t, 2)


# ---------------------------------------------------------------- train + evaluate
def rr(pred, label):
    p = pred[label == 1][0]
    return 1.0 / (1 + int((pred > p).sum()))


def train_eval(rows, queries, orig_model_path, out_dir, smoke_codepath=False):
    import lightgbm as lgb
    from scipy.stats import spearmanr

    codes = json.loads(open(orig_model_path).read().split("pandas_categorical:")[1].strip())[0]
    rows = rows.copy()
    rows["path_code"] = pd.Categorical(rows.path_code.astype(object), categories=codes)
    pos = rows.groupby("query").label.transform("max") == 1
    tr = rows[~rows.held & pos].sort_values("query", kind="mergesort")
    ev = rows[(rows.held | smoke_codepath) & pos]
    rd = dict(n_train_queries_with_pos=int(tr["query"].nunique()), n_train_rows=len(tr),
              n_eval_queries=int(ev["query"].nunique()), n_eval_rows=len(ev))
    log("train/eval", rd)
    if rd["n_train_queries_with_pos"] < 2 or rd["n_eval_queries"] < 1:
        rd["verdict"] = "NOT_APPLICABLE (too few queries with a positive)"
        return rd
    grp = tr.groupby("query", sort=False).size().to_numpy()
    ds = lgb.Dataset(tr[FEATS19], label=tr.label.to_numpy(), group=grp, categorical_feature="auto")
    own = lgb.train(dict(PARAMS), ds, num_boost_round=NUM_ROUNDS)
    own_path = os.path.join(out_dir, "analog_ranker_own.txt")
    own.save_model(own_path)

    # header parameter diff (own vs original)
    def params_block(path):
        txt = open(path).read()
        blk = txt.split("\nparameters:\n")[1].split("\nend of parameters")[0]
        return dict(l.strip("[]").split(": ", 1) if ": " in l else (l.strip("[]").rstrip(":"), "")
                    for l in blk.splitlines() if l.startswith("["))
    po, pm = params_block(orig_model_path), params_block(own_path)
    rd["param_diff_vs_original"] = {k: [po.get(k), pm.get(k)] for k in sorted(set(po) | set(pm))
                                    if po.get(k) != pm.get(k)}

    ev = ev.copy()
    ev["own_pred"] = own.predict(ev[FEATS19])
    per = []
    for qk, g in ev.groupby("query", sort=False):
        lab = g.label.to_numpy()
        ro, rm = rr(g.orig_pred.to_numpy(), lab), rr(g.own_pred.to_numpy(), lab)
        sp = np.nan
        if len(g) >= 3:
            sp = spearmanr(g.own_pred, g.orig_pred).correlation
        per.append(dict(query=qk, n=len(g), rr_orig=ro, rr_own=rm, spearman=sp, is_np=bool(g.is_np.iloc[0])))
    per = pd.DataFrame(per)
    per.to_csv(os.path.join(out_dir, "eval_per_query.csv"), index=False)
    mrr_o, mrr_m = float(per.rr_orig.mean()), float(per.rr_own.mean())
    sp_ok = per.spearman.dropna()
    med_sp = float(sp_ok.median()) if len(sp_ok) else float("nan")
    t25 = lambda r: np.where(r >= 1 / 25, r, 0.0)
    rd.update(mrr_orig=mrr_o, mrr_own=mrr_m, mrr_ratio=mrr_m / mrr_o if mrr_o > 0 else float("nan"),
              median_spearman=med_sp, n_spearman=int(len(sp_ok)),
              n_spearman_excluded_lt3=int((per.n < 3).sum()),
              n_spearman_excluded_nan=int(((per.n >= 3) & per.spearman.isna()).sum()),
              mrr25_orig=float(t25(per.rr_orig).mean()), mrr25_own=float(t25(per.rr_own).mean()),
              top1_orig=float((per.rr_orig == 1).mean()), top1_own=float((per.rr_own == 1).mean()))
    npq = per[per.is_np]
    rd["np_subset"] = dict(n=int(len(npq)), mrr_orig=float(npq.rr_orig.mean()) if len(npq) else None,
                           mrr_own=float(npq.rr_own.mean()) if len(npq) else None)
    # Spearman over all held-out queries with >= 3 candidates (with or without a positive), not gating
    allh = rows[rows.held | smoke_codepath].copy()
    allh["own_pred"] = own.predict(allh[FEATS19])
    sps = [spearmanr(g.own_pred, g.orig_pred).correlation for _, g in allh.groupby("query") if len(g) >= 3]
    sps = pd.Series(sps).dropna()
    rd["all_heldout_spearman"] = dict(n=int(len(sps)), median=float(sps.median()) if len(sps) else None)
    imp = dict(zip(own.feature_name(), own.feature_importance("split").tolist()))
    rd["own_feature_importance_split"] = dict(sorted(imp.items(), key=lambda kv: -kv[1]))
    ok = rd["n_eval_queries"] >= 200 and rd["mrr_ratio"] >= 0.9 and med_sp >= 0.70
    if rd["n_eval_queries"] < 200:
        rd["verdict"] = "NOT_APPLICABLE (held-out queries with a positive < 200)"
    else:
        rd["verdict"] = "PASS" if ok else "FAIL"
    rd["gates"] = dict(n_eval_ge_200=rd["n_eval_queries"] >= 200, mrr_ratio_ge_0p9=rd["mrr_ratio"] >= 0.9,
                       median_spearman_ge_0p70=med_sp >= 0.70)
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

    reading = dict(experiment="expA238", rule="D-2026-12-03-03", mode=MODE, n_queries_requested=N_QUERIES,
                   seed=SEED, held_frac=HELD_FRAC, lightgbm=lgb.__version__, cpus=os.cpu_count())
    comp = [p for p in find("train.parquet") if "enveda" in p.lower() or "casmi" in p.lower()]
    train_path = comp[0]
    reading["train_parquet"] = train_path
    t = time.time()
    lib = ac.library_from_parquet(train_path)
    reading["library"] = dict(spectra=int(len(lib.prec)), structures=int(len(lib.structs)), seconds=round(time.time() - t))
    log("library", reading["library"])

    split_path = [p for p in find("split.parquet") if "fold-safe-fpnet" in p][0]
    reading["split_parquet"] = split_path
    queries = select_queries(lib, split_path)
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
    G.update(ac=ac, lib=lib, model=None, model_path=model_path, feats=feats, qspecs=qspecs, sidx=sidx, logits=logits, bits=bits, cache={})

    recs, parts = [], []
    budget = GEN_BUDGET_H * 3600
    tasks = list(zip(queries.ik14, queries.held))
    stopped = 0
    with mp.get_context("fork").Pool(os.cpu_count()) as pool:
        it = pool.imap_unordered(one_query, tasks, chunksize=1)
        for n, (rec, f) in enumerate(it, 1):
            recs.append(rec)
            if f is not None:
                parts.append(f)
            if n % 100 == 0 or n == len(tasks):
                q = pd.DataFrame(recs)
                log(f"{n}/{len(tasks)} done; ok {int((q.status == 'ok').sum())}, pos {int(q.has_pos.sum())} "
                    f"(held {int((q.has_pos & q.held).sum())}); mean {q.seconds.mean():.1f}s/query")
            if time.time() - T0 > budget:
                stopped = len(tasks) - n
                log("generation budget reached; not waiting for", stopped, "queries")
                pool.terminate()
                break
    q = queries.merge(pd.DataFrame(recs).drop(columns="held"), on="ik14", how="left")
    st = q.status.fillna("not_run")
    q["has_pos"] = q.has_pos.fillna(False).astype(bool)
    q.to_csv(os.path.join(WORK, "queries.csv"), index=False)
    reading["queries"] = dict(
        n=int(len(q)), n_run=int(st.ne("not_run").sum()), status=st.str.split(":").str[0].value_counts().to_dict(),
        with_pos=int(q.has_pos.sum()), held=int(q.held.sum()),
        held_with_pos=int((q.held & q.has_pos).sum()),
        held_ok_without_pos=int((q.held & (st == "ok") & ~q.has_pos).sum()),
        train_with_pos=int((~q.held & q.has_pos).sum()),
        mean_seconds_per_query=float(q.seconds.mean()), wall_seconds_generation=round(time.time() - T0),
        np_queries=int(q.is_np.sum()), queries_without_fp_logits=int((st == "ok").sum() - sum(
            1 for k in q.ik14[st == "ok"] if k in logits)))
    log("queries", reading["queries"])
    rows = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    if len(rows):
        rows = rows.merge(q[["ik14", "is_np"]].rename(columns={"ik14": "query"}), on="query", how="left")
        rows.assign(path_code=rows.path_code.astype(str)).to_parquet(os.path.join(WORK, "rows.parquet"), index=False)
        try:
            reading["result"] = train_eval(rows, q, os.path.join(src, "analog_ranker3.txt"), WORK)
        except Exception as exc:  # noqa: BLE001 - rows.parquet is saved; train_eval can be rerun with --eval
            import traceback
            traceback.print_exc()
            reading["result"] = dict(error=repr(exc)[:500])
        if MODE == "smoke":   # code-path test only (train = eval = every query with a positive); no meaning
            try:
                os.makedirs(os.path.join(WORK, "smoke_codepath"), exist_ok=True)
                reading["smoke_codepath_only"] = train_eval(rows.assign(held=False), q, os.path.join(
                    src, "analog_ranker3.txt"), os.path.join(WORK, "smoke_codepath"), smoke_codepath=True)
            except Exception as exc:  # noqa: BLE001
                import traceback
                traceback.print_exc()
                reading["smoke_codepath_only"] = dict(error=repr(exc)[:500])
    reading["total_seconds"] = round(time.time() - T0)
    json.dump(reading, open(os.path.join(WORK, "reading.json"), "w"), indent=1, default=str)
    log("READING", json.dumps(reading.get("result", {}), default=str)[:3000])


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--eval":
        d = sys.argv[2]
        WORK = d
        r = pd.read_parquet(os.path.join(d, "rows.parquet"))
        print(json.dumps(train_eval(r, None, os.path.join(d, "analog_ranker3.txt"), d), indent=1, default=str))
    else:
        main()
