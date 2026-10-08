# Prior art (MS/MS → structure)

Floor for this contest is **library search**. Gold-level movement is **novel-molecule** elucidation plus putting the true structure at **rank 1** (MRR@25 punishes burying the hit). Domain transfer from tabular DATATHON work is near zero.

Do **not** invent CASMI 2024 or 2025 winners. The CASMI series was paused after earlier events (CASMI 2022 was the last widely cited challenge year; Enveda CASMI 2026 is a revival, not a continuation of a 2024/2025 leaderboard).

Licenses and **offline 9h feasibility** are flagged **TODO-to-verify** wherever we have not actually packaged the tool as a Kaggle dataset.

## 1. Formula first: SIRIUS + ZODIAC

**SIRIUS** infers molecular formulas from isotope patterns (MS1) and fragmentation trees (MS/MS). **ZODIAC** re-ranks those formula candidates with a dataset-wide Gibbs sampler over shared fragments/losses.

- Dührkop K, Fleischauer M, Ludwig M, et al. SIRIUS 4: a rapid tool for turning tandem mass spectra into metabolite structure information. *Nat Methods*. 2019;16:299–302.
- Ludwig M, et al. Database-independent molecular formula annotation using Gibbs sampling through ZODIAC. *Nat Mach Intell*. 2020.
- SIRIUS 6 methods docs: formula annotation (SIRIUS + ZODIAC) is the first stage of the official workflow ([docs](https://v6.docs.sirius-ms.io/methods-background/)).

**What fails:** a **wrong formula poisons everything downstream**. CSI:FingerID database search and MSNovelist de novo generation both condition on formula / formula-derived fingerprints. Rank-1 MRR cannot recover from an impossible elemental composition. Treat formula as a gated stage, not a silent preprocessing detail.

**Offline 9h:** SIRIUS can run locally; CSI:FingerID historically used a web service. **TODO-to-verify** whether SIRIUS 6 + fingerprint models can run fully offline inside a 9h internet-off notebook with weights attached as datasets, including license of the binaries.

## 2. Fingerprint then DB: CSI:FingerID / COSMIC

**CSI:FingerID** predicts a molecular fingerprint from the fragmentation tree and ranks structures in a DB. Stereo is out of scope (matches this contest’s InChIKey14 connectivity match).

- Dührkop K, Shen H, Meusel M, Rousu J, Böcker S. Searching molecular structure databases with tandem mass spectra using CSI:FingerID. *PNAS*. 2015;112(41):12580–12585. doi:10.1073/pnas.1509788112

**COSMIC** assigns a confidence score to those identifications so high-throughput hits can be filtered (FDR-like use).

- Hoffmann MA, Nothias L-F, Ludwig M, et al. High-confidence structural annotation of metabolites absent from spectral libraries. *Nat Biotechnol*. 2022;40:411–421.

SIRIUS 6 still describes the COSMIC workflow as fingerprint → structure DB → confidence.

## 3. De novo SMILES: MSNovelist, MassFormer, Spec2Mol

**MSNovelist** (in SIRIUS 6): CSI:FingerID fingerprint + SIRIUS formula → LSTM SMILES decoder, then re-rank generated candidates with CSI:FingerID. It is **not** a replacement for DB search; it is for compounds missing from the library.

- Stravs MA, Dührkop K, Böcker S, Zamboni N. MSNovelist: de novo structure generation from mass spectra. *Nat Methods*. 2022. doi:10.1038/s41592-022-01486-3
- Code: https://github.com/meowcat/MSNovelist — **TODO-to-verify** license + whether the decoder + weights fit in 9h offline.

**MassFormer** predicts spectra *from* structures (graph transformer; useful for re-ranking a candidate list, not for generating SMILES from scratch).

- Young A, Röst H, Wang B. Tandem mass spectrum prediction for small molecules using graph transformers. *Nat Mach Intell*. 2024. doi:10.1038/s42256-024-00816-8
- Code: https://github.com/Roestlab/massformer — **TODO-to-verify** license / GPU budget / internet-off packaging.

**Spec2Mol** is an end-to-end spectrum → de novo molecule model (CNN/GRU autoencoder family).

- Litsa EE, Chenthamarakshan V, Das P, Kavraki LE. An end-to-end deep learning framework for translating mass spectra to de-novo molecules. *Commun Chem*. 2023. doi:10.1038/s42004-023-00932-3
- Code: https://github.com/KavrakiLab/Spec2Mol — **TODO-to-verify** license / 9h feasibility.

Recent reviews warn that naive splits leak structures and that honest de novo top-k exact-match rates on leakage-controlled sets (e.g. MassSpecGym) are still low. Formula-conditioned generation beats unconstrained SMILES dumps.

- Kholmanskikh DY, et al. De Novo Structure Prediction from Tandem Mass Spectra: Algorithms, Benchmarks, and Limitations. *Molecules*. 2026;31(5):769. doi:10.3390/molecules31050769

## 4. Rank library hits first, then de novo fill

Because MRR@25 is a reciprocal rank:

1. Retrieve spectral-library and structure-DB candidates (GNPS / MassBank / CSI:FingerID).
2. Place high-confidence hits at the **top** of the 25-list.
3. Fill remaining slots with de novo SMILES that respect the **formula** gate.
4. Do not bury a library hit behind 20 generated strings.

This is hypothesis **H02** (`docs/Idea_Research/H02_library_then_denovo.md`). Formula-first is **H01**.

## 5. External spectral DBs and licenses

Only use data that is freely public and equally accessible to every team.

| source | license notes | offline 9h |
| --- | --- | --- |
| **GNPS** community contributions | default **CC0** for spectra contributed directly to GNPS | attach a snapshot as a dataset; **TODO-to-verify** which libraries we actually need |
| **GNPS third-party imports** (e.g. MassBank mirrors) | **do not assume CC0**; verify each library | same |
| **MassBank** | record-level `LICENSE` field; contributors encouraged to use **CC BY**; allowed set includes CC0 / CC BY / CC BY-SA / NC variants. Official dumps on Zenodo are often **CC BY 4.0** | attach a dump; respect NC/SA if those records are included |
| **NIST** | typically **not** freely public / not equally accessible | **do not use** unless the official equal-access bar is clearly met (**TODO-to-verify**, default is no) |

GNPS docs: https://ccms-ucsd.github.io/GNPSDocumentation/downloadlibraries/  
MassBank record format / LICENSE: https://github.com/MassBank/MassBank-web/blob/master/Documentation/MassBankRecordFormat.md

## 6. What we will try vs skip in cycle 1

See `docs/Idea_Research/CYCLE.md`. Solid path = indexed library + formula + MS2 (EXP001 child-001, synthetic until download). Explosive path = CSI:FingerID-lite + ChEBI formula-isomer index (`src/structure_index.py`, expA05). Neither is a gold claim.
