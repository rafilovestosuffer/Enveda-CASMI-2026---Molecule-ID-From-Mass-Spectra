"""Formula → isomer SMILES index from a public structure snapshot.

Internet-off at scoring time: attach `formula_isomers.parquet` as a Kaggle
dataset. Missing files return None / empty — never crash the notebook.

Lookup is by **canonical CHNOPS+F/Cl/Br formula** (RDKit 2026.3.3 / 2026.03.3 via
`legacy.formula.formula_from_smiles`). H01 predicted formulas from precursor
m/z + adduct are the keys. Cap per formula (default 64) so a dense isomer
class cannot explode the 25-list.

This is not a spectral library and not NIST / PubChem scrape.
"""

from __future__ import annotations

import gzip
import shutil
import time
from pathlib import Path
from typing import Iterable, Iterator, Mapping, Sequence

import pandas as pd
from rdkit import Chem, RDLogger
from rdkit.Chem.inchi import MolToInchiKey
from rdkit.Chem.rdMolDescriptors import CalcMolFormula

from legacy.formula import canonical_formula, formula_from_smiles
from src.io_utils import KAGGLE_INPUT, ROOT
from src.metric import smiles_to_inchikey14

RDLogger.DisableLog("rdApp.*")

DEFAULT_MAX_PER_FORMULA = 64
DEFAULT_INDEX_NAME = "formula_isomers.parquet"
TABLE_COLUMNS = ("formula", "smiles")
INDEX_FILENAMES = frozenset(
    {
        "formula_isomers.parquet",
        "formula_isomers.pq",
        "formula_isomers.csv",
    }
)
_INDEX_SUFFIXES = {".parquet", ".pq", ".csv"}


class StructureIndex:
    """formula string → unique SMILES (InChIKey14-deduped, capped)."""

    __slots__ = ("by_formula",)

    def __init__(self, by_formula: Mapping[str, Sequence[str]] | None = None) -> None:
        self.by_formula: dict[str, tuple[str, ...]] = {}
        if by_formula:
            for form, smiles in by_formula.items():
                key = canonical_formula(form) or str(form).strip()
                if not key:
                    continue
                kept = [str(s).strip() for s in smiles if s and str(s).strip()]
                if kept:
                    self.by_formula[key] = tuple(kept)

    def __len__(self) -> int:
        return int(sum(len(v) for v in self.by_formula.values()))

    def __bool__(self) -> bool:
        return bool(self.by_formula)

    @property
    def n_compounds(self) -> int:
        return len(self)

    @property
    def n_formulas(self) -> int:
        return len(self.by_formula)

    def lookup(self, formula: str | None) -> list[str]:
        if not formula:
            return []
        key = canonical_formula(formula) or str(formula).strip()
        if not key:
            return []
        return list(self.by_formula.get(key, ()))

    def smiles_for_formulas(self, formulas: Iterable[str] | None) -> list[str]:
        """Union of unique SMILES for the predicted formula set. Empty set → []."""
        if not formulas:
            return []
        out: list[str] = []
        seen: set[str] = set()
        for raw in formulas:
            for smi in self.lookup(raw):
                key = smiles_to_inchikey14(smi) or f"raw::{smi}"
                if key in seen:
                    continue
                seen.add(key)
                out.append(smi)
        return out


def parent_mol(mol: Chem.Mol | None) -> Chem.Mol | None:
    """Largest fragment with at least one heavy atom."""
    if mol is None:
        return None
    try:
        frags = Chem.GetMolFrags(mol, asMols=True)
    except Exception:
        frags = (mol,)
    if not frags:
        return None
    best = max(frags, key=lambda m: int(m.GetNumHeavyAtoms()))
    if int(best.GetNumHeavyAtoms()) < 1:
        return None
    return best


def parent_smiles(mol: Chem.Mol | None) -> str | None:
    """Largest organic fragment, RDKit canonical SMILES. Skip empty mols."""
    best = parent_mol(mol)
    if best is None:
        return None
    try:
        text = Chem.MolToSmiles(best)
    except Exception:
        return None
    text = str(text).strip() if text else ""
    return text or None


def formula_from_mol(mol: Chem.Mol | None) -> str | None:
    if mol is None:
        return None
    try:
        raw = CalcMolFormula(mol)
    except Exception:
        return None
    return canonical_formula(raw)


def inchikey14_from_mol(mol: Chem.Mol | None) -> str | None:
    """Connectivity InChIKey14 from a mol (no tautomer enumerator — bulk-index speed)."""
    if mol is None:
        return None
    try:
        key = MolToInchiKey(mol)
    except Exception:
        return None
    if not key or len(key) < 14:
        return None
    return key[:14]


def _fast_inchikey14(smiles: str) -> str:
    mol = Chem.MolFromSmiles(smiles)
    return inchikey14_from_mol(mol) or f"raw::{smiles}"


