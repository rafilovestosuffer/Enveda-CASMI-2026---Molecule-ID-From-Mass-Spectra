# Pick B (child-098 / child-099) input audit under the host's 4 Nov / 11 Nov reproducibility rule — 13 Nov 2026

Read before the final selection (deadline 14 Dec 2026 23:59 UTC). Agent audit; nothing was changed in any kernel.

## Host rulings read today (discussion tab, public pages, 13 Nov ~02:00 Dhaka)

- **753662** (host David Healey): 30 Oct "pre-built datasets are fine ... if free and openly accessible and not trained on
  or built from proprietary data", with an **added clarification 4 Nov: "Intermediates also need to be reproducible. All
  solutions need to be fully provenanced to their data."** About 2 days ago (~11 Nov): **"Intermediate data and models need
  to be reproducible. If we can't reproduce it because parts of the generating code is missing, the solution is open to
  being disqualified. Use others' intermediate data artifacts at your own risk."** About 5 Nov in the same thread: "you may
  load publicly available weights if the code and data that produced those weights is available so the model weights are
  reproducible."
- **757307** (host, ~11 Nov): **"MassSpecGym and MIST models are fine."** (MIST msg-noaug weights, Zenodo 23303289, MIT.)
  Our ICEBERG / GLACIER checkpoints are MassSpecGym-trained, so this also settles them.
- **757309** (host, ~11 Nov): a candidate-search index derived from public PubChem CID-SMILES.gz and CC0 COCONUT, and a
  package derived from the competition training data, are "fine to use".
- Not read in full: 756893 / 758233 (shipped ranker tables without generators).

## Inputs of child-099 (kernel-metadata.json) and what each ships

Official CLI `kaggle datasets metadata` / `kaggle datasets files`, 13 Nov.

| Input | Licence | Generating code shipped or public | Risk |
|---|---|---|---|
| `sanpier/casmi-spectrum-model-v1` (public Saner v1 scorer) | Apache-2.0 | `train.py`, `prepare.py`, `config.json`, `data_audit.json` in the dataset | low |
| `bgunshui/casmi26-scorer-v2-model` (blend slot 2) | unknown | `config_used.json` + `training_result.json`; the training kernel `bgunshui/casmi26-scorer-train-public` is no longer readable (5 Nov, D-2026-11-06-03). The recipe is the Saner kit `train.py` + that config, and **we re-trained it ourselves** (expA191, `rafiurrahman01/enveda-exp191-real2`, competition train only) | medium (closable by swapping in our own retrain) |
| `takumuhata/casmi26-extlib` (ExtLib overlay, 200,724 refs) | CC0 | **nothing**: no description, no README, no code file; no builder kernel on the author's profile | **high** |
| `samartalwar/casmi-2026-spectral-library-massbankharmonized` (ExtLib overlay, 124,160 refs) | CC BY-NC-SA 4.0 | description names MassBank-data on GitHub; no build script in the dataset | medium |
| `dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets` | CC BY-NC-SA 4.0 | README / MANIFEST / ATTRIBUTION; ms-pred runner code; links ahmedberatozer's inference notebook | medium |
| `dmitriigluzdov/casmi26-fold-safe-fpnet` | other | README, MANIFEST, SPLIT_AUDIT, MODEL_INPUTS; training code is the ahmedberatozer FPNet code (covered 17 Oct) | low-medium |
| `dmitriigluzdov/casmi26-natural-product-knowledge-table` | other | method JSONs, TECHNICAL_NOTES; no build script seen | medium |
| `dmitriigluzdov/casmi26-natural-product-panel-benchmark` | other | method JSONs; no build script seen | medium |
| `dmitriigluzdov/casmi26-pubchem-popularity-prior` | other | method JSONs; PubChem FTP counts ruled allowed (750461); no build script seen | medium |

The author's GitHub repo `Gluzdov-Dmitrii/Enveda-CASMI-2026` holds only README and figures (GitHub API, 13 Nov), no code.

## Reading

- The ExtLib overlay is what lifted child-096 0.481 to child-098 0.487, and its larger library (takumuhata) has no
  generating code at all. Under the 11 Nov wording this is the most exposed part of Pick B.
- The same exposure applies to every team in the 0.487 public block (alexchilton / guhongbin copies use the same
  ExtLib and the same bgunshui / popwenman weights). If the host enforces the rule on medal-zone teams, a compliant pick
  at a near-frontier score gains rank; if not, nothing changes. Pick A (child-078b-c, 0.471) was chosen as the
  independent pick; it has not been re-audited against the 4 Nov intermediate clause.

## Remediation path (not started; needs a decision before it uses GPU)

1. **Own ExtLib.** Rebuild a GNPS + MassBank + MoNA public MS/MS library with our own published code (CPU Kaggle kernel
   with internet), apply the same filters (`is_casmi_subset` drop, no enveda timsTOF rows), and re-run expA196's lab
   (HOLD-180 false fires <= 6/1,200, NP precision, NPX dbdrop) on it. Same TAU 0.80 / K 4 / LIB_TAU 0.90, no retuning.
2. **Own slot-2 scorer.** Swap `bgunshui/casmi26-scorer-v2-model` for our expA191 retrain of the same recipe.
3. child-100 = child-099 with 1 + 2, runtime check, one public calibration submit. Pick rule: whichever of child-099 /
   child-100 is chosen as Pick B, keep one pick whose every input has public generating code.

## Provenance hunt for takumuhata/casmi26-extlib (13 Nov, afternoon) — source still unknown

Metadata only (local `tmp/extlib/th/ext_meta.parquet` + `ext_mass.parquet`); no spectra compared.
- 196,207 of 200,724 rows are `LC-ESI-Orbitrap` positive; adducts [M+H]+ 103k, [M+NH4]+ 44k, [M+Na]+ 25k, [M+H-H2O]+ 22k.
- That block: **142,891 distinct InChIKey14 at 1.3 spectra each**; precursor m/z vs theoretical: median +0.03 ppm,
  IQR -1.3 to +1.3 ppm, 5-95 % -3.9 to +3.9 ppm -> measured values (or jittered), not a theoretical-m/z export.
- **Not** GNPS / MassBank / MultiMS2 (sergiomalv source C, 421,671 spectra incl. GNPS MSNLIB-POSITIVE): 1.2 % of takumu rows
  match on (key, adduct, m/z to 3 dp); the matches are the small non-Orbitrap MassBank-style block (QFT, ESI-Orbitrap 67-73 %).
- **Not** MSnLib (Zenodo 11163380): 2.2 % (NIH NP) / 15 % (MCE drug) key overlap; MSnLib has far fewer compounds.
- A 143k-compound measured Orbitrap positive library matches no open library checked. Open question for the host: whether
  this dataset is admissible. Asking in the discussion is Rafi's step (public post).
