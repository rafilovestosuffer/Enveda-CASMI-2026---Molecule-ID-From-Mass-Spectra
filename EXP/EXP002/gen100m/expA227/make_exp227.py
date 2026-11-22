"""Build EXP/EXP002/gen100m/expA227/enveda_exp227_fragorder.py from the expA226 script (identical candidate code path) plus a
MetFrag-lite re-order of the head of the merged list. frag_rescore.py (child-106 cell 15, Huseyin Emre Aksoy's untrained
MetFrag-lite) is embedded as a string and written to /kaggle/working at run time."""
import hashlib
import sys
from pathlib import Path

root = Path(sys.argv[1])
src = (root / 'EXP/EXP002/gen100m/expA226/enveda_exp226_c3reach.py').read_text(encoding='utf-8')
frag = (root / 'EXP/EXP002/gen100m/expA227/frag_rescore.py').read_text(encoding='utf-8')
FSHA = hashlib.sha256(frag.encode('utf-8')).hexdigest()
s = src


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, (n, old[:100])
    s = s.replace(old, new)


rep('''"""expA226 (pre-registered in reports/expA226_prereg_2026-11-22.md): does merging DeeperNet's one-step transform products
(c3t, A128; deepernet/casmi26-c3gen, CC BY-NC-SA 4.0) with the Tay et al. 2023 RNN candidates raise the spectrum-scored
top-1 of an unseen NP-like structure? Class-3 simulation: the structure (and every pool row of the same tautomer) is removed
from the pool's formula index, from the database window and from every exclusion set. Honest scorer: fpnet_fold0.pt on
fold 'hold' structures. Identity everywhere = expA223/expA225's HetAtomTautomer hash of the stereo-free structure. CPU only.
Outputs (/kaggle/working): expA226.json (metrics + the rule's reading), expA226_ranks.csv (one row per structure).
"""''',
    '''"""expA227 (pre-registered in reports/expA227_prereg_2026-11-22.md): does adding child-106's untrained MetFrag-lite score
(frag_rescore.py, DEFAULT_CFG) to the merged candidates' order raise the spectrum-scored top-1 of an unseen NP-like structure?
Everything up to the merged order is expA226's code unchanged (same panel, class-3 removal, RNN + c3t + A128 candidates merged
by the HetAtomTautomer hash, base order z(f.z, fpnet_fold0) + 0.25 ln(1 + count)). New: the top HEAD candidates of the base
order are re-ordered among themselves by base + w * z(MetFrag-lite over the head) (DeeperNet's c3t design, w = 0.5 primary;
0.25 / 1.0 / MetFrag-only secondary); candidates below the head keep their ranks. CPU only.
Outputs (/kaggle/working): expA227.json (metrics + the rule's reading), expA227_ranks.csv (one row per structure).
"""''')
rep("K, BETA, PPM, NPER, MAX_SPEC, NDB = 500, 0.25, 10.0, 500, 16, 25\n",
    "K, BETA, PPM, NPER, MAX_SPEC, NDB = 500, 0.25, 10.0, 500, 16, 25\n"
    "HEAD, WS, W_PRIMARY = 50, (0.25, 0.5, 1.0), 0.5\n")
rep("REPORT = {'rdkit': rdkit.__version__, 'K': K, 'beta': BETA, 'ppm': PPM, 'n_db': NDB, 'cpus': NCPU, 'stages': {}}\n",
    "REPORT = {'rdkit': rdkit.__version__, 'K': K, 'beta': BETA, 'ppm': PPM, 'n_db': NDB, 'cpus': NCPU, 'stages': {},\n"
    "          'head': HEAD, 'weights': list(WS), 'w_primary': W_PRIMARY}\n"
    "FRAG_SRC = " + repr(frag) + "\n"
    "FRAG_SHA = '" + FSHA + "'\n"
    "assert hashlib.sha256(FRAG_SRC.encode('utf-8')).hexdigest() == FRAG_SHA\n"
    "with open(f'{W}/frag_rescore.py', 'w', encoding='utf-8') as _f:\n"
    "    _f.write(FRAG_SRC)\n"
    "sys.path.insert(0, W)\n"
    "os.environ.setdefault('NUMBA_CACHE_DIR', '/tmp/numba_cache')\n"
    "import frag_rescore as frag  # noqa: E402\n"
    "REPORT['frag'] = dict(sha256=FRAG_SHA, cfg={k: (list(v) if isinstance(v, tuple) else v) for k, v in frag.DEFAULT_CFG.items()})\n")
