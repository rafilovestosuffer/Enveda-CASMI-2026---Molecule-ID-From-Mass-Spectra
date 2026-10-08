"""H01: CHNOPS + F/Cl/Br formulas from precursor m/z + adduct.

Masses are IUPAC monoisotopic values. Neutral mass is recovered as
`mz - adduct_delta` for the |z|=1 adducts on the Enveda Data page.
Enumeration is bounded and local (no web). Candidates must fall inside
the ppm window. Rank by |ppm| plus a small CHO < CHNO/Cl < +S/Br < +P
offset, after RDBE / SENIOR / N-rule / ratio gates.

Public GNPS OOF (leave-InChIKey14-out): the largest miss bucket was
halogenated true formulas that CHNOPS-only parse dropped. Iodine / B /
metals stay out of the enum (too rare for the 20-minute loop).

Synthetic tests must use invented public-chemistry m/z values, never
competition parquet.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math
import re
from typing import Mapping

from rdkit import Chem
from rdkit.Chem.rdMolDescriptors import CalcMolFormula

# IUPAC-ish monoisotopic masses used in MS (electron for ion deltas).
ELEMENT_MASS = {
    "C": 12.0,
    "H": 1.00782503224,
    "N": 14.00307400443,
    "O": 15.99491461957,
    "P": 30.97376199842,
    "S": 31.9720711744,
    "F": 18.99840316273,
    "Na": 22.9897692820,
    "K": 38.9637064864,
    "Cl": 34.968852682,  # 35Cl
    "Br": 78.9183376,  # 79Br
}
ELECTRON_MASS = 0.000548579909065
PROTON_MASS = ELEMENT_MASS["H"] - ELECTRON_MASS
H2O_MASS = ELEMENT_MASS["H"] * 2 + ELEMENT_MASS["O"]
NH3_MASS = ELEMENT_MASS["N"] + ELEMENT_MASS["H"] * 3
FORMIC_MASS = ELEMENT_MASS["C"] + ELEMENT_MASS["H"] * 2 + ELEMENT_MASS["O"] * 2
NA_PLUS = ELEMENT_MASS["Na"] - ELECTRON_MASS
K_PLUS = ELEMENT_MASS["K"] - ELECTRON_MASS
CL_MINUS = ELEMENT_MASS["Cl"] + ELECTRON_MASS

# mz = neutral + delta  (|charge| = 1)
ADDUCT_DELTA: dict[str, float] = {
    "[M+H]+": PROTON_MASS,
    "[M-H]-": -PROTON_MASS,
    "[M+NH4]+": NH3_MASS + PROTON_MASS,
    "[M+Na]+": NA_PLUS,
    "[M+K]+": K_PLUS,
    "[M-H2O+H]+": PROTON_MASS - H2O_MASS,
    "[M-2H2O+H]+": PROTON_MASS - 2 * H2O_MASS,
    "[M-H2O-H]-": -PROTON_MASS - H2O_MASS,
    "[M+CH2O2-H]-": FORMIC_MASS - PROTON_MASS,
    "[M+Cl]-": CL_MINUS,
}

_ADDUCT_ALIASES = {
    "M+H": "[M+H]+",
    "[M+H]": "[M+H]+",
    "M+H+": "[M+H]+",
    "[M+H]+": "[M+H]+",
    "M-H": "[M-H]-",
    "[M-H]": "[M-H]-",
    "M-H-": "[M-H]-",
    "[M-H]-": "[M-H]-",
    "M+NH4": "[M+NH4]+",
    "[M+NH4]": "[M+NH4]+",
    "[M+NH4]+": "[M+NH4]+",
    "M+NA": "[M+Na]+",
    "[M+NA]": "[M+Na]+",
    "[M+NA]+": "[M+Na]+",
    "[M+Na]+": "[M+Na]+",
    "M+K": "[M+K]+",
    "[M+K]": "[M+K]+",
    "[M+K]+": "[M+K]+",
    "M-H2O+H": "[M-H2O+H]+",
    "[M-H2O+H]": "[M-H2O+H]+",
    "[M-H2O+H]+": "[M-H2O+H]+",
    "[M+H-H2O]+": "[M-H2O+H]+",
    "M-2H2O+H": "[M-2H2O+H]+",
    "[M-2H2O+H]": "[M-2H2O+H]+",
    "[M-2H2O+H]+": "[M-2H2O+H]+",
    "[M+H-2H2O]+": "[M-2H2O+H]+",
    "M-H2O-H": "[M-H2O-H]-",
    "[M-H2O-H]": "[M-H2O-H]-",
    "[M-H2O-H]-": "[M-H2O-H]-",
    "M+CH2O2-H": "[M+CH2O2-H]-",
    "[M+CH2O2-H]": "[M+CH2O2-H]-",
    "[M+CH2O2-H]-": "[M+CH2O2-H]-",
    "[M+FA-H]-": "[M+CH2O2-H]-",
    "M+CL": "[M+Cl]-",
    "[M+CL]": "[M+Cl]-",
    "[M+CL]-": "[M+Cl]-",
    "[M+Cl]-": "[M+Cl]-",
}

# Bounded CHNOPS + F/Cl/Br. Per-query C/H/halogen caps also shrink with mass.
HILL_ELEMENTS = ("C", "H", "Br", "Cl", "F", "N", "O", "P", "S")
DEFAULT_BOUNDS: dict[str, tuple[int, int]] = {
    "C": (1, 40),
    "H": (0, 80),
    "N": (0, 8),
    "O": (0, 16),
    "P": (0, 2),
    "S": (0, 3),
    "F": (0, 6),
    "Cl": (0, 4),
    "Br": (0, 2),
}

DEFAULT_PPM = 10.0
DEFAULT_MAX_RESULTS = 15
_FORMULA_TOKEN = re.compile(r"([A-Z][a-z]?)(\d*)")
_EMPTY_FORMULA = {"", "nan", "none", "n/a", "na", "null"}


@dataclass(frozen=True, slots=True)
class FormulaHit:
    formula: str
    exact_mass: float
    ppm_error: float
    rdbe: float
    senior_ok: bool
    n_rule_ok: bool
    heuristic_penalty: int
    counts: dict[str, int]


def normalize_adduct(adduct: str | None) -> str | None:
    if adduct is None:
        return None
    text = str(adduct).strip()
    if not text:
        return None
    key = text.upper().replace(" ", "")
    key = key.replace("++", "+")
    mapped = _ADDUCT_ALIASES.get(key) or _ADDUCT_ALIASES.get(text)
    if mapped:
        return mapped
    # Already canonical?
    if text in ADDUCT_DELTA:
        return text
    compact = text.replace(" ", "")
    if compact in ADDUCT_DELTA:
        return compact
    return None


def adduct_mass_delta(adduct: str | None) -> float | None:
    canon = normalize_adduct(adduct)
    if canon is None:
        return None
    return ADDUCT_DELTA.get(canon)


def precursor_to_neutral(mz: float, adduct: str | None) -> float | None:
    delta = adduct_mass_delta(adduct)
    if delta is None:
        return None
    if mz is None or not math.isfinite(float(mz)):
        return None
    return float(mz) - float(delta)


def formula_mass(counts: Mapping[str, int]) -> float:
    mass = 0.0
    for el, n in counts.items():
        if not n:
            continue
        if el not in ELEMENT_MASS:
            raise KeyError(f"unsupported element {el}")
        mass += ELEMENT_MASS[el] * int(n)
    return mass


def format_formula(counts: Mapping[str, int]) -> str:
    parts: list[str] = []
    for el in HILL_ELEMENTS:
        n = int(counts.get(el) or 0)
        if n <= 0:
            continue
        parts.append(el if n == 1 else f"{el}{n}")
    return "".join(parts)


def parse_formula(formula: str | None) -> dict[str, int] | None:
    if formula is None:
        return None
    text = str(formula).strip().replace(" ", "")
    if not text or text.lower() in _EMPTY_FORMULA:
        return None
    counts: dict[str, int] = {el: 0 for el in HILL_ELEMENTS}
    pos = 0
    for match in _FORMULA_TOKEN.finditer(text):
        if match.start() != pos:
            return None
        el, num = match.group(1), match.group(2)
        if el not in counts:
            return None
        counts[el] += int(num) if num else 1
        pos = match.end()
    if pos != len(text):
        return None
    return counts


def canonical_formula(formula: str | None) -> str | None:
    counts = parse_formula(formula)
    if counts is None:
        return None
    text = format_formula(counts)
    return text or None


def rdbe(counts: Mapping[str, int]) -> float:
    c = int(counts.get("C") or 0)
    h = int(counts.get("H") or 0)
    n = int(counts.get("N") or 0)
    p = int(counts.get("P") or 0)
    x = (
        int(counts.get("F") or 0)
        + int(counts.get("Cl") or 0)
        + int(counts.get("Br") or 0)
    )
    return 1.0 + c - ((h + x) / 2.0) + (n / 2.0) + (p / 2.0)


def senior_ok(counts: Mapping[str, int]) -> bool:
    c = int(counts.get("C") or 0)
    h = int(counts.get("H") or 0)
    n = int(counts.get("N") or 0)
    o = int(counts.get("O") or 0)
    p = int(counts.get("P") or 0)
    s = int(counts.get("S") or 0)
    f = int(counts.get("F") or 0)
    cl = int(counts.get("Cl") or 0)
    br = int(counts.get("Br") or 0)
    n_atoms = c + h + n + o + p + s + f + cl + br
    if n_atoms <= 0:
        return False
    valence = 4 * c + h + 3 * n + 2 * o + 3 * p + 2 * s + f + cl + br
    if valence % 2 != 0:
        return False
    if valence < 2 * (n_atoms - 1):
        return False
    return True


def nitrogen_rule_ok(counts: Mapping[str, int]) -> bool:
    """Neutral-molecule nitrogen rule on the nominal (integer) mass."""
    nominal = (
        12 * int(counts.get("C") or 0)
        + 1 * int(counts.get("H") or 0)
        + 14 * int(counts.get("N") or 0)
        + 16 * int(counts.get("O") or 0)
        + 31 * int(counts.get("P") or 0)
        + 32 * int(counts.get("S") or 0)
        + 19 * int(counts.get("F") or 0)
        + 35 * int(counts.get("Cl") or 0)
        + 79 * int(counts.get("Br") or 0)
    )
    n = int(counts.get("N") or 0)
    return (nominal % 2) == (n % 2)


def hetero_class(counts: Mapping[str, int]) -> int:
    """CHO < CHNO/F/Cl < +S/Br < +P. Halogens are never class 0 (protects CHO)."""
    if int(counts.get("P") or 0) > 0:
        return 3
    if int(counts.get("S") or 0) > 0 or int(counts.get("Br") or 0) > 0:
        return 2
    if (
        int(counts.get("N") or 0) > 0
        or int(counts.get("Cl") or 0) > 0
        or int(counts.get("F") or 0) > 0
    ):
        return 1
    return 0


def golden_ratios_ok(counts: Mapping[str, int]) -> bool:
    """Kind & Fiehn-style element-ratio cuts (lite), plus halogen/C."""
    c = int(counts.get("C") or 0)
    if c < 1:
        return False
    h = int(counts.get("H") or 0)
    n = int(counts.get("N") or 0)
    o = int(counts.get("O") or 0)
    p = int(counts.get("P") or 0)
    s = int(counts.get("S") or 0)
    f = int(counts.get("F") or 0)
    cl = int(counts.get("Cl") or 0)
    br = int(counts.get("Br") or 0)
    hc = h / c
    if hc > 3.2:
        return False
    if c >= 3 and hc < 0.2:
        return False
    if n / c > 1.3:
        return False
    if o / c > 1.5:
        return False
    if p / c > 0.3:
        return False
    if s / c > 0.8:
        return False
    if f / c > 1.5:
        return False
    if cl / c > 0.8:
        return False
    if br / c > 0.8:
        return False
    return True


def heuristic_penalty(counts: Mapping[str, int]) -> int:
    dbe = rdbe(counts)
    pen = hetero_class(counts)
    if dbe < 0:
        pen += 4
    elif abs(dbe - round(dbe)) > 1e-9:
        pen += 2
    if not senior_ok(counts):
        pen += 3
    if not nitrogen_rule_ok(counts):
        pen += 1
    if not golden_ratios_ok(counts):
        pen += 4
    return pen


def is_plausible(counts: Mapping[str, int]) -> bool:
    """RDBE / SENIOR / N-rule / element-ratio gate used before ranking.

    CHNOPS+halogen enumerations are dense; without this gate a closer-mass
    phosphorus formula can outrank a true CHO/CHNO metabolite.
    """
    if int(counts.get("C") or 0) < 1:
        return False
    if rdbe(counts) < 0:
        return False
    if not senior_ok(counts):
        return False
    if not nitrogen_rule_ok(counts):
        return False
    if not golden_ratios_ok(counts):
        return False
    return True


def formula_from_smiles(smiles: str | None) -> str | None:
    if smiles is None:
        return None
    text = str(smiles).strip()
    if not text:
        return None
    mol = Chem.MolFromSmiles(text)
    if mol is None:
        return None
    try:
        raw = CalcMolFormula(mol)
    except Exception:
        return None
    return canonical_formula(raw)


def _bounds_for_mass(
    target: float, bounds: Mapping[str, tuple[int, int]]
) -> dict[str, tuple[int, int]]:
    out = {k: (int(v[0]), int(v[1])) for k, v in (bounds or DEFAULT_BOUNDS).items()}
    for el, lim in DEFAULT_BOUNDS.items():
        if el not in out:
            out[el] = (int(lim[0]), int(lim[1]))
    cap_c = min(out["C"][1], max(0, int((target + 2.0) / ELEMENT_MASS["C"]) + 1))
    cap_h = min(out["H"][1], max(0, int((target + 2.0) / ELEMENT_MASS["H"]) + 2))
    cap_n = min(out["N"][1], max(0, int((target + 2.0) / ELEMENT_MASS["N"]) + 1))
    cap_o = min(out["O"][1], max(0, int((target + 2.0) / ELEMENT_MASS["O"]) + 1))
    cap_f = min(out["F"][1], max(0, int((target + 2.0) / ELEMENT_MASS["F"])))
    cap_cl = min(out["Cl"][1], max(0, int((target + 2.0) / ELEMENT_MASS["Cl"])))
    cap_br = min(out["Br"][1], max(0, int((target + 2.0) / ELEMENT_MASS["Br"])))
    out["C"] = (out["C"][0], cap_c)
    out["H"] = (out["H"][0], cap_h)
    out["N"] = (out["N"][0], cap_n)
    out["O"] = (out["O"][0], cap_o)
    out["F"] = (out["F"][0], cap_f)
    out["Cl"] = (out["Cl"][0], cap_cl)
    out["Br"] = (out["Br"][0], cap_br)
    return out


def enumerate_chnops(
    neutral_mass: float,
    ppm: float = DEFAULT_PPM,
    bounds: Mapping[str, tuple[int, int]] | None = None,
) -> list[FormulaHit]:
    if neutral_mass is None or not math.isfinite(float(neutral_mass)) or float(neutral_mass) <= 0:
        return []
    target = float(neutral_mass)
    tol_ppm = float(ppm) if ppm is not None else DEFAULT_PPM
    tol = max(target * tol_ppm * 1e-6, 1e-7)
    lim = _bounds_for_mass(target, bounds or DEFAULT_BOUNDS)
    c_lo, c_hi = lim["C"]
    h_lo, h_hi = lim["H"]
    n_lo, n_hi = lim["N"]
    o_lo, o_hi = lim["O"]
    p_lo, p_hi = lim["P"]
    s_lo, s_hi = lim["S"]
    f_lo, f_hi = lim["F"]
    cl_lo, cl_hi = lim["Cl"]
    br_lo, br_hi = lim["Br"]
    c_mass, h_mass = ELEMENT_MASS["C"], ELEMENT_MASS["H"]
    n_mass, o_mass = ELEMENT_MASS["N"], ELEMENT_MASS["O"]
    p_mass, s_mass = ELEMENT_MASS["P"], ELEMENT_MASS["S"]
    f_mass, cl_mass = ELEMENT_MASS["F"], ELEMENT_MASS["Cl"]
    br_mass = ELEMENT_MASS["Br"]
    hits: list[FormulaHit] = []
    for c in range(c_lo, c_hi + 1):
        mass_c = c * c_mass
        if mass_c > target + tol:
            break
        n_hi_here = min(n_hi, int((target + tol - mass_c) / n_mass) if n_mass else n_hi)
        for n in range(n_lo, n_hi_here + 1):
            mass_n = mass_c + n * n_mass
            if mass_n > target + tol:
                break
            o_hi_here = min(o_hi, int((target + tol - mass_n) / o_mass) if o_mass else o_hi)
            for o in range(o_lo, o_hi_here + 1):
                mass_o = mass_n + o * o_mass
                if mass_o > target + tol:
                    break
                p_hi_here = min(p_hi, int((target + tol - mass_o) / p_mass) if p_mass else p_hi)
                for p in range(p_lo, p_hi_here + 1):
                    mass_p = mass_o + p * p_mass
                    if mass_p > target + tol:
                        break
                    s_hi_here = min(s_hi, int((target + tol - mass_p) / s_mass) if s_mass else s_hi)
                    for s in range(s_lo, s_hi_here + 1):
                        mass_s = mass_p + s * s_mass
                        if mass_s > target + tol:
                            break
                        cl_hi_here = min(
                            cl_hi,
                            int((target + tol - mass_s) / cl_mass) if cl_mass else cl_hi,
                        )
                        for cl in range(cl_lo, cl_hi_here + 1):
                            mass_cl = mass_s + cl * cl_mass
                            if mass_cl > target + tol:
                                break
                            f_hi_here = min(
                                f_hi,
                                int((target + tol - mass_cl) / f_mass) if f_mass else f_hi,
                            )
                            for f in range(f_lo, f_hi_here + 1):
                                mass_f = mass_cl + f * f_mass
                                if mass_f > target + tol:
                                    break
                                br_hi_here = min(
                                    br_hi,
                                    int((target + tol - mass_f) / br_mass) if br_mass else br_hi,
                                )
                                for br in range(br_lo, br_hi_here + 1):
                                    mass_br = mass_f + br * br_mass
                                    if mass_br > target + tol:
                                        break
                                    remain = target - mass_br
                                    h_from = max(
                                        h_lo, int(math.floor((remain - tol) / h_mass))
                                    )
                                    h_to = min(
                                        h_hi, int(math.ceil((remain + tol) / h_mass))
                                    )
                                    for h in range(h_from, h_to + 1):
                                        exact = mass_br + h * h_mass
                                        if abs(exact - target) > tol:
                                            continue
                                        counts = {
                                            "C": c,
                                            "H": h,
                                            "N": n,
                                            "O": o,
                                            "P": p,
                                            "S": s,
                                            "F": f,
                                            "Cl": cl,
                                            "Br": br,
                                        }
                                        if c + h + n + o + p + s + f + cl + br == 0:
                                            continue
                                        if not is_plausible(counts):
                                            continue
                                        formula = format_formula(counts)
                                        ppm_error = abs(exact - target) / target * 1e6
                                        dbe = rdbe(counts)
                                        hits.append(
                                            FormulaHit(
                                                formula=formula,
                                                exact_mass=exact,
                                                ppm_error=ppm_error,
                                                rdbe=dbe,
                                                senior_ok=senior_ok(counts),
                                                n_rule_ok=nitrogen_rule_ok(counts),
                                                heuristic_penalty=heuristic_penalty(counts),
                                                counts=counts,
                                            )
                                        )
    # Mass error first, with a small CHO<CHNO/Cl<S/Br<P offset so a 0.05 ppm
    # CHNOP cannot bury a 2 ppm true metabolite formula.
    hits.sort(
        key=lambda h: (
            h.ppm_error + 2.0 * hetero_class(h.counts),
            h.ppm_error,
            h.formula,
        )
    )
    return hits


def rank_formulas(hits: list[FormulaHit], max_results: int = DEFAULT_MAX_RESULTS) -> list[FormulaHit]:
    return list(hits[: max(0, int(max_results))])


@lru_cache(maxsize=4096)
def _formulas_cached(
    mz_r: float, adduct: str, ppm_r: float, max_results: int
) -> tuple[FormulaHit, ...]:
    neutral = precursor_to_neutral(mz_r, adduct)
    if neutral is None:
        return ()
    hits = enumerate_chnops(neutral, ppm=ppm_r)
    return tuple(rank_formulas(hits, max_results=max_results))


def formulas_from_precursor(
    mz: float,
    adduct: str | None,
    ppm: float = DEFAULT_PPM,
    max_results: int = DEFAULT_MAX_RESULTS,
) -> list[FormulaHit]:
    """Enumerate and rank plausible CHNOPS+F/Cl/Br formulas for a precursor ion."""
    canon = normalize_adduct(adduct)
    if canon is None:
        return []
    try:
        mz_f = float(mz)
    except (TypeError, ValueError):
        return []
    if not math.isfinite(mz_f) or mz_f <= 0:
        return []
    mz_r = round(mz_f, 6)
    ppm_r = round(float(ppm), 4)
    return list(_formulas_cached(mz_r, canon, ppm_r, int(max_results)))


def formulas_agree(a: str | None, b: str | None) -> bool:
    ca = canonical_formula(a)
    cb = canonical_formula(b)
    return ca is not None and ca == cb
