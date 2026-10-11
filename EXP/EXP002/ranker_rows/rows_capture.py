def fold_hold_keys():
    """ours (ranker rows): structures the fold-safe FPNet never saw (fold 'hold'), minus the fold0_np validation
    molecules (EXCLUDE_IK14, inlined by the builder) so the trained ranker can be scored on val_fold0np_* dumps."""
    sp = pd.read_parquet(find('casmi26-fold-safe-fpnet/**/split.parquet'))
    return set(sp.inchikey14[sp.fold == 'hold']) - set(EXCLUDE_IK14)


_ROWS, _ROWS_PART, _ROWS_TRUTH = [], [0], {}


def _rows_add(mid, C, X, F, names, score, lib_max, top=200):
    """ours: candidate rows of one molecule -> engine features X (casmi FEATURES) + fe_v4 family features F, the public
    ranker score, and label = candidate metric key equals the truth's. Keeps the top `top` by public score plus every
    truth row (so the label is always present when the engine proposed the truth)."""
    import numpy as np
    if not _ROWS_TRUTH:
        lab = pd.read_csv(os.path.join(STAGE, 'val_labels.csv'))
        _ROWS_TRUTH.update({str(m): chem.score_key(s) for m, s in zip(lab.molecule_id, lab.smiles)})
    tk = _ROWS_TRUTH.get(str(mid))
    keys = np.asarray(C.key, dtype=object)
    y = (keys == tk) if tk else np.zeros(len(keys), bool)
    keep = np.zeros(len(keys), bool)
    keep[np.argsort(-score, kind='stable')[:top]] = True
    keep |= y
    ix = np.where(keep)[0]
    cols = list(FEATURES) + list(names)
    M = np.concatenate([X, F], 1)[ix].astype(np.float32)
    d = pd.DataFrame(M, columns=cols)
    d.insert(0, 'mid', str(mid)); d.insert(1, 'cand', ix.astype(np.int32)); d.insert(2, 'y', y[ix].astype(np.int8))
    d.insert(3, 'pub_score', score[ix].astype(np.float32)); d.insert(4, 'lib_max_mol', np.float32(lib_max))
    d.insert(5, 'pid', np.asarray(C.pid)[ix].astype(np.int64)); d.insert(6, 'formula', np.asarray(C.formula, dtype=object)[ix])
    _ROWS.append(d)
    if len(_ROWS) >= 200:
        _rows_flush()


def _rows_flush():
    if not _ROWS:
        return
    out = os.path.join('/kaggle/working', f'rank_rows_s{ROWS_SHARD}_p{_ROWS_PART[0]:03d}.parquet')
    pd.concat(_ROWS, ignore_index=True).to_parquet(out, index=False)
    log('ranker rows written', out, sum(len(d) for d in _ROWS), 'rows', len(_ROWS), 'molecules')
    _ROWS.clear(); _ROWS_PART[0] += 1


