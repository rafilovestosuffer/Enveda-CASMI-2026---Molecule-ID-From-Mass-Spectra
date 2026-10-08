# Decision log

Human-gated agent loop for a medal-eligible Featured contest. Gold is a rank target, not a promise.

## Pick: Enveda CASMI 2026

- **Why this contest:** only open Featured competition in the plan window that awards Points and Medals, has ~12 weeks (entry/merger 7 Dec 2026, final 14 Dec 2026 23:59 UTC), and is not a late-entry simulation.
- **Task fit:** LC-MS/MS → ranked SMILES (known + novel). Metric MRR@25 / InChIKey14.
- **Known mismatch:** agents help most on small-data, minutes-per-run image/tabular with a thick writeup corpus. Enveda is cheminformatics, a novel modality, and a thin Kaggle writeup corpus because it just opened. Mitigation is the division of labor: **human owns the idea and the freeze; agent owns implementation throughput.**
- **Kill switch:** if one useful iteration cannot finish in ~30 minutes (or the 9h notebook cannot cover test), stop scaling.

## Explicit non-picks

| contest | why not |
| --- | --- |
| **ARC-AGI-2 / ARC-AGI-3** | Medals, Nov 2. Agent-tractable in spirit, AGI-hard, no internet at inference. Worst gold odds. |
| **Kaggriculture** | Medals, simulation, final 30 Sep. Late-entry trap. |
| **Biohub cell tracking** | Medals, entry 22 Sep / final 29 Sep. Too late + 3D pipeline. |
| **RSNA Knee** | Medals, final 22 Oct, pretrained OK. Poor lightweight-loop fit (~570 GB). Not a backup. |
| **Playground / InClass / REACT datathons** | No competition-track gold. Playground S6 stacks are harness inspiration only (those pages do not award Points or Medals). |
| **Unattended gold-zone submit loops** | BirdCLEF+ 2026 “pure Claude Code” run was removed. Compliance warning. |

## Operating model (copied from the only well-documented Featured agent-gold pattern in the 2025–2026 review)

- Human: ideas, CV freeze, submits, error analysis.
- Agent: code, EXP children, OOF, kernel packaging, prepare-submit text.
- Never: auto-submit, competition data in LLM APIs. Live LB: Enveda slug only after 17 Sep 2026 auth (`reports/leaderboard_policy.md`); DATATHON still forbidden.
- Optional Playground S6E9/S6E10 is rehearsal of the harness only — do not spend medal time there.

## Scaffold decisions (2026-09-17)

- New repo at `C:\Users\Rafi\Desktop\ENVEDA-CASMI`. Git initialized. **No commit** (not requested).
- `userHasEntered=False`. Agent will not accept rules.
- Data listing works; download is 403. CV freeze is a **synthetic PROPOSED** split until real train exists and Rafi audits.
- RDKit installed as `rdkit==2026.3.3` (PyPI spelling of 2026.03.3).
- First notebook is a library-style placeholder that produces a 25-list **without test labels**. Dummy chemistry is not a score claim.

## Schema + library NN (2026-09-17, same day re-check)

- Entry still **False**; sample_submission single-file download still **403**. Field size from `competitions list`: 248 teams (not a rank).
- Official Data/Evaluation pages (allowed CLI, not leaderboard) name `molecule_id`, `normalized_smiles`, `precursor_mz`, `adduct`, `collision_energy_ev`, and a 25-SMILES submission contract. Logged in `reports/dataset_schema.md` as **unverified until download**.
- Solid path implemented: `LibraryRanker` (fit train / predict 25 SMILES per molecule_id, precursor m/z + adduct). Synthetic parquet fixture only. EXP001 child-001 logs local MRR; no public score.
- Freeze remains synthetic PROPOSED. `splits/FROZEN` still absent. Gate still refuses.

## Formula gate + public GNPS slice (2026-09-17, third re-check)

