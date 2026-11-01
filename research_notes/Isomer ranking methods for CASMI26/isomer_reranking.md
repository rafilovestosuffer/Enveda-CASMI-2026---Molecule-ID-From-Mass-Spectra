# Learned re-ranking of same-formula isomer candidates against MS/MS (2024-2026)

Scope: methods that re-order a fixed candidate list (formula- or mass-retrieved from PubChem/COCONUT). Research date 2026-11-01. No kaggle.com page was fetched. Benchmark naming used below: MassSpecGym "retrieval" = mass-window candidates (up to 256 per query); "retrieval_bonus" / "formula track" = candidates filtered to the ground-truth formula (isomers only). For forward simulators, the MassSpecGym "simulation" table's hit-rates are a retrieval readout, and "simulation_bonus" is the same-formula (isomer) readout.

## Q1. Per-method mechanism, reported gain, benchmark/split, isomer-level or not

### Takeaway
On the same-formula (bonus) MassSpecGym track, forward simulators clearly beat spectrum-to-structure embedders: the corrected 2026 numbers are GLACIER 39.47% and ICEBERG 36.18% hit@1, against FLARE 22.66%, MVP 13.96%, JESTR 11.82% and MIST 9.57%. Headline numbers above 60% (GLACIER's abstract 69.7-70.0%, GLMR 64-68%, DreaMS+ChemBERTa 82%) come either from a different candidate protocol or from the SMILES-canonicalization leak, and should not be used as targets.

### Cited Findings

**Official MassSpecGym leaderboard CSVs (GitHub `results/`, fetched 2026-11-01; scale = %)**
- retrieval.csv (mass track), hit@1 / @5 / @20: Random 0.37 / 2.01 / 8.22; DeepSets 1.47 / 6.21 / 19.23; Fingerprint FFN 2.54 / 7.59 / 20.80; DeepSets+Fourier 5.24 / 12.58 / 28.21; MIST 14.64 / 34.87 / 59.15; ESP 10.71 / 24.84 / 42.66; JESTR 15.13 / 36.75 / 60.32 — [MassSpecGym retrieval.csv](https://raw.githubusercontent.com/pluskal-lab/MassSpecGym/main/results/retrieval.csv)
- retrieval_bonus.csv (formula track = same-formula isomers), hit@1 / @5 / @20: Random 3.06 / 11.35 / 27.74; MIST 9.57 / 22.11 / 41.12; ESP 11.05 / 27.42 / 52.20; JESTR 11.85 / 32.95 / 61.46 — [MassSpecGym retrieval_bonus.csv](https://raw.githubusercontent.com/pluskal-lab/MassSpecGym/main/results/retrieval_bonus.csv)
- simulation_bonus.csv (forward models scoring same-formula candidates), hit@1 / @5 / @20: Precursor m/z 2.09 / 8.52 / 22.65; FFN fingerprint 7.62 / 22.70 / 44.12; GNN 3.63 / 13.55 / 33.77; FraGNNet 31.93 / 63.20 / 82.70; MARASON 34.03 / 64.04 / 85.39; ICEBERG (2.0, bioRxiv 2025.05.28.656653) 45.95 / 75.43 / 91.69, cosine 0.58 — [MassSpecGym simulation_bonus.csv](https://raw.githubusercontent.com/pluskal-lab/MassSpecGym/main/results/simulation_bonus.csv)
- simulation.csv (mass-window candidates): FraGNNet hit@1 46.64 / @5 72.56 / @20 83.58 — [MassSpecGym simulation.csv](https://raw.githubusercontent.com/pluskal-lab/MassSpecGym/main/results/simulation.csv)
- The leaderboard CSVs on GitHub have not yet been updated with the corrected v1.5 numbers. ICEBERG still shows 45.95 there, while the 2026 audit reports 36.18. — same CSVs vs [MassSpecGym in the Wild](https://arxiv.org/html/2606.19624)

**Corrected formula-track (bonus) hit@1, MassSpecGym in the Wild (arXiv 2606.19624v2, 29 Oct 2026; authors from MIT, IOCB, CIIRC, Tufts and Enveda Biosciences)**
- GLACIER 39.47%; ICEBERG 36.18% (forward-model retrieval); FLARE 22.66%; MVP 13.96%; Nearest Neighbor (reimplemented) 13.13%; JESTR 11.82%; MIST (no augmentation) 9.57%; MIST 4M-aug 40.31%; Random 3.06% — [MassSpecGym in the Wild](https://arxiv.org/html/2606.19624)
- The same audit shows leak-inflated → corrected results: DreaMS + ChemBERTa alignment 82.41% → 6.70%; Chemformer two-stage retrieval 63.89% → 7.60%; a ChemBERTa SMILES-only classifier 99.66% → 8.20% — [MassSpecGym in the Wild](https://arxiv.org/html/2606.19624)
- MIST with synthetic augmentation (4M GLACIER-simulated spectra): leakage-free Setting 4 (GLACIER trained on train split only, MSG-4M augmentation) gives Tanimoto 0.433 and hit@1 40.31%, against 9.57% without augmentation. Leaky settings give 43.16-47.01% — [MassSpecGym in the Wild](https://arxiv.org/html/2606.19624)

**Forward simulators**
- **ICEBERG 1.0** (Goldman, Li, Coley, Anal. Chem. 96(8), 2024; arXiv 2304.13136): fragment-DAG generator plus intensity predictor. **ICEBERG 2.0/2.1** (Wang et al., bioRxiv 10.1101/2025.05.28.656653) adds collision-energy input from 2.0 on — [ms-pred README](https://github.com/coleygroup/ms-pred)
- **GLACIER** (R.-X. Wang, R. Wang, Coley; arXiv 2606.29161, NeurIPS 2026): treats fragmentation as object detection. It is a single-stage transformer that detects fragment subgraphs, with no candidate-enumeration step. The abstract reports MassSpecGym top-1 retrieval of 70.0% with contrastive finetuning and 69.7% without (previous SOTA 64.0%), NIST'20 top-1 of 52.5% / 38.5% (previous 33.2%), and inference "nearly 8-fold" faster than the authors' two-stage model. The abstract does not give the split or candidate protocol — [arXiv 2606.29161](https://arxiv.org/abs/2606.29161)
- **MARASON** (Wang, Wang, Manjrekar, Coley, ICML 2025, arXiv 2502.17874): ICEBERG generator plus retrieval-augmented intensity prediction, with neural graph matching between fragment DAGs of the query and retrieved reference molecules. NIST20 results: 530,640 HCD spectra and 25,541 structures, random InChIKey split, 50 candidates (the true structure plus 49 isomeric decoys with the highest Tanimoto similarity, so this is isomer-level).
  - Top-1/5/10 on NIST20 random split, positive adducts: MARASON 0.278 / 0.685 / 0.827; ICEBERG with collision energy 0.202 / 0.639 / 0.793; ICEBERG 0.189; MassFormer 0.191; SCARF 0.187; NEIMS-GNN 0.175; 3DMolMS 0.055.
  - Scaffold split: MARASON 0.283 vs ICEBERG 0.206 vs MassFormer 0.178 vs GrAFF-MS 0.142.
  - [M+H]+ only: MARASON 0.331, ICEBERG with collision energy 0.270, MassFormer 0.252, FraGNNet 0.238.
  - MassSpecGym known-formula: MARASON 0.3403 / 0.6404 / 0.8539 (top-1/5/20) vs FraGNNet 0.3193 / 0.6320 / 0.8270.
  - [arXiv 2502.17874v2](https://arxiv.org/html/2502.17874v2)
- **FraGNNet** (Young, Wang, Wishart, Wang, Röst, Greiner; ICML 2024, arXiv 2404.02360): a probabilistic fragment-graph model. MassSpecGym bonus hit@1 is 31.93. The MARASON paper says it supports only [M+H]+ — [MassSpecGym simulation_bonus.csv](https://raw.githubusercontent.com/pluskal-lab/MassSpecGym/main/results/simulation_bonus.csv); [arXiv 2502.17874v2](https://arxiv.org/html/2502.17874v2); [FraGNNet repo](https://github.com/FraGNNet/FraGNNet)
- **SCARF** (NeurIPS 2023, arXiv 2303.06470), **NEIMS** (ACS Cent. Sci. 2019), **MassFormer** (arXiv 2111.04824), **GrAFF-MS** (arXiv 2301.11419) and **3DMolMS** (bioRxiv 10.1101/2023.03.15.532823) all ship as retrainable baselines in ms-pred. Their NIST20 isomer top-1 is 0.055-0.191 (MARASON Table 1 above) — [ms-pred README](https://github.com/coleygroup/ms-pred); [arXiv 2502.17874v2](https://arxiv.org/html/2502.17874v2)
- **FIORA** (Nowatzky et al., Nat. Commun. 2025): a GNN that predicts fragmentation as edge-level events. It also predicts RT (R² 0.70) and CCS (R² 0.93 test, 0.86 CASMI16). The main text reports median cosine, not top-1 (FIORA / CFM-ID 4.4.7 / ICEBERG):
  - Test split: 0.81 / 0.67 / 0.72
  - MSnLib: 0.65 / 0.48 / 0.58
  - CASMI 2016: 0.77 / 0.70 / 0.71
  - CASMI 2022: 0.29 / 0.38 / 0.36. Here FIORA is worse than CFM-ID and ICEBERG.
  - Candidate-ranking results are only in the SI.
  - [PMC11889238](https://pmc.ncbi.nlm.nih.gov/articles/PMC11889238/)
- **CFM-ID 4** (Anal. Chem. 93(34), 2021, DOI 10.1021/acs.analchem.1c01465): ms-pred gives run instructions only and does not retrain it. FIORA used the pretrained v4.4.7 model, described there as trained on METLIN — [ms-pred README](https://github.com/coleygroup/ms-pred); [PMC11889238](https://pmc.ncbi.nlm.nih.gov/articles/PMC11889238/)

**Joint-embedding / contrastive rankers**
- **JESTR** (Kalia, Chen, Krishnan, Hassoun; arXiv 2411.14464, v3 7 Jun 2025): spectra and molecules share one embedding space, and candidates are ranked by cosine. Training with candidate molecules as negatives ("candidate-set regularization") boosts rank@1 by 11.4%. The authors claim it is 31% better than pretrained SIRIUS and 238% better than CFM-ID on MassSpecGym subsets. Leaderboard: 15.13 (mass) and 11.85 (formula) hit@1 — [arXiv 2411.14464](https://arxiv.org/abs/2411.14464); [retrieval_bonus.csv](https://raw.githubusercontent.com/pluskal-lab/MassSpecGym/main/results/retrieval_bonus.csv)
- **MVP** (multi-view contrastive, Anal. Chem. 98(9), PubMed 41292718): rank@1 is 35.99% (mass) and 13.96% (formula) with the consensus-spectrum view, against 26.37% and 11.10% with individual spectra — [search snippet of MVP/FLARE papers](https://pubs.acs.org/ancham/article/98/9/6598/5075615/Learning-from-All-Views-A-Multiview-Contrastive) (snippet only; full text not fetched)
- **FLARE** (bioRxiv 10.64898/2026.01.27.702086, Jan 2026): fine-grained spectrum–molecule alignment. Rank@1 is 43.15% (mass) and 22.66% (formula). It claims +104.14% over MVP on the formula track, which matches MVP's individual-spectrum 11.10%, not the 13.96% consensus figure — [FLARE bioRxiv](https://www.biorxiv.org/content/10.64898/2026.01.27.702086v1.full) (fetch returned 403; numbers from search snippet, and the 22.66% formula figure is independently confirmed by [MassSpecGym in the Wild](https://arxiv.org/html/2606.19624))
- **MIST** (spectrum → fingerprint via formula transformer): 14.64 (mass) and 9.57 (formula) hit@1 on the official leaderboard. A GitHub issue found MIST's mass-track comparison unfair because MIST uses formula information. The 2026 audit shows that ground-truth formulas lift MIST's mass-track hit@1 to 52.84%, against 32.14% with MIST-CF's predicted top-1 formula — [MassSpecGym issue #52](https://github.com/pluskal-lab/MassSpecGym/issues/52); [MassSpecGym in the Wild](https://arxiv.org/html/2606.19624)
- **ESP** (Li, Zhu, Liu, Hassoun; Bioinformatics 2024, btae490; arXiv 2203.13783): learned weighting of MLP and GNN spectrum predictors, trained on formula-grouped candidate sets, so it is isomer-level by construction. Average rank improves 41% over MLP and 30% over GNN. MassSpecGym: 10.71 (mass) and 11.05 (formula) hit@1 — [arXiv 2203.13783](https://arxiv.org/abs/2203.13783); [retrieval_bonus.csv](https://raw.githubusercontent.com/pluskal-lab/MassSpecGym/main/results/retrieval_bonus.csv)
- **DreaMS** (Bushuiev et al., Nat. Biotechnol., 23 May 2025): a transformer pretrained self-supervised on GeMS, millions of unannotated GNPS spectra. Fine-tuned for spectral similarity, fingerprints, properties and fluorine detection. Weights are on Zenodo (records/10997887) — [DreaMS docs](https://dreams-docs.readthedocs.io/); [DreaMS GitHub](https://github.com/pluskal-lab/DreaMS)
- **CSU-MS2** (Anal. Chem., DOI 10.1021/acs.analchem.5c01594): a contrastive cross-modal spectrum–structure model from Central South University. I could not retrieve its methods or numbers — [Nature Index record](https://www.nature.com/nature-index/article/10.1021/acs.analchem.5c01594)

**Generate-then-rerank**
- **GLMR** (arXiv 2511.06259, "Breaking the Modality Barrier"; an AAAI proceedings PDF is listed at ojs.aaai.org): a contrastive model pre-retrieves candidates, a generative model produces a molecule conditioned on the spectrum and those candidates, and candidates are re-ranked by similarity to the generated molecule. Reported MassSpecGym R@1 / MRR: weight track 64.172 / 67.817; formula track 68.478 / 72.472. JESTR on the same table is 17.617 (weight) and 11.772 (formula). Trained only on the MassSpecGym train set; NIST20-derived MassRET-20k is used only as a zero-shot test — [arXiv 2511.06259v1](https://arxiv.org/html/2511.06259v1)
- **MADGEN** (arXiv 2501.01950, ICLR 2025): contrastive scaffold retrieval (scaffold ranking), then scaffold-conditioned generation. It is de novo rather than a fixed-list reranker — [arXiv 2501.01950](https://arxiv.org/pdf/2501.01950)

### Inferences
- GLMR's 64-68% R@1 is almost certainly inflated by the SMILES-canonicalization leak. The 2026 audit lists a "Chemformer two-stage retrieval" result of 63.89% that drops to 7.60% once corrected, and GLMR is a generative two-stage reranker built on SMILES similarity. The audit's row name and figure do not exactly match GLMR's 64.172/68.478, so the mapping is my inference.
- GLACIER's abstract 69.7-70.0% "MassSpecGym top-1" (prior SOTA 64.0%) is not on the same protocol as the leaderboard bonus track. On the audited, data-safe formula track, GLACIER is 39.47%. The 70% is probably a 50-decoy Tanimoto-isomer protocol like MARASON's NIST setup, but this is unverified.
- ICEBERG's leaderboard 45.95 vs corrected 36.18 is consistent with GitHub issue #71 (collision energy imputed using knowledge of the true answer). In the audit, collision energy is imputed from the query spectrum by grid search over NCE 0-150% in 5% steps, picking the best entropy-similarity match. — [issue #71](https://github.com/pluskal-lab/MassSpecGym/issues/71); [MassSpecGym in the Wild](https://arxiv.org/html/2606.19624)
- For isomer-level gains, the decisive axis is fragment-level forward modelling: GLACIER and ICEBERG at about 36-39% vs embedders at 12-23% on formula-filtered candidates. Synthetic augmentation of an embedder with leak-free simulated spectra (MIST 9.57 → 40.31) closes most of that gap.

### Gaps
- No public CASMI 2016/2017/2022 isomer-level top-1 results for GLACIER, MARASON, ICEBERG 2.x, FLARE, MVP or JESTR were found. FIORA's CASMI ranking is only in its SI, which was not read.
- NPLIB1/CANOPUS results: ms-pred has dropped NPLIB1 from main (legacy `iceberg_1.0` branch), and I found no 2025-2026 NPLIB1 isomer tables — [ms-pred README](https://github.com/coleygroup/ms-pred)
- The full corrected v1.5 leaderboard (hit@5/@20 for GLACIER/ICEBERG, mass track for all methods) was not in the fetched parts of the audit.
- GEMS: no paper found under that name.
- DreaMS's own MassSpecGym retrieval number (a properly fine-tuned retrieval head, not the third-party ChemBERTa alignment) was not found.
- CSU-MS2 numbers not retrieved.

## Q2. Weights, licence, training data (NIST flag), training code

### Takeaway
GLACIER and ICEBERG 2.1 have downloadable MassSpecGym-trained checkpoints, with MIT code and no stated weight licence. These are the only top-tier isomer rankers with non-NIST weights. MARASON's MassSpecGym results depend on collision-energy pseudo-labels from a NIST-pretrained model. FIORA's default weights, ICEBERG NIST'23 weights, and very likely 3DMolMS and MassFormer default weights are NIST-trained.

### Cited Findings
- ms-pred (MIT code) releases Dropbox checkpoints for ICEBERG 2.1 `msg_all`, ICEBERG 2.1 `msg_simulation`, and GLACIER, all trained on MassSpecGym. The README calls them "open-source" but states no weight licence.
  - ICEBERG 2.1 NIST'23 weights go only to people with proof of an NIST licence. **NIST — disqualifying.**
  - The page gives no weights for MARASON, SCARF or the baselines (NEIMS, MassFormer, 3DMolMS, GrAFF-MS), only training scripts.
  - ICEBERG 2.1 and GLACIER were added on 7/7/2026.
  - [ms-pred README](https://github.com/coleygroup/ms-pred)
- The MassSpecGym README (update 10/27/2025) links ICEBERG MassSpecGym-compatible weights and the ms-pred code — [MassSpecGym README](https://github.com/pluskal-lab/MassSpecGym)
- MassSpecGym v1.5 ships a "data-safe model zoo": MIST, MIST-CF, ICEBERG, GLACIER, DreaMS. Leakage-free GLACIER is trained only on MassSpecGym train pairs. v1.5 also adds decoder-pretraining sets that exclude test analogs (Tanimoto ≥ 0.7) — [MassSpecGym in the Wild](https://arxiv.org/html/2606.19624)
- MARASON: in the NIST experiments, the NIST training split is the retrieval database at inference. For MassSpecGym, the model is retrained on MassSpecGym with collision energies pseudo-labelled by a NIST-pretrained model. **NIST-derived — flag.** — [arXiv 2502.17874v2](https://arxiv.org/html/2502.17874v2)
- FIORA (MIT, github.com/BAMeScience/fiora, Zenodo 10.5281/zenodo.14651773):
  - The default model is trained on NIST'17 merged with MS-DIAL: 74,401 spectra, 10,692 compounds. **NIST — disqualifying.**
  - **FIORA-OS** is trained on 80% of MSnLib v1.0 (177,390 spectra, 15,967 compounds), and its weights are on GitHub. This is non-NIST.
  - [PMC11889238](https://pmc.ncbi.nlm.nih.gov/articles/PMC11889238/)
- 3DMolMS (v1.4.0) is licensed CC BY-NC-SA 4.0 ("free for academic use"). `pred_msms` downloads checkpoints automatically. The README does not name the training libraries — [3DMolMS repo](https://github.com/JosieHong/3DMolMS)
- DreaMS: MIT code. Weights are on Zenodo, and pretraining is on GeMS (GNPS experimental spectra), so it is non-NIST — [GitHub API: pluskal-lab/DreaMS licence MIT](https://github.com/pluskal-lab/DreaMS); [DreaMS docs](https://dreams-docs.readthedocs.io/)
- Licences from the GitHub API on 2026-11-01:
  - MIT: MIST (samgoldman97/mist), JESTR (HassounLab/JESTR1), ESP (HassounLab/ESP), MassSpecGym.
  - BSD-2-Clause: MassFormer (adamoyoung/MassFormer), FraGNNet (FraGNNet/FraGNNet).
  - No licence file: MVP (HassounLab/MVP).
  - No repo found under the guessed names: FLARE, GLMR, CSU-MS2.
  - [GitHub repos as linked](https://github.com/HassounLab/JESTR1)
- GLMR is trained only on the MassSpecGym train set. The page states no code or weights — [arXiv 2511.06259v1](https://arxiv.org/html/2511.06259v1)
- CFM-ID 4.4.7 pretrained model (used as a baseline in FIORA) is described as METLIN-trained — [PMC11889238](https://pmc.ncbi.nlm.nih.gov/articles/PMC11889238/)

### Inferences
- The clean, high-performance options for an internet-off, NIST-free reranker are: GLACIER (MassSpecGym checkpoint), ICEBERG 2.1 `msg_*` checkpoints, FIORA-OS (MSnLib), DreaMS (GeMS), and the MassSpecGym v1.5 data-safe MIST and MIST-CF. JESTR, ESP and MVP have MIT or no licence and would need retraining on MassSpecGym.
- MassFormer, NEIMS, SCARF and 3DMolMS default checkpoints in their papers were NIST20-based (from training knowledge, not verified here). Treat them as NIST-tainted unless retrained.
- Weight licences for the ms-pred Dropbox checkpoints are unstated. Assume the repo's MIT only if the authors confirm it.

### Gaps
- Exact training libraries for the 3DMolMS released checkpoints (likely NIST20 + Agilent + MoNA, but not verified).
- Whether FraGNNet or MassFormer have public non-NIST weights.
- Whether MARASON has a public MassSpecGym checkpoint, and whether its CE pseudo-labelling can be redone with a non-NIST model.

## Q3. Negative mode, [M+Na]+, timsTOF/QTOF, natural-product evidence

### Takeaway
Adduct and instrument coverage is narrow. FraGNNet is [M+H]+ only. FIORA covers [M+H]+/[M-H]- (FIORA-OS also [M]+/[M]-) but not [M+Na]+. 3DMolMS is the only checked simulator that lists [M+Na]+ and a QTOF/Orbitrap switch. I found no published isomer-ranking evidence on timsTOF data.

### Cited Findings
- FIORA's default model handles [M+H]+ and [M-H]-. FIORA-OS extends to [M]+/[M]- with a slight accuracy drop. Other adducts such as [M+Na]+ are not supported. Covariates include ion mode, collision energy (0-100 eV, NCE converted), molecular weight and instrument type. The ICEBERG comparison in that paper is positive mode only — [PMC11889238](https://pmc.ncbi.nlm.nih.gov/articles/PMC11889238/)
- 3DMolMS supports [M+H]+, [M-H]-, [M+H-H2O]+, [M+Na]+ and [M+2H]2+, with `instrument` = "qtof" or "orbitrap" and any numeric collision energy. Inputs are limited to 300 atoms or fewer and the elements C, O, N, H, P, S, F, Cl, B, Br, I — [3DMolMS repo](https://github.com/JosieHong/3DMolMS)
- FraGNNet supports only [M+H]+ — [arXiv 2502.17874v2](https://arxiv.org/html/2502.17874v2)
- MARASON/ICEBERG NIST experiments use HCD spectra and "positive adducts". ms-pred does not document negative mode or instrument covariates, and the baselines do not use the machine as a covariate — [arXiv 2502.17874v2](https://arxiv.org/html/2502.17874v2); [ms-pred README](https://github.com/coleygroup/ms-pred)
- On CASMI 2022 positive mode, FIORA (median cosine 0.29) is worse than CFM-ID (0.38) and ICEBERG (0.36), although FIORA wins on the other test sets — [PMC11889238](https://pmc.ncbi.nlm.nih.gov/articles/PMC11889238/)
- A cross-instrument contrastive domain-generalization paper (arXiv 2602.00547, Jan 2026) reports 42.2% top-1 in a 256-way zero-shot scaffold-disjoint setting. Its abstract names no instruments — [arXiv 2602.00547](https://arxiv.org/abs/2602.00547)

### Inferences
- For timsTOF / [M+Na]+ queries, every top simulator (GLACIER, ICEBERG, MARASON) is outside its documented training domain. Expect degraded isomer discrimination, and validate on in-domain held-out spectra before trusting any of them.

### Gaps
- No paper found that reports isomer-ranking accuracy on timsTOF spectra or on natural-product-specific panels in 2024-2026 (NPLIB1 is no longer maintained in ms-pred).
- Negative-mode and [M+Na]+ support for GLACIER and ICEBERG 2.1 is undocumented.

## Q4. Compute: per-candidate inference cost on a T4, offline feasibility

### Takeaway
The only hard timing found is FIORA at about 0.03 s per spectrum on an A100 GPU, against 0.64 s per spectrum for ICEBERG on CPU. GLACIER claims about 8× faster inference than the two-stage ICEBERG-style model. I found no T4 per-candidate benchmarks. All the listed checkpoints are local files, so offline use is possible.

### Cited Findings
- FIORA: 0.03 s per spectrum on GPU (A100; about 10,000 spectra in about 5 min) and 0.92 s on CPU. ICEBERG takes 0.64 s on CPU and CFM-ID 3.43 s on CPU — [PMC11889238](https://pmc.ncbi.nlm.nih.gov/articles/PMC11889238/)
- GLACIER: "nearly 8-fold" speedup over the authors' prior two-stage model — [arXiv 2606.29161](https://arxiv.org/abs/2606.29161)
- ms-pred distributes MassSpecGym checkpoints as Dropbox downloads, which can be attached offline once downloaded — [ms-pred README](https://github.com/coleygroup/ms-pred)
- 3DMolMS `pred_msms` auto-downloads its checkpoints, so they must be cached beforehand for offline use — [3DMolMS repo](https://github.com/JosieHong/3DMolMS)

### Inferences
- With each candidate list scored once per candidate, a simulator at roughly 0.03-0.1 s per molecule on a T4 makes about 25-256 candidates per query feasible for thousands of queries within a 9 h kernel. This is extrapolated from the A100 FIORA figure, not measured.

### Gaps
- No published T4 timings for GLACIER, ICEBERG 2.1, MARASON, DreaMS or JESTR.

## Q5. Ensembling / learned fusion beating the best single model

### Takeaway
Direct published evidence is thin. ESP's learned MLP+GNN weighting improves average rank by 41% over MLP and 30% over GNN. MVP's consensus-spectrum pooling raises formula-track rank@1 from 11.10% to 13.96%. Augmenting an embedder with leak-free simulator spectra (MIST 9.57% → 40.31%) is the largest documented cross-model gain. I found no 2024-2026 paper that reports fused simulator + embedder ranking on MassSpecGym against the best single model.

### Cited Findings
- ESP learns a weighting of MLP and GNN spectrum-predictor outputs from candidate-ranking results. Average rank improves 41% over MLP and 30% over GNN. On MassSpecGym, ESP scores 11.05 formula-track hit@1 vs JESTR's 11.85, so it does not beat the newer single model — [arXiv 2203.13783](https://arxiv.org/abs/2203.13783); [retrieval_bonus.csv](https://raw.githubusercontent.com/pluskal-lab/MassSpecGym/main/results/retrieval_bonus.csv)
- MVP consensus vs individual spectrum view, rank@1: 35.99% vs 26.37% (mass track) and 13.96% vs 11.10% (formula track) — [MVP (search snippet)](https://pubs.acs.org/ancham/article/98/9/6598/5075615/Learning-from-All-Views-A-Multiview-Contrastive)
- MARASON (retrieval-augmented: borrows intensities from similar reference molecules via graph matching): NIST random split top-1 0.278 vs ICEBERG with collision energy 0.202 (+7.6 points); MassSpecGym 0.3403 vs FraGNNet 0.3193 — [arXiv 2502.17874v2](https://arxiv.org/html/2502.17874v2)
- GLACIER's contrastive finetuning on retrieval: 69.7 → 70.0 (MassSpecGym) and 38.5 → 52.5 (NIST'20), protocol unspecified — [arXiv 2606.29161](https://arxiv.org/abs/2606.29161)
- MIST + 4M leak-free GLACIER-simulated spectra: formula-track hit@1 40.31% vs 9.57% — [MassSpecGym in the Wild](https://arxiv.org/html/2606.19624)
- A ranking-aware objective (training with candidate molecules) adds 11.4% rank@1 for JESTR — [arXiv 2411.14464](https://arxiv.org/abs/2411.14464)

### Inferences
- The strongest documented gains come from transferring forward-model knowledge into the ranker (augmentation, retrieval augmentation, contrastive fine-tuning on candidate lists), not from score averaging. Score-level fusion of GLACIER/ICEBERG with FLARE/MVP-style embedders is untested in the literature I found. Its gain must be measured on a held-out, leak-free panel.

### Gaps
- No paper found that reports rank fusion (for example a reciprocal-rank or learned linear blend) of two or more forward simulators, or a simulator plus an embedder, on MassSpecGym, CASMI or NPLIB1 with numbers.

## Q6. Known pitfalls (MassSpecGym leakage, v1.5 fix, PubChem shortcut bias)

### Takeaway
MassSpecGym v1.0 candidate lists leak the answer through SMILES formatting: ground truths keep repository formatting while decoys are RDKit-canonical, so a SMILES-only classifier gets 99.66% hit@1. v1.5 fixes this with uniform RDKit canonicalization. PubChem default order alone gives 49.98% hit@1 on the formula track, and v1.5 does **not** fix that bias.

### Cited Findings
- Canonicalization artifact: ground-truth SMILES keep repository-specific formatting while PubChem decoys are RDKit-canonicalized, so a syntax-only classifier reaches near-perfect hit@1 (ChemBERTa SMILES classifier 99.66% → corrected 8.20%). v1.5 applies uniform RDKit canonicalization — [MassSpecGym in the Wild](https://arxiv.org/html/2606.19624)
- PubChem ranking bias: a spectrum-blind ranking by PubChem's default order reaches 49.98% hit@1 (stated in the paper as "over 49%" on the formula-based task). Ranking by number of chiral atoms reaches 4.88%. The authors call this an open problem not resolved by v1.5 — [MassSpecGym in the Wild](https://arxiv.org/html/2606.19624)
- Formula leakage in the mass track: filtering random candidates by the ground-truth formula raises random hit@1 from 0.43% to 12.98% — [MassSpecGym in the Wild](https://arxiv.org/html/2606.19624)
- Collision energy is missing for about half the test set. Issue #71 argues that ICEBERG's v1.5 forward-model scores imputed collision energy using knowledge of the true answer. The audit's Appendix A.5 imputes it per query spectrum by NCE grid search — [issue #71](https://github.com/pluskal-lab/MassSpecGym/issues/71); [MassSpecGym in the Wild](https://arxiv.org/html/2606.19624)
- Synthetic-augmentation leakage: a simulator trained on train+val+test inflates MIST to 43.42-47.01%, against 40.31% leak-free — [MassSpecGym in the Wild](https://arxiv.org/html/2606.19624)
- A MIST padding-mask bug (`attn += attn_mask` with a boolean mask) gives padding tokens a +1 attention offset. Full 27-character InChIKey matching lowers top-1 vs the 14-character connectivity layer (FRIGID 9.05% → 4.97%) — [MassSpecGym in the Wild](https://arxiv.org/html/2606.19624)
- Recommended checks: mask all input spectra with a constant and confirm that performance collapses; match on InChIKey14; use 2048-bit ECFP4 without chirality for Tanimoto; report 99.9% BCa CIs from 20,000 bootstraps; exclude close analogs (Tanimoto ≥ 0.7 or MCES < 10) for generalization claims — [MassSpecGym in the Wild](https://arxiv.org/html/2606.19624)
- Candidate-set size correlates negatively with precursor mass, because low-mass molecules are denser in chemical databases — [search excerpt via MassSpecGym in the Wild results](https://arxiv.org/pdf/2606.19624)

### Inferences
- Any reranker evaluated on PubChem-ordered candidate lists can learn the "PubChem lead" shortcut (popularity and CID order). This matches the project's own memory note that PubChem-lead gains on NPX panels did not transfer to public. Candidate order and CID-derived features should be ablated with the spectrum-masking test before trusting a gain.
- Pre-v1.5 MassSpecGym numbers from SMILES-generative or SMILES-language-model rerankers (GLMR, DreaMS+ChemBERTa, Chemformer two-stage) should be treated as leak-inflated unless they were re-run on v1.5.

### Gaps
- The audit's per-method mass-track corrected table and the 2,033 trailing characters of the HTML were not read. The abstract's paper count (18 of 26) disagrees with the body (34 papers), and this is unreconciled in the source itself.