def _unique_capped(
    rows: Iterable[tuple],
    *,
    max_per_formula: int = DEFAULT_MAX_PER_FORMULA,
) -> dict[str, list[str]]:
    cap = max(0, int(max_per_formula))
    grouped: dict[str, list[str]] = {}
    seen_by_form: dict[str, set[str]] = {}
    for row in rows:
        if not row:
            continue
        if len(row) >= 3:
            form, smi, ikey = row[0], row[1], row[2]
        else:
            form, smi, ikey = row[0], row[1], None
        formula = canonical_formula(form) or str(form).strip()
        text = str(smi).strip() if smi else ""
        if not formula or not text:
            continue
        key = (str(ikey).strip() if ikey else "") or _fast_inchikey14(text)
        seen = seen_by_form.setdefault(formula, set())
        if key in seen:
            continue
        bucket = grouped.setdefault(formula, [])
        if cap and len(bucket) >= cap:
            continue
        seen.add(key)
        bucket.append(text)
    return grouped


def build_structure_index(
    smiles: Sequence[str] | None,
    *,
    max_per_formula: int = DEFAULT_MAX_PER_FORMULA,
) -> StructureIndex:
    """Parse SMILES → CHNOPS+F/Cl/Br formula → unique isomer lists."""
    pairs: list[tuple[str, str]] = []
    for raw in smiles or ():
        mol = Chem.MolFromSmiles(str(raw).strip()) if raw is not None else None
        parent = parent_smiles(mol)
        if not parent:
            continue
        form = formula_from_smiles(parent)
        if not form:
            continue
        pairs.append((form, parent))
    return StructureIndex(_unique_capped(pairs, max_per_formula=max_per_formula))


def structure_index_from_rows(
    rows: Iterable[tuple[str, str]],
    *,
    max_per_formula: int = DEFAULT_MAX_PER_FORMULA,
) -> StructureIndex:
    """(formula, smiles) pairs without re-deriving formula (tests / caps)."""
    return StructureIndex(_unique_capped(rows, max_per_formula=max_per_formula))


def sdf_path_for_rdkit(path: Path) -> Path:
    """Decompress ``.sdf.gz`` next to the archive. RDKit needs a real SDF path.

    Uncompressed SDF is gitignored. Reuse if newer than the gzip. Do not parse
    the gzip stream (Windows + RDKit hangs / file-lock).
    """
    name = path.name.lower()
    if not name.endswith(".gz"):
        return path
    out = path.with_name(path.name[:-3])
    try:
        if out.is_file() and out.stat().st_size > 0:
            if out.stat().st_mtime >= path.stat().st_mtime:
                return out
    except OSError:
        pass
    tmp = Path(str(out) + ".part")
    with gzip.open(path, "rb") as src, tmp.open("wb") as dest:
        shutil.copyfileobj(src, dest, length=1024 * 1024)
    tmp.replace(out)
    return out


def iter_sdf_records(
    path: Path,
    *,
    max_compounds: int = 0,
    time_budget_sec: float | None = None,
    t0: float | None = None,
) -> Iterator[tuple[str, str, str]]:
    """Yield (formula, smiles, inchikey14) from an SDF / SDF.GZ. Invalid skipped."""
    started = time.monotonic() if t0 is None else float(t0)
    budget = float(time_budget_sec) if time_budget_sec else 0.0
    n = 0
    sdf_path = sdf_path_for_rdkit(path)
    suppl = Chem.ForwardSDMolSupplier(
        str(sdf_path), sanitize=False, removeHs=False, strictParsing=False
    )
    try:
        for mol in suppl:
            if budget and (time.monotonic() - started) >= budget:
                break
            if max_compounds and n >= int(max_compounds):
                break
            if mol is None:
                continue
            try:
                n_atoms = int(mol.GetNumAtoms())
            except Exception:
                continue
            if n_atoms < 1 or n_atoms > 200:
                continue
            try:
                Chem.SanitizeMol(mol)
            except Exception:
                continue
            frag = parent_mol(mol)
            if frag is None:
                continue
            form = formula_from_mol(frag)
            if not form:
                continue
            try:
                smi = str(Chem.MolToSmiles(frag) or "").strip()
            except Exception:
                smi = ""
            if not smi:
                continue
            ikey = inchikey14_from_mol(frag) or f"raw::{smi}"
            n += 1
            yield form, smi, ikey
    finally:
        close = getattr(suppl, "close", None)
        if callable(close):
            try:
                close()
            except Exception:
                pass


def iter_sdf_parent_smiles(
    path: Path,
    *,
    max_compounds: int = 0,
    time_budget_sec: float | None = None,
    t0: float | None = None,
) -> Iterator[str]:
    """Yield parent SMILES from an SDF / SDF.GZ. Invalid mols skipped."""
    for _form, smi, _key in iter_sdf_records(
        path,
        max_compounds=max_compounds,
        time_budget_sec=time_budget_sec,
        t0=t0,
    ):
        yield smi