rep("    with open(f'{W}/expA226.json', 'w') as f:\n", "    with open(f'{W}/expA227.json', 'w') as f:\n")
# spectra for MetFrag-lite: child-106's select_spectra (top 120 peaks, >= 5 peaks, two per (adduct, CE/10) bucket, at most 12)
rep("# ------------------------------------------------------------------ 1. panel (two strata)\n",
    '''def select_spectra(frame, max_n=12):
    """child-106 cell 15 select_spectra, unchanged logic: MetFrag-lite input spectra of one structure."""
    out, by_bucket = [], {}
    for r in frame.itertuples(index=False):
        mz = np.asarray(r.ms2_mzs, dtype=float).ravel() if r.ms2_mzs is not None else np.zeros(0)
        it = np.asarray(r.ms2_normalized_intensities, dtype=float).ravel() if r.ms2_normalized_intensities is not None else np.zeros(0)
        n = min(len(mz), len(it))
        mz, it = mz[:n], it[:n]
        good = np.isfinite(mz) & np.isfinite(it) & (it > 0)
        if good.sum() < 5:
            continue
        order = np.argsort(it[good])[-120:]
        mz, it = mz[good][order], it[good][order]
        ce = r.collision_energy_ev
        try:
            e = float(np.mean(np.atleast_1d(np.asarray(ce, dtype=float)))) if ce is not None else 30.0
        except (TypeError, ValueError):
            e = 30.0
        e = e if np.isfinite(e) else 30.0
        adduct = str(r.adduct)
        mode = 1 if str(r.ionization_mode).lower() == 'positive' else -1
        try:
            prec = float(r.precursor_mz)
        except (TypeError, ValueError):
            prec = float(mz.max())
        item = {'mz': mz, 'it': it, 'adduct': adduct, 'prec': prec if np.isfinite(prec) else float(mz.max()), 'mode': mode}
        by_bucket.setdefault((adduct, round(e / 10)), []).append((int(good.sum()), item))
    for key in sorted(by_bucket):
        out += [v for _, v in sorted(by_bucket[key], key=lambda x: -x[0])[:2]]
    return out[:max_n]


# ------------------------------------------------------------------ 1. panel (two strata)
''')
rep("Z, nolog = {}, 0\n", "Z, nolog, SPEC = {}, 0, {}\n")
rep("    Z[k] = np.asarray(z, np.float32)\n",
    "    Z[k] = np.asarray(z, np.float32)\n"
    "    SPEC[k] = select_spectra(sub[sub['adduct'].isin(ADD10)])\n")
rep("REPORT['logits'] = dict(structures=len(Z), no_logits=nolog)\n",
    "REPORT['logits'] = dict(structures=len(Z), no_logits=nolog, frag_spectra_median=float(np.median([len(v) for v in SPEC.values()])) if SPEC else 0.0,\n"
    "                        frag_no_spectra=int(sum(len(v) == 0 for v in SPEC.values())))\n")
rep("RULES = G.rules_all()\nlog('pool', len(POOL.key), 'rules', len(RULES))\n",
    "RULES = G.rules_all()\nlog('pool', len(POOL.key), 'rules', len(RULES))\n"
    "frag.warmup()   # compile the numba kernel before the fork, so the workers inherit it\n"
    "FCACHE = {}\n")