- Entry still **False**. Field size from `competitions list`: **251** teams (not a rank). No competition download attempted.
- H01: `src/formula.py` CHNOPS enumerator; LibraryRanker re-ranks by formula agreement. Tests use invented glucose/caffeine/chrysin m/z from public chemistry.
- Public library: GNPS `MMV_POSITIVE` (~775 KB, type=GNPS / CC0 default) under `data/external/`. Not competition data. Notebook will attach this as a Kaggle dataset later (`reports/external_data.md`).
- H02 de novo remains **not-yet-run** (`src/denovo.py` stub). No `splits/FROZEN`. No submit.

## MS2 modified cosine (2026-09-17, fourth re-check)

- Entry still **False**. Field size from `competitions list`: **254** teams (not a rank). No competition download. No `splits/FROZEN`. No submit.
- Solid path now scores MS2: `src/spectrum_sim.py` (modified cosine + entropy / intensity-cosine). `LibraryRanker.predict` ranks (formula-agree, spectral sim, precursor delta) when query peaks exist; otherwise precursor+formula.
- Public GNPS `MMV_POSITIVE` is the first real spectral library for these tests (110 spectra). Identity rank-1 on self-queries; shifted analogue recovered via modified cosine. **Untried on competition parquet.**
- Explosive path remains H02 de novo (**not-yet-run**).

## Library scale + m/z index (2026-09-17, fifth re-check)

- Entry still **False**. Field size from `competitions list`: **255** teams (not a rank). No competition download. No `splits/FROZEN`. No submit.
- Public library scaled to **4004** spectra / **22,421,087** parquet bytes (13 native GNPS slices, type=GNPS / CC0 default). Fetch capped by 40 MB total bytes (~88 s); three MGFs truncated. Not ALL_GNPS. Larger dump later is documented in `reports/external_data.md`.
- `src/library_index.py`: precursor m/z Da buckets + adduct buckets. `LibraryRanker` builds the index once, stores peaks once, MS2-ranks a shortlist (default max 256). Identity still rank-1; candidate set << n on a 2500-decoy synthetic. **Untried on Kaggle parquet.**
- CYCLE solid stays library + formula + MS2 **with index**. Explosive H02 de novo remains **not-yet-run**.

## Fingerprint-neighbor fill (2026-09-17, sixth re-check)

- Entry still **False**. Field size from `competitions list`: **256** teams (not a rank). No competition download. No `splits/FROZEN`. No submit.
- Explosive path implemented as CSI:FingerID-lite (`src/fingerprint_rank.py`, `src/denovo.py` is no longer a stub): indexed MS2 neighbors → consensus Morgan/MACCS → Tanimoto fill. Exact library MS2 hits first. Candidates are formula-matched library SMILES + a looser mz window + optional extras (isomer DB assumption; no PubChem).
- Novel-isomer fixture: true SMILES held out of the searchable library, neighbor remains, true recovered as a formula-matched extra. Logged as **expA04**. Untried on competition parquet. No 30B model.

## Fingerprint fill + formula-isomer index (2026-09-17, seventh re-check)

- Entry still **False**. Field size from `competitions list`: **257** teams (not a rank). No competition download. No `splits/FROZEN`. No submit.
- Built a public **formula → isomer** snapshot from ChEBI SDF LITE 3-star (CC BY 4.0; URL in `reports/external_data.md`). Not NIST, not COCONUT, not competition molecules. Local index **24,916** compounds / **12,735** formulas / **775,138** parquet bytes (174.5 s; 50k cap not hit).
- `LibraryRanker` fingerprint fill now looks up that index when H01 predicts a formula. Exact spectral-library MS2 hits still first. Missing parquet does not crash the notebook.
- Novel-recovery fixture: true SMILES **absent from the spectral library**, **present in the structure index**. MRR@25 = **0.367** vs spectral-library-only **0.000**. Same public-chemistry groups as expA04, without injecting extras. Logged as **expA05**.

## Ranking fusion on public GNPS (2026-09-17, eighth re-check)

