"""Aggregate validation provenance audit; never prints competition rows."""
from __future__ import annotations
import json
from pathlib import Path
import pandas as pd
import pyarrow.dataset as ds
import pyarrow.parquet as pq
from production_replay import DEFAULTS, ROOT, H


def main():
    dataset = ds.dataset(ROOT / "data/raw/train.parquet", format="parquet")
    train_meta = dataset.to_table(columns=["ingest_lib", "inchikey14"]).to_pandas()
    source_counts = train_meta.groupby("ingest_lib").inchikey14.agg(spectra="size", structures="nunique")
    test_meta = pq.read_table(ROOT / "data/raw/test.parquet", columns=["molecule_id", "adduct", "instrument_type"]).to_pandas()
    npx = dataset.to_table(columns=["inchikey14", "normalized_smiles"], filter=ds.field("ingest_lib") == "enveda-np-examples")
    npx_keys = set(npx.column(0).to_pylist())
    npx_labels = ROOT / "reports/val/npx_contract/val_labels.csv"
    npx_cache = dict(zip(*pd.read_csv(npx_labels)[["smiles", "metric_key"]].to_numpy().T)) if npx_labels.exists() else {}
    npx_metric = {npx_cache[s] if s in npx_cache else H._taut_key(s) for s in set(npx.column(1).to_pylist())}
    assert None not in npx_metric
    classes, ids, metric_ids = {}, {}, {}
    for name, stage in DEFAULTS.items():
        labels = pd.read_csv(stage / "val_labels.csv")
        identities = set(labels.inchikey14)
        ids[name] = identities
        cache_path = stage.parent / "tautomer_keys.json"
        cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
        metric_ids[name] = {cache[s] if s in cache else H._taut_key(s) for s in labels.smiles}
        assert None not in metric_ids[name]
        rows = dataset.to_table(columns=["ingest_lib", "instrument_type", "inchikey14"],
                                filter=ds.field("inchikey14").isin(list(identities))).to_pandas()
        cfg = json.loads((stage / "meta.json").read_text())["cfg"]
        classes[name] = dict(molecules=len(labels), distinct_structures=len(identities),
            organizer_npx_overlap=len(identities & npx_keys),
            organizer_npx_metric_overlap=len(metric_ids[name] & npx_metric),
            training_sources=rows.groupby("ingest_lib").inchikey14.nunique().to_dict(),
            structures_with_timstof=int(rows[rows.instrument_type.fillna("").str.contains("timstof", case=False)].inchikey14.nunique()),
            upstream_settings={k: cfg.get(k) for k in ("VAL_SET", "VAL_LIB", "PC_JOIN_N", "PC_POP_LAM", "FP_BANK", "RANKER", "FUSE_N", "USE_ENG")})
    pairs = {f"{a}/{b}": len(ids[a] & ids[b]) for a, b in (("lib", "nospec"), ("lib", "dbdrop"), ("nospec", "dbdrop"))}
    out = dict(train_rows=pq.ParquetFile(ROOT / "data/raw/train.parquet").metadata.num_rows,
               train_structures=int(train_meta.inchikey14.nunique()), train_sources=source_counts.to_dict("index"),
               visible_test=dict(spectra=len(test_meta), molecules=int(test_meta.molecule_id.nunique()),
                   adducts=test_meta.adduct.value_counts().to_dict(), instruments=test_meta.instrument_type.value_counts().to_dict(),
                   role="placeholder smoke input, not hidden evaluation population"),
               organizer_npx_structures=len(npx_keys), classes=classes, pairwise_overlap=pairs,
               pairwise_metric_overlap={f"{a}/{b}": len(metric_ids[a] & metric_ids[b])
                   for a, b in (("lib", "nospec"), ("lib", "dbdrop"), ("nospec", "dbdrop"))},
               finding="fold0_np is catalogue-listed fold-safe HOLD structures, not organizer NPX; source counts describe available train spectra, not necessarily selected queries")
    path = ROOT / "reports/val/validation_contract_gm.json"
    path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
