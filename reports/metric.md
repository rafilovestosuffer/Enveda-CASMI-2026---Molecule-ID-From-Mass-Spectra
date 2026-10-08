# Metric: MRR@25 + InChIKey14

Local harness: `src/metric.py`, scored with `python scripts/score_mrr.py`.  
RDKit pin: competition **2026.03.3** = PyPI `rdkit==2026.3.3` (confirmed present on pip; that is the wheel we install).

Kaggle did not publish the metric *source* in this checkout. The implementation follows the published evaluation description: tautomer-canonicalize with RDKit, then match on the InChIKey **connectivity** block. If an official metric script appears, replace `src/metric.py` rather than growing a second dialect.

## Match definition

1. Parse a SMILES string with RDKit `MolFromSmiles`.
2. Canonicalize tautomers (`rdMolStandardize.TautomerEnumerator.Canonicalize`).
3. Compute the InChIKey (`MolToInchiKey`).
4. Keep the first **14 characters** (`InChIKey14`). That block is connectivity only.
5. **Stereo is ignored** (it lives in later InChIKey layers). Residual tautomer differences after canonicalization are also ignored by construction.
6. Invalid SMILES do not match.

A predicted structure is a **hit** iff its InChIKey14 equals the label’s InChIKey14.

## MRR@25

For each spectrum \(i\) with a ranked list \(p_{i,1},\ldots,p_{i,k}\) where \(k\le 25\):

\[
\mathrm{RR}_i = \begin{cases}
1/r_i & \text{if a hit exists at the first hit rank } r_i \le 25 \\
0 & \text{otherwise}
\end{cases}
\]

\[
\mathrm{MRR@25} = \frac{1}{N}\sum_{i=1}^{N} \mathrm{RR}_i
\]

Implications for ranking:

- The true structure at **rank 1** scores 1.0; at rank 2 scores 0.5; at rank 25 scores 0.04; absent from the 25-list scores 0.
- A 25-list with the answer at rank 20 is almost worthless. **Put high-confidence library hits first**, then de novo fill.
- Duplicate InChIKey14s in one list are skipped so they do not consume extra ranks.

## Submission CSV

Official Evaluation page (not a downloaded sample; sample_submission is still 403):

```
molecule_id,smiles
```

- One row per `molecule_id` (aggregate spectra). Every id exactly once.
- Up to **25** SMILES, **best first**, semicolon-separated in one cell. Fewer than 25 is allowed.
- Rejected if those columns are missing, the file is empty, either column has nulls, an id repeats, or a cell has more than 25 guesses.
- If `sample_submission.csv` exists, `src/io_utils.py` copies **that file’s column names** and id order.
- Train/test **headers** from the Data page are in `reports/dataset_schema.md` (unverified until download). Discovery still only binds names that are actually present.

## Local vs official

| item | local harness | official |
| --- | --- | --- |
| RDKit | `2026.3.3` from PyPI | `2026.03.3` (same release spelling) |
| Tautomer path | RDKit `TautomerEnumerator.Canonicalize` | described as RDKit tautomer canonicalization; exact call **TODO-to-verify** if they publish code |
| InChIKey14 | first 14 chars | connectivity match |

Do not log competition spectra while scoring.