# the re-order of the head, inside work(), right after the base-order rank
rep("            row['rank_merged'] = rank_of(zstd(scores) + BETA * np.log1p(cnt), ti)\n",
    "            base_c = zstd(scores) + BETA * np.log1p(cnt)\n"
    "            row['rank_merged'] = rank_of(base_c, ti)\n"
    "            bc = np.where(np.isfinite(base_c), base_c, -np.inf)\n"
    "            head = [int(i) for i in np.argsort(-bc, kind='stable')[:HEAD] if np.isfinite(bc[i])]\n"
    "            row['truth_in_head'] = ti in head\n"
    "            if len(FCACHE) > 30000:\n"
    "                FCACHE.clear()\n"
    "            tf = time.time()\n"
    "            fv = np.array([np.nan if v is None else float(v) for v in\n"
    "                           frag.score_molecule(SPEC.get(ik) or [], [cands[hk[i]][0] for i in head], cache=FCACHE)], dtype=float) if head else np.zeros(0)\n"
    "            row['frag_secs'] = round(time.time() - tf, 2)\n"
    "            row['frag_finite_share'] = float(np.isfinite(fv).mean()) if len(fv) else 0.0\n"
    "            fz_ = np.nan_to_num(zstd(fv)) if len(fv) else fv\n"
    "            if ti in head:\n"
    "                j = head.index(ti)\n"
    "                row['truth_frag'] = float(fv[j]) if np.isfinite(fv[j]) else None\n"
    "                hb = bc[head]\n"
    "                for w_ in WS:\n"
    "                    row[f'rank_f{w_:g}'.replace('.', '')] = rank_of(hb + w_ * fz_, j)\n"
    "                row['rank_fonly'] = rank_of(np.where(np.isfinite(fv), fv, -np.inf), j)\n"
    "            else:\n"
    "                for w_ in WS:\n"
    "                    row[f'rank_f{w_:g}'.replace('.', '')] = row['rank_merged']\n"
    "                row['rank_fonly'] = row['rank_merged']\n")
rep("            pd.DataFrame(rows).to_csv(f'{W}/expA226_ranks.csv', index=False)\n",
    "            pd.DataFrame(rows).to_csv(f'{W}/expA227_ranks.csv', index=False)\n")
rep("R.to_csv(f'{W}/expA226_ranks.csv', index=False)\n", "R.to_csv(f'{W}/expA227_ranks.csv', index=False)\n")
RANKCOLS = "('rank_merged', 'rank_f025', 'rank_f05', 'rank_f1', 'rank_fonly')"
rep("        out[sp_name][stn] = {m: strat(ds, m) for m in ('rank_rnn', 'rank_merged', 'rank_transforms_only')}\n",
    f"        out[sp_name][stn] = {{m: strat(ds, m) for m in {RANKCOLS}}}\n")
rep("                                                                        'true_formula_in_db_forms', 'true_formula_in_db_top3')}\n",
    "                                                                        'true_formula_in_db_forms', 'true_formula_in_db_top3', 'truth_in_head')}\n")
# the reading: primary w = 0.5 vs the base merged order (paired, same rows)
rep("    ra_m, rra_m = rr_of('rank_merged', A)\n    ra_r, rra_r = rr_of('rank_rnn', A)\n"
    "    rb_m, rrb_m = rr_of('rank_merged', B)\n    rb_r, rrb_r = rr_of('rank_rnn', B)\n",
    "    ra_m, rra_m = rr_of('rank_f05', A)\n    ra_r, rra_r = rr_of('rank_merged', A)\n"
    "    rb_m, rrb_m = rr_of('rank_f05', B)\n    rb_r, rrb_r = rr_of('rank_merged', B)\n")
rep("    REPORT['reading'] = dict(c=c, n_test_contained=int(len(A)), n_test_not=int(len(B)), top1_merged=t1_m, top1_rnn=t1_r,\n"
    "                             top1_diff=t1_m - t1_r, mrr_merged=m_m, mrr_rnn=m_r, mrr_diff=m_m - m_r,\n",
    "    t3 = lambda col: c * mean((rr_of(col, A)[0] <= 3).astype(float)) + (1 - c) * mean((rr_of(col, B)[0] <= 3).astype(float))\n"
    "    REPORT['reading'] = dict(c=c, n_test_contained=int(len(A)), n_test_not=int(len(B)), top1_frag05=t1_m, top1_base=t1_r,\n"
    "                             top1_diff=t1_m - t1_r, top3_frag05=t3('rank_f05'), top3_base=t3('rank_merged'),\n"
    "                             mrr_frag05=m_m, mrr_base=m_r, mrr_diff=m_m - m_r,\n")
assert 'expA226.json' not in s and 'expA226_ranks' not in s, 'expA226 output names left in the code'
out = root / 'EXP/EXP002/gen100m/expA227/enveda_exp227_fragorder.py'
out.write_text(s, encoding='utf-8', newline='\n')
compile(s, str(out), 'exec')
print('wrote', out, len(s), 'frag sha', FSHA[:16])