def structure_index_from_sdf(
    path: Path,
    *,
    max_per_formula: int = DEFAULT_MAX_PER_FORMULA,
    max_compounds: int = 0,
    time_budget_sec: float | None = None,
    t0: float | None = None,
    progress_every: int = 0,
    stats: dict[str, int] | None = None,
) -> StructureIndex:
    records: list[tuple[str, str, str]] = []
    started = float(t0) if t0 is not None else time.monotonic()
    for rec in iter_sdf_records(
        path,
        max_compounds=max_compounds,
        time_budget_sec=time_budget_sec,
        t0=started,
    ):
        records.append(rec)
        if progress_every and len(records) % int(progress_every) == 0:
            print(
                f"parse_progress parents={len(records)} elapsed_sec={time.monotonic() - started:.1f}",
                flush=True,
            )
    if stats is not None:
        stats["n_parsed"] = len(records)
    return StructureIndex(_unique_capped(records, max_per_formula=max_per_formula))


def write_sdf(path: Path, smiles: Sequence[str]) -> int:
    """Tiny SDF writer for tests / fixtures. Returns mols written."""
    path.parent.mkdir(parents=True, exist_ok=True)
    writer = Chem.SDWriter(str(path))
    n = 0
    try:
        for raw in smiles:
            mol = Chem.MolFromSmiles(str(raw).strip()) if raw is not None else None
            if mol is None:
                continue
            writer.write(mol)
            n += 1
    finally:
        writer.close()
    return n


def save_structure_index(index: StructureIndex, path: Path) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [
        {"formula": form, "smiles": smi}
        for form, smiles in sorted(index.by_formula.items())
        for smi in smiles
    ]
    df = pd.DataFrame(rows, columns=list(TABLE_COLUMNS))
    suffix = path.suffix.lower()
    if suffix == ".csv":
        df.to_csv(path, index=False)
    else:
        df.to_parquet(path, index=False)
    return int(len(df))


def load_structure_index(path: Path | None) -> StructureIndex | None:
    """Load parquet/csv. Missing or unreadable → None (notebook-safe)."""
    if path is None:
        return None
    try:
        if not path.is_file():
            return None
    except OSError:
        return None
    try:
        suffix = path.suffix.lower()
        if suffix == ".csv":
            df = pd.read_csv(path)
        else:
            df = pd.read_parquet(path)
    except Exception:
        return None
    if df is None or df.empty:
        return StructureIndex({})
    form_col = next((c for c in df.columns if str(c).lower() == "formula"), None)
    smi_col = next((c for c in df.columns if str(c).lower() == "smiles"), None)
    if form_col is None or smi_col is None:
        return None
    pairs = zip(df[form_col].astype(str).tolist(), df[smi_col].astype(str).tolist())
    return structure_index_from_rows(pairs, max_per_formula=10_000_000)


def _looks_like_index_file(path: Path) -> bool:
    if not path.is_file():
        return False
    name = path.name.lower()
    if name in INDEX_FILENAMES:
        return True
    if path.suffix.lower() not in _INDEX_SUFFIXES:
        return False
    return "formula" in name and "isomer" in name


def find_structure_index_path(root: Path | None = None) -> Path | None:
    """Prefer the live `data/external/formula_isomers.parquet`, then Kaggle input.

    Side folders such as ``chebi_uncapped/`` must not shadow the keep index
    (alphabetical ``rglob`` previously returned the uncapped parquet first).
    """
    root = root or ROOT
    preferred = root / "data" / "external" / "formula_isomers.parquet"
    if preferred.is_file():
        return preferred
    found: list[Path] = []
    seen: set[Path] = set()
    folders: list[Path] = []
    if KAGGLE_INPUT.exists():
        folders.append(KAGGLE_INPUT)
        try:
            folders.extend(sorted(p for p in KAGGLE_INPUT.iterdir() if p.is_dir()))
        except OSError:
            pass
    folders.append(root / "data" / "external")
    for folder in folders:
        if not folder.exists():
            continue
        try:
            paths = [folder] if folder.is_file() else sorted(folder.rglob("*"))
        except OSError:
            continue
        for path in paths:
            if not _looks_like_index_file(path):
                continue
            # Skip side-by-side experiment dumps under data/external/.
            parts_l = {p.lower() for p in path.parts}
            if "chebi_uncapped" in parts_l:
                continue
            try:
                resolved = path.resolve()
            except OSError:
                resolved = path
            if resolved in seen:
                continue
            seen.add(resolved)
            found.append(path)
    if not found:
        return None
    parquet = [p for p in found if p.suffix.lower() in {".parquet", ".pq"}]
    # Prefer shallower paths so nested backups lose to the live file.
    parquet.sort(key=lambda p: (len(p.parts), str(p).lower()))
    return parquet[0] if parquet else found[0]


def load_structure_index_for_notebook(root: Path | None = None) -> StructureIndex | None:
    """Attach-or-local load. Missing index is None, never raises."""
    try:
        path = find_structure_index_path(root)
        return load_structure_index(path)
    except Exception:
        return None
