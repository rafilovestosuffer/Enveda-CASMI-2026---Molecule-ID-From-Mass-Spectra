"""Prepare one organizer-NPX cohort for all three masks, without changing frozen CV.

Outputs contain training identities/labels and stay under ignored reports/val.
Only aggregate audit information is printed. This does NOT claim to purge model
training exposure, build candidate pools or run the ranking pipeline.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys

import pandas as pd
import pyarrow.dataset as ds

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
from npx_harness import _taut_key


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=ROOT / "reports/val/npx_contract")
    args = ap.parse_args()
    markers = [ROOT / "splits/FROZEN", ROOT / "splits/cv_v1.json"]
    before = {p.name: sha(p) for p in markers}
    dataset = ds.dataset(ROOT / "data/raw/train.parquet", format="parquet")
    query = dataset.to_table(columns=["inchikey14", "normalized_smiles", "adduct", "instrument_type"],
                             filter=ds.field("ingest_lib") == "enveda-np-examples").to_pandas()
    split_path = ROOT / "external/ds_foldsafe/split.parquet"
    split = pd.read_parquet(split_path)
    assert set(query.inchikey14) <= set(split.loc[split.fold == "np", "inchikey14"]), "NPX not fully withheld"
    keys = {s: _taut_key(s) for s in query.normalized_smiles.unique()}
    assert all(keys.values()), "Metric canonicalization failure"
    query["metric_key"] = query.normalized_smiles.map(keys)
    mapping = {k: f"npx_{i:04d}" for i, k in enumerate(sorted(query.metric_key.unique()))}
    query["molecule_id"] = query.metric_key.map(mapping)
    query["np_source_row"] = range(len(query))  # ordinal within the filtered NP source, not a hidden-test ID
    # Keep every source spectrum. All masks must reuse this exact query manifest.
    manifest = query[["np_source_row", "molecule_id", "inchikey14", "metric_key", "adduct", "instrument_type"]]
    labels = query.drop_duplicates("metric_key")[["molecule_id", "normalized_smiles", "inchikey14", "metric_key"]]
    labels = labels.rename(columns={"normalized_smiles": "smiles"})
    args.out.mkdir(parents=True, exist_ok=True)
    manifest_path, label_path = args.out / "query_manifest.parquet", args.out / "val_labels.csv"
    manifest.to_parquet(manifest_path, index=False)
    labels.to_csv(label_path, index=False)
    result = dict(population="organizer enveda-np-examples", spectra=len(query),
        stored_structures=int(query.inchikey14.nunique()), metric_structures=len(labels),
        instruments=query.instrument_type.value_counts().to_dict(), np_fpnet_withheld=True,
        manifest_sha256=sha(manifest_path), labels_sha256=sha(label_path), fpnet_split_sha256=sha(split_path),
        frozen_hashes=before, masks_reuse_identical_queries=["lib", "nospec", "dbdrop"],
        remaining_requirements=["Purge references/pools by metric identity, including aliases",
            "Run production-matched candidate generation and scoring",
            "Audit engine-2, ranker and forward-model training exposure independently",
            "No end-to-end MRR has been measured on this new manifest"])
    assert {p.name: sha(p) for p in markers} == before
    (args.out / "audit.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