- Entry still **False**. Field size from `competitions list`: **261** teams (not a rank). No competition download. No `splits/FROZEN`. No submit.
- Leave-InChIKey14-out on the public GNPS slice (**4004** spectra, **1463** compounds). Too many for the loop as full-compound OOF; **stratified 400** queries (polarity × mz quartile, seed 17, one spectrum / compound).
- Local MRR@25 (public-library OOF, **not LB**): lex-fill **0.049** → fusion **0.172**. All 8 weightings tied. Deployed `spectral=1, formula=3, fingerprint=0.5, precursor_delta=0.1`. Identity-in-library rank-1 tests still green. Logged as **expA06**.

## OOF error analysis + halogen formula enum (2026-09-17, ninth re-check)

- Entry still **False**. Field size from `competitions list`: **265** teams (not a rank). No competition download. No `splits/FROZEN`. No submit.
- Child-002 400-query miss mix (`reports/oof_error_analysis.md`): wrong_formula **47.0%** of misses, formula-ok-not-in-index **27.8%**, ppm>10 **13.9%**. **96%** of exclusive wrong-formula misses were non-CHNOPS (Cl/F/Br). Zero exclusive “in index but ranked poorly.” Unrecognized adduct was only `[M+2H]` (1.5% of 400).
- One fix: H01 enumerates **F/Cl/Br** (bounded) and the local ChEBI 3-star SDF was **re-parsed, not re-fetched**. Isomer index **24,916 → 27,461** compounds. Same 400-query MRR@25 **0.172 → 0.241**. Keep as **expA07 / child-003**. Identity-in-library tests still green.

## All-star ChEBI lite isomer index (2026-09-17, tenth re-check)

- Entry still **False**. Field size from `competitions list`: **268** teams (not a rank). No competition download. No `splits/FROZEN`. No submit.
- One fix: expand the structure index with ChEBI **all-star lite** (`chebi_lite.sdf.gz`, CC BY 4.0). Parse **time-capped** at 240 s (44,041 parents / 34,135 unique). Unioned with child-003 3-star so the prefix cap could not drop 3-star coverage. Index **27,461 → 39,958** compounds / **15,007 → 20,654** formulas / **1,250,370** parquet bytes. Halogen enum and fusion weights unchanged.
- Same 400-query MRR@25 **0.241 → 0.263**. Formula-OK not-in-index **17.2% → 11.0%** of 400. Keep as **expA08 / child-004**. Child-003 halogen parquet backed up at `formula_isomers.parquet.child003_bak`.

## Pause (2026-09-17 ~04:50 UTC+6)

- **Pause, not abandon.** Goal still OPEN. Do not mark Cursor Goal complete. Gold not won. See `HANDOFF.md`.
- Rafi said he **joined** (human claim). CLI `userHasEntered` **not re-checked**; last on-disk list snapshot still **False**. Join agent wrote only `reports/join_session.md` (no Kaggle jobs, no download, no LB, no freeze).
- **LB authorization (this slug only):** official CLI `kaggle competitions leaderboard` allowed for `enveda-CASMI26-molecule-id-mass-spectra` after 17 Sep user auth. Calibration / gold-cutoff math, not ranking-chase. DATATHON still forbidden. No HTML scrape. Command **not run** at pause. Policy: `reports/leaderboard_policy.md`. Wrapper: `python scripts/kaggle_ops.py leaderboard`.
- **Keep:** child-004 / expA08 public-GNPS OOF MRR@25 **0.263**. Index 39,958 compounds / 20,654 formulas.
- **Do not submit** the fixture `submissions/submission.csv`. No `splits/FROZEN`. `data/raw` empty.

## Open human gates

1. Confirm `userHasEntered` via `kaggle competitions list -s CASMI -v` (claim vs last CLI False). Accept rules in the browser if still False (`JOIN.md`). Do not auto-join.
2. After download: `python scripts/inspect_schema.py`, then `python scripts/freeze_cv.py` on **real** train. Audit `reports/cv_freeze.md`, then `python scripts/freeze_cv.py --confirm`.
3. First real submit is Rafi-only after `submit_gate.py` passes. Do not submit the synthetic CSV.
