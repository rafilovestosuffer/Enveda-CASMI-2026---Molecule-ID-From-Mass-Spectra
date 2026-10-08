"""Write a tiny CASMI-like parquet fixture. Public lab chemicals only — not competition molecules."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from rdkit import Chem
from rdkit.Chem.inchi import MolToInchiKey

HERE = Path(__file__).resolve().parent

# Distinct precursor m/z so nearest-neighbor cannot confuse neighbors inside 0.5 Da.
# Structures are common teaching-lab molecules, not copied from the contest.
RECORDS = [
    ("syn_ethanol", "CCO", 47.049141, "[M+H]+", "C2H6O"),
    ("syn_acetone", "CC(=O)C", 59.049141, "[M+H]+", "C3H6O"),
    ("syn_acetic", "CC(=O)O", 61.028405, "[M+H]+", "C2H4O2"),
    ("syn_glycine", "C(C(=O)O)N", 76.039304, "[M+H]+", "C2H5NO2"),
    ("syn_benzene", "c1ccccc1", 79.054227, "[M+H]+", "C6H6"),
    ("syn_pyridine", "c1ccncc1", 80.049475, "[M+H]+", "C5H5N"),
    ("syn_glucose", "C(C1C(C(C(C(O1)O)O)O)O)O", 181.070665, "[M+H]+", "C6H12O6"),
    ("syn_caffeine", "CN1C=NC2=C1C(=O)N(C(=O)N2C)C", 195.087652, "[M+H]+", "C8H10N4O2"),
]


def _keys(smiles: str) -> tuple[str, str]:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(smiles)
    key = MolToInchiKey(mol)
    return key, key[:14]


def build(out_dir: Path | None = None) -> Path:
    out_dir = out_dir or HERE
    out_dir.mkdir(parents=True, exist_ok=True)
    train_rows: list[dict] = []
    test_rows: list[dict] = []
    label_rows: list[dict] = []
    spec_i = 0
    for mol_id, smiles, mz, adduct, formula in RECORDS:
        inchikey, ik14 = _keys(smiles)
        label_rows.append({"molecule_id": mol_id, "smiles": smiles})
        for energy in ([20], [40]):
            spec_i += 1
            spectrum_id = f"spec_{spec_i:04d}"
            peaks_mz = [mz * 0.4, mz * 0.6, mz * 0.85]
            peaks_int = [0.2, 0.5, 1.0]
            train_rows.append(
                {
                    "molecule_id": mol_id,
                    "spectrum_id": spectrum_id,
                    "ms2_mzs": peaks_mz,
                    "ms2_normalized_intensities": peaks_int,
                    "base_peak_intensity": 5000.0,
                    "adduct": adduct,
                    "ionization_mode": "positive",
                    "instrument_type": "timsTOF",
                    "precursor_mz": mz,
                    "collision_energy_ev": energy,
                    "collision_energy_orig": str(energy[0]),
                    "collision_energy_orig_units": "eV",
                    "normalized_smiles": smiles,
                    "inchikey": inchikey,
                    "inchikey14": ik14,
                    "molecular_formula": formula,
                    "ingest_lib": "synthetic_fixture",
                    "adduct_orig": adduct,
                    "precursor_error_ppm": 0.0,
                    "num_peaks": len(peaks_mz),
                }
            )
        # Held-out spectra of the same molecules (in-library retrieval target).
        spec_i += 1
        test_rows.append(
            {
                "molecule_id": mol_id,
                "spectrum_id": f"query_{spec_i:04d}",
                "ms2_mzs": [mz * 0.4, mz * 0.85],
                "ms2_normalized_intensities": [0.3, 1.0],
                "base_peak_intensity": 4200.0,
                "adduct": adduct,
                "ionization_mode": "positive",
                "instrument_type": "timsTOF",
                "precursor_mz": mz,
                "collision_energy_ev": [20, 40],
                "collision_energy_orig": "20 40",
                "collision_energy_orig_units": "eV",
            }
        )
        spec_i += 1
        test_rows.append(
            {
                "molecule_id": mol_id,
                "spectrum_id": f"query_{spec_i:04d}",
                "ms2_mzs": [mz * 0.6, mz * 0.85],
                "ms2_normalized_intensities": [0.4, 1.0],
                "base_peak_intensity": 3900.0,
                "adduct": adduct,
                "ionization_mode": "positive",
                "instrument_type": "timsTOF",
                "precursor_mz": mz + 0.0002,
                "collision_energy_ev": [40],
                "collision_energy_orig": "40",
                "collision_energy_orig_units": "eV",
            }
        )

    train = pd.DataFrame(train_rows)
    test = pd.DataFrame(test_rows)
    labels = pd.DataFrame(label_rows)
    sample = pd.DataFrame(
        {
            "molecule_id": labels["molecule_id"],
            "smiles": [";".join(["C"] * 25)] * len(labels),
        }
    )
    train.to_parquet(out_dir / "train.parquet", index=False)
    test.to_parquet(out_dir / "test.parquet", index=False)
    labels.to_csv(out_dir / "labels.csv", index=False)
    sample.to_csv(out_dir / "sample_submission.csv", index=False)
    return out_dir


if __name__ == "__main__":
    build()
    print(f"wrote parquet fixtures under {HERE}")
