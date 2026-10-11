def build_validation_rows(comp, out, n, seed, max_spec, only, shard=0, nshard=1, prefer='enveda-180'):
    """ours (EXP002 ranker rows): like build_validation_lib, but every structure of `only` with test-adduct spectra is
    eligible (single-library structures become no-reference queries, multi-library ones keep the other libraries),
    restricted to shard `shard` of `nshard` (crc32 of the InChIKey14). Original lib-class docstring follows.
    Hold out n structures from `only` that have spectra in >= 2 libraries. Per structure the
    query library is `prefer` (enveda-180 timsTOF, like the hidden test) when present, else its largest library. Query
    spectra come from that library only. From train.parquet, only the rows of that library (for the structure and its
    tautomer twins) are removed; every OTHER library's spectra of the structure stay searchable. That is the
    'reference_in_other_libraries' class: a new measurement of a compound that has public reference spectra."""
    import numpy as np, pyarrow as pa, pyarrow.parquet as pq, pyarrow.compute as pc
    src = os.path.join(comp, 'train.parquet')
    meta = pq.read_table(src, columns=['ingest_lib', 'inchikey14', 'adduct']).to_pandas()
    meta = meta[meta.inchikey14.isin(only)]
    nlib = meta.groupby('inchikey14').ingest_lib.nunique()
    import zlib
    multi = set(k for k in nlib.index if zlib.crc32(str(k).encode()) % nshard == shard)
    qmeta = meta[meta.inchikey14.isin(multi) & meta.adduct.isin(TEST_ADDUCTS)]
    cnt = qmeta.groupby(['inchikey14', 'ingest_lib']).size().reset_index(name='n')
    qlib = {}
    for k, g in cnt.groupby('inchikey14'):
        libs = set(g.ingest_lib)
        qlib[k] = prefer if prefer in libs else g.sort_values(['n', 'ingest_lib'], ascending=[False, True]).ingest_lib.iloc[0]
    keys = sorted(qlib)
    _st = pd.read_parquet(os.path.join(POOL_DIR, 'train_structs.parquet'), columns=['inchikey14', 'key'])
    ik2key = dict(zip(_st.inchikey14, _st.key))
    order = [keys[i] for i in np.random.RandomState(seed).permutation(len(keys))]
    keys, seen = [], set()
    for k in order:
        mk = ik2key.get(k, k)
        if mk not in seen:
            seen.add(mk); keys.append(k)
        if len(keys) >= n:
            break
    key_of = {k: ik2key.get(k, k) for k in keys}
    twins = _st[_st.key.isin(seen)]
    # (structure, library) pairs to remove: the held structure and its tautomer twins, query library only
    lib_of_key = {key_of[k]: qlib[k] for k in keys}
    drop_pairs = set()
    for ik, mk in zip(twins.inchikey14, twins.key):
        drop_pairs.add((ik, lib_of_key[mk]))
    for k in keys:
        drop_pairs.add((k, qlib[k]))
    drop_tag = pa.array(sorted(f'{a}|{b}' for a, b in drop_pairs))
    hold = pa.array(keys)
    os.makedirs(out, exist_ok=True)
    pf, writer, parts = pq.ParquetFile(src), None, []
    n_drop = 0
    for rg in range(pf.num_row_groups):
        t = pf.read_row_group(rg)
        tag = pc.binary_join_element_wise(pc.cast(t['inchikey14'], pa.string()),
                                          pc.cast(t['ingest_lib'], pa.string()), '|')
        drop = pc.is_in(tag, value_set=drop_tag)
        n_drop += pc.sum(drop.cast('int64')).as_py() or 0
        writer = writer or pq.ParquetWriter(os.path.join(out, 'train.parquet'), t.schema)
        writer.write_table(t.filter(pc.invert(drop)))
        q = t.filter(pc.and_(pc.and_(drop, pc.is_in(t['inchikey14'], value_set=hold)),
                             pc.is_in(t['adduct'], value_set=pa.array(TEST_ADDUCTS))))
        if q.num_rows:
            parts.append(q)
    writer.close()
    q = pa.concat_tables(parts).to_pandas()
    q = q[q.base_peak_intensity.isna() | (q.base_peak_intensity >= 1000)]
    q = q.sample(frac=1.0, random_state=seed).sort_values('inchikey14', kind='stable')
    q = q.groupby('inchikey14', group_keys=False).head(max_spec).reset_index(drop=True)
    q['molecule_id'] = ['v_' + hashlib.md5(k.encode()).hexdigest()[:8] for k in q.inchikey14]
    q['spectrum_id'] = [f'vs_{i:06d}' for i in range(len(q))]
    test_cols = ['molecule_id', 'spectrum_id', 'ms2_mzs', 'ms2_normalized_intensities', 'base_peak_intensity', 'adduct',
                 'ionization_mode', 'instrument_type', 'precursor_mz', 'collision_energy_ev', 'collision_energy_orig',
                 'collision_energy_orig_units']
    q[test_cols].to_parquet(os.path.join(out, 'test.parquet'), index=False)
    lab = q.groupby('molecule_id').agg(smiles=('normalized_smiles', 'first'), inchikey14=('inchikey14', 'first')).reset_index()
    pd.DataFrame({'molecule_id': lab.molecule_id, 'smiles': 'CCO'}).to_csv(os.path.join(out, 'sample_submission.csv'), index=False)
    os.makedirs(STAGE, exist_ok=True)
    lab.to_csv(os.path.join(STAGE, 'val_labels.csv'), index=False)
    with open(os.path.join(WORK, 'val_drop_keys.txt'), 'w') as _fh:
        _fh.write('\n'.join(sorted(seen)) + '\n')
    log(f'rows shard {shard}/{nshard}: {len(multi)} eligible structures (multi-library {int((nlib[nlib.index.isin(multi)] >= 2).sum())}), held {len(keys)}, query libs '
        f'{pd.Series([qlib[k] for k in keys]).value_counts().to_dict()}, train rows removed {n_drop}')
    return len(lab), len(q)

