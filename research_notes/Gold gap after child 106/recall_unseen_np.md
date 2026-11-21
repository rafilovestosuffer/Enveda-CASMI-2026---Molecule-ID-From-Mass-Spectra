# Getting the correct structure into the candidate list when it is not in PubChem (class 3): de novo generators, analog proposal, generated NP databases, biosynthesis-aware enumeration, and past blind challenges

Research date: 21 Nov 2026. Scope: 2025-2026 work first, with older reference points where needed. "Top-1/Top-10" means exact 2D match (InChIKey first block / 2D InChIKey) unless stated otherwise. "MSG" = MassSpecGym; "NPLIB1" = the CANOPUS natural-product set used by DiffMS and later papers. All numbers are as reported by the cited source; nothing below is estimated. Items marked "(search summary)" come from a search-engine summary of a page I could not open myself.

## Q1. Exact-match rates of 2025-2026 de novo generators (MSG formula-given / formula-free, NPLIB1, other benchmarks); code, weights, licences, runtime

### Takeaway
Under evaluations that have not been challenged, formula-given de novo generation on MSG reaches about 2-10% Top-1 and 4-13% Top-10 (DiffMS 2.30/4.25, MBGen 7.58/12.54, FRIGID v3 9.05/12.23, MS-GPT 10.2/13.2). Higher claims of 24-32% Top-1 (DualLGD, MSFlow, MIST+MolForge) all use MIST spectrum encoders. DualLGD and the MIST+MolForge paper explicitly start from the MIST weights released with DiffMS. FRIGID v3 reports that this checkpoint family has a padding-mask bug and gives batch-size-dependent results (31.75% vs 10.73% Top-1), and it got only 3.29% when it re-implemented MIST+MolForge. Exact hits depend almost entirely on how good the predicted fingerprint is: FRIGID gets about 0% Top-1 when predicted-vs-true fingerprint Tanimoto is below 0.5, 8.5% at 0.5-0.75 and 63% at 0.75 or above on MSG. That matches the team's FRIGID finding.

### Cited Findings

**Benchmark design**
- MSG de novo has two settings: standard (formula-free, spectrum only) and "bonus" (chemical formula given). Folds are made by MCES clustering with linkage distance 10, so no molecules in different folds are closer than 10 edge edits. In the original paper, every baseline (random generation, SMILES Transformer, SELFIES Transformer) scored 0.00% Top-1 and Top-10 in both settings — [MassSpecGym, arXiv 2410.23326](https://arxiv.org/html/2410.23326)
- The MSG unlabeled 4M molecule set excludes molecules with MCES < 2 to any test molecule. MSG also ships 118M PubChem molecules (downloaded 31 May 2024) and caps retrieval candidate sets at 256 per spectrum. In the bonus setting, retrieval candidates are formula-matched — [MassSpecGym](https://arxiv.org/html/2410.23326)
- The full MSG test set has 17,556 spectra. FRIGID v2 averaged over 17,082 — [FRIGID v3 appendix](https://arxiv.org/html/2604.16648v3)
- NPLIB1 is the de facto natural-product de novo benchmark, but the DualLGD paper notes that its train and test sets share structurally similar molecules (Tanimoto > 0.85) — [DualLGD, arXiv 2605.07048](https://arxiv.org/html/2605.07048)

**Results table (formula given unless stated; Top-1 / Top-10 exact match)**

| Method (status, date) | MSG Top-1 / Top-10 | NPLIB1 Top-1 / Top-10 | Code / weights / licence | Source |
|---|---|---|---|---|
| MSG baselines (random, SMILES/SELFIES Transformer), formula-free and formula-given | 0.00 / 0.00 | n/a | — | [MassSpecGym](https://arxiv.org/html/2410.23326) |
| Spec2Mol | 0.00 / 0.00 | 0.00 / 0.00 | — | [FRIGID v3 Table 1](https://arxiv.org/html/2604.16648v3) |
| MIST + MSNovelist | 0.00 / 0.00 | 5.40 / 11.04 | — | [FRIGID v3](https://arxiv.org/html/2604.16648v3) |
| MIST + Neuraldecipher | 0.00 / 0.00 | 2.32 / 6.11 | — | [FRIGID v3](https://arxiv.org/html/2604.16648v3) |
| MADGEN (ICLR 2025), predicted scaffold | 1.31 / 1.54 | 2.10 / 2.39 | github.com/HassounLab/MADGEN; no licence stated in paper | [MADGEN v4](https://arxiv.org/html/2501.01950v4) |
| MADGEN, oracle (true) scaffold | 10.5 / 12.4 | 18.7 / 22.2 | (NIST23 oracle 49.0 / 65.5; predictive scaffold accuracy 13.2% MSG, 17.7% CANOPUS, 40.3% NIST23) | [MADGEN v4](https://arxiv.org/html/2501.01950v4) |
| MS-BART | 1.26 / 1.28 (FRIGID table); 1.07 / 1.11 (DualLGD table) | 7.45 / 10.99 | not checked | [FRIGID v3](https://arxiv.org/html/2604.16648v3); [DualLGD](https://arxiv.org/html/2605.07048) |
| DiffMS (2025) | 2.30 / 4.25 | 8.34 / 15.44 | github.com/coleygroup/DiffMS (licence not checked) | [FRIGID v3](https://arxiv.org/html/2604.16648v3); [MBGen](https://arxiv.org/html/2602.01643v1) |
| MSAnchor | 2.68 / 4.67 | 8.51 / 16.90 | not checked | [DualLGD Table 1](https://arxiv.org/html/2605.07048) |
| Test-time tuned LM (Mismetti et al.; arXiv v2 16 Jan 2026; listed on the ICLR 2026 site) | 3.16 Top-1 | 12.88 Top-1 | no official code link on the arXiv page | [arXiv 2510.23746v2](https://arxiv.org/abs/2510.23746v2); [ICLR 2026 listing](https://iclr.cc/virtual/2026/10019932) |
| MBGen (preprint, 2 Feb 2026) | 7.58 / 12.54 | 12.20 / 22.29 | github.com/biomed-AI/MBGen; licence not stated | [arXiv 2602.01643](https://arxiv.org/html/2602.01643v1) |
| FRIGID-base | 8.21 / 9.82 | 13.31 / 20.15 | github.com/coleygroup/FRIGID ("code and models"); software licence not stated in paper; paper CC BY-NC-SA 4.0 | [FRIGID v3](https://arxiv.org/html/2604.16648v3) |
| FRIGID, 10 refinement rounds (arXiv v3 25 Oct 2026; ICML 2026 poster listing) | 9.05 / 12.23 | 14.16 / 25.27 | same | [FRIGID v3](https://arxiv.org/html/2604.16648v3); [ICML listing](https://icml.cc/virtual/2026/poster/60806) |
| MS-GPT (preprint, v2 29 Oct 2026) | 10.2 / 13.2 | 17.1 / 27.6 | code and checkpoints at github.com/VIKI623/MS-GPT; licence not stated | [arXiv 2607.23607](https://arxiv.org/abs/2607.23607) |
| MARLIN (formula-free; IEEE BIBM 2026, extended arXiv v2 25 Oct 2026) | not reported | 16.9 Top-1 | no code link | [arXiv 2607.04774](https://arxiv.org/abs/2607.04774) |
| MIST + MolForge, FRIGID re-implementation | 3.29 / 5.65 | 5.62 / 11.36 | — | [FRIGID v3](https://arxiv.org/html/2604.16648v3) |
| MIST + MolForge, original (DSO Singapore; AI4Mat workshop; arXiv v4 3 Nov 2025) | 28.27 / 36.11 (t=0.5); 30.97 / 40.04 (prior-adjusted t=0.172) | not evaluated | MIST: github.com/samgoldman97/mist; MolForge: github.com/knu-lcbc/MolForge; uses DiffMS MIST models from Zenodo 15122968 | [arXiv 2508.04180](https://arxiv.org/html/2508.04180) |
| DualLGD (preprint, 7 May 2026) | 23.89 / 33.08 | 34.37 / 44.96 | MIT licence; fine-tuned models and encoder/decoder weights on Zenodo 20281201 | [arXiv 2605.07048](https://arxiv.org/html/2605.07048); [README](https://raw.githubusercontent.com/du-lab-data-science/DualLGD/main/README.md) |
| MSFlow (preprint, 23 Feb 2026) | 32.00 / 42.53 | 44.70 / 58.53 | github.com/ghaith-mq/MSFlow, "non-commercial usage"; trained model released | [arXiv 2602.19912](https://arxiv.org/html/2602.19912v1) |
| FOAM (DiffMS + PubChem seeds + ICEBERG-scored genetic search; preprint 7 Feb 2026) | 1.50 / 10.28 | — | github.com/coleygroup/foam; MSG weights and seed caches doi:10.5281/zenodo.18502041 | [arXiv 2602.07709](https://arxiv.org/html/2602.07709v1) |

**Evaluation caveats that affect the high numbers**
- FRIGID v2 reported 18.29% Top-1 on MSG. FRIGID v3 retracts that figure because the MIST checkpoint used in v2 was "built with test-informed augmentation selection". With the revised MIST 4M-aug encoder the figure is 9.05% over all 17,556 spectra — [FRIGID v3 appendix](https://arxiv.org/html/2604.16648v3)
- FRIGID v3 reports a padding-mask error in the original MIST code. It also reports a released MIST checkpoint (the "vDiffMS" checkpoint) that gives 31.75% Top-1 at batch size 24 but 10.73% at batch size 1, a result the authors could not reproduce from its documented recipe — [FRIGID v3 appendix](https://arxiv.org/html/2604.16648v3)
- DualLGD's encoder is "initialized from the pretrained weights released by DiffMS". The paper does not mention evaluation batch size or the padding issue. Its decoder corpus is HMDB, COCONUT, DSSTox and MOSES, and test-molecule exclusion is not described — [DualLGD](https://arxiv.org/html/2605.07048)
- The original MIST+MolForge paper uses the pretrained DiffMS MIST models (Zenodo 15122968). It reports predicted-fingerprint Tanimoto of 0.731 with peak formula annotations and 0.627 without. Its MolForge decoder, trained on about 2.8M DSSTox/HMDB/COCONUT/MOSES compounds, "does not include any molecules in the test set" — [arXiv 2508.04180](https://arxiv.org/html/2508.04180)
- MSFlow uses a "MIST-based encoder" with SIRIUS formula assignments. It samples 100 molecules per spectrum and ranks them by frequency. Its decoder pretraining set (about 2.8M DSSTox/HMDB/COCONUT/MOSES plus the NPLIB1 and MSG training sets) excludes all NPLIB1 and MSG validation and test molecules — [MSFlow](https://arxiv.org/html/2602.19912v1)
- FRIGID did not compare against Mismetti et al. because more than 10% of NPLIB1 and MSG test structures overlap with the training data of the Multimodal Spectroscopic Dataset — [FRIGID v3](https://arxiv.org/html/2604.16648v3)
- A search summary of the test-time-tuned LM paper says a later revision reports 3.16% to 4.06% Top-1 on MSG (search summary; not opened) — [arXiv PDF 2510.23746](https://arxiv.org/pdf/2510.23746)

**Exact hits depend on fingerprint quality (FRIGID v3 Table 8, test spectra binned by MIST-predicted vs true fingerprint Tanimoto)**
- Tanimoto [0, 0.25): NPLIB1 Top-1/Top-10 0.00%/0.00%; MSG 0.00%/0.00%
- [0.25, 0.5): NPLIB1 0.00%/3.32%; MSG 0.06%/0.35%
- [0.5, 0.75): NPLIB1 10.71%/28.57%; MSG 8.50%/17.99%
- [0.75, 1.0]: NPLIB1 52.44%/71.95%; MSG 63.05%/69.97% — [FRIGID v3 appendix](https://arxiv.org/html/2604.16648v3)
- With ground-truth fingerprints, MolForge reaches 46.00% Top-1 and 59.28% Top-10 on MSG. Trained only on MSG molecules, it gets 0% even with ground-truth fingerprints, so the large decoder corpus is required — [arXiv 2508.04180](https://arxiv.org/html/2508.04180)
- Formula uncertainty costs accuracy: with top-5 MIST-CF formula hypotheses instead of the true formula, FRIGID's NPLIB1 Top-1 falls from 14.16% to 12.33%. Fine-tuning on NPLIB1 did not improve end-to-end performance — [FRIGID v3](https://arxiv.org/html/2604.16648v3)

**Inference-time scaling and runtime**
- Ten refinement rounds raise FRIGID Top-1 by 6.4% relative on NPLIB1 (13.31→14.16%) and 10.2% relative on MSG (8.21→9.05%). The same refinement applied to DiffMS on NPLIB1 raises Top-1 from 8.34% to 13.33% — [FRIGID v3](https://arxiv.org/html/2604.16648v3)
- Latency per spectrum on one NVIDIA 6000 Ada: DiffMS 131.2 s (53.2M parameters); MADGEN 23.80 s; FRIGID-base 6.58 s (247.0M parameters); FRIGID with refinement about 41.3 s; DiffMS + ICEBERG 1423.30 s. Training cost ranges from 3.92 to 2,777.77 GPU-hours (Table 13) — [FRIGID v3](https://arxiv.org/html/2604.16648v3)
- The FRIGID decoder was pretrained on up to 1 billion structures (Noutahi et al. 2023) for one epoch, with NPLIB1 and MSG validation and test structures excluded by 2D InChIKey. The MIST encoder was augmented with GLACIER-simulated spectra of 2M PubChem molecules (NPLIB1) or the 4M MSG molecules — [FRIGID v3](https://arxiv.org/html/2604.16648v3)
- DualLGD sampling: a 500-step loop for N=100 atoms takes 18.2 s with softmax attention and 7.5 s with the linear approximation. 10 steps give a 49x wall-clock speedup — [DualLGD](https://arxiv.org/html/2605.07048)
- MS-GPT reports that scaling the candidate pool improves recovery, with inference cost rising almost linearly — [MS-GPT](https://arxiv.org/abs/2607.23607)

**Older reference points and SIRIUS**
- MSNovelist (Nat Methods 2022), with the top-128 SMILES per spectrum:
  - GNPS (3,863 spectra): 25% correct at rank 1, 45% retrieved, 61% of correct database annotations reproduced. CSI:FingerID database search on PubChem ranked the correct structure first for 39% of the same spectra.
  - CASMI 2016 (127 positive-mode spectra): 26% at rank 1, 57% retrieved.
  - [MSNovelist, PMC9262714](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9262714/)
- The same MSNovelist + MIST combination scores 0.00% Top-1 on MSG's MCES split — [FRIGID v3](https://arxiv.org/html/2604.16648v3)
- SIRIUS 6 integrated MSNovelist. No 2025 algorithm update to MSNovelist was found. The SIRIUS web services, MSNovelist included, are for academic research and education only (search summary) — [Bright Giant SIRIUS updates](https://bright-giant.com/tag/sirius-update/); [SIRIUS GitHub](https://github.com/boecker-lab/sirius)
- Enveda's MS2Mol (ChemRxiv 2023) was tested on "EnvedaDark", 226 natural products not in major databases. About 21% of predictions fell within a "close match" threshold and about 62% within "meaningful similarity"; the 10% most confident predictions reached 98% and 63% on those thresholds. No exact-match rate was given, and the ChemRxiv page returned HTTP 403 to me (search summary) — [ChemRxiv MS2Mol](https://chemrxiv.org/engage/chemrxiv/article-details/6492f28ea2c387fa9ab2a465); [ChemRxiv v4](https://www.cambridge.org/engage/chemrxiv/article-details/64f76a0279853bbd7829bf27)

**LLM-based elucidation**
- Asher, Stienstra, Oga, Shah, de O. Fonseca, O'Connor, Widrich (arXiv 2611.03308, 2 Nov 2026; NeurIPS 2026 workshops):
  - Benchmark: 100 MSG analytes, 50 well documented and 50 essentially undocumented.
  - A frontier LLM without tools: 52% Top-1 on documented analytes, 2% on undocumented.
  - Spectral-annotation tools did not change the 2%. Access to de novo generators raised undocumented Top-1 to "as much as 38%".
  - On the undocumented split, the agent adds little beyond the generators and rarely returns a structure its generator did not propose.
  - The LLM, the generators and whether the formula was given are not named on the abstract pages.
  - [arXiv 2611.03308](https://arxiv.org/abs/2611.03308); [NeurIPS ICBINB listing](https://neurips.cc/virtual/2026/169395); [companion listing](https://neurips.cc/virtual/2026/177447)

### Inferences
- The team's fingerprints reach Tanimoto 0.2-0.28 on unseen structures. That falls in FRIGID's [0, 0.25) and [0.25, 0.5) bins, which give 0-0.06% Top-1 and 0-3.3% Top-10. Any fingerprint-conditioned generator (FRIGID, MS-GPT, MolForge, MSNovelist) should therefore be expected to add almost no exact class-3 hits on this data. This agrees with the team's own FRIGID result. The bottleneck is the spectrum encoder on timsTOF NP spectra, not the decoder.
- Treat the 24-32% MSG claims (DualLGD, MSFlow, MIST+MolForge) as unconfirmed. DualLGD and MIST+MolForge state they use DiffMS-released MIST weights, and FRIGID v3 documents a padding/batch-size artifact in that lineage (31.75% vs 10.73%). The sources do not say whether MSFlow is affected. Before spending GPU time porting any of them, re-run the released checkpoint on MSG test at batch size 1.
- MSG's MCES ≥ 10 split is a closer proxy for "novel structure" than NPLIB1, whose train and test share Tanimoto > 0.85 neighbours. NPLIB1 numbers (14-45% Top-1) overstate what to expect on truly novel class-3 plant NPs.
- Runtime arithmetic, not a measured Kaggle figure: a 9 h budget is 32,400 s. That covers about 780 spectra at FRIGID-with-refinement speed (41.3 s) or about 4,900 at FRIGID-base speed (6.58 s), on a single 6000 Ada. The sources give no Kaggle T4 timings.

### Gaps
- No paper reports exact-match rates on compounds verified to be absent from PubChem. The closest is MS2Mol's EnvedaDark, which uses similarity thresholds and whose exact-match rate I could not verify (403).
- I did not verify whether MSFlow uses the DiffMS MIST checkpoint, or whether any of DualLGD, MSFlow or MIST+MolForge were evaluated at batch size 1.
- Not checked: software licences on the GitHub repositories (FRIGID, MBGen, MS-GPT, MADGEN, DiffMS, FOAM) and FRIGID weight hosting.
- Not covered: Mass2SMILES and SpecTUS (SpecTUS targets EI-MS, not ESI-MS/MS); no 2025-2026 numbers found for them. MS-BART's venue was not verified.
- The NeurIPS-workshop LLM paper does not name its generator(s), so its 38% cannot be attributed to a specific model.

## Q2. Analog/modification-based structure proposal (library or network neighbour plus precursor mass difference)

### Takeaway
No source reports an exact full-structure identification rate for "known neighbour + mass difference → unknown structure". What exists localizes the modification site. ModiFinder (JASMS 2024) reports a graded evaluation score of 0.603-0.625, against an oracle upper bound of 0.652. The ICEBERG-based extension (bioRxiv 2025) always kept the true site within 3-8 proposed atoms on 6 withanolide pathway intermediates. Enumerating regioisomers and ranking them with CFM-ID did worse than random. FOAM, a formula-constrained genetic search seeded from PubChem and DiffMS candidates, doubles Top-10 on MSG but lowers Top-1, because the forward model is exploited by decoys.

### Cited Findings

**ModiFinder (Zare Shahneh, ..., Wang; J. Am. Soc. Mass Spectrom. 2024, 35, 2564-2578; published 3 Jun 2024; peer-reviewed)**
- Benchmark and scope:
  - 12,909 [M+H]+ pairs that differ by a single structural modification, from four reference libraries.
  - 8,033 pairs (62%) have at least one shifted peak explained by a substructure.
  - The output is a per-atom site likelihood on the known structure, not a full structure.
  - [ModiFinder PDF](https://par.nsf.gov/servlets/purl/10569079); [DOI](https://doi.org/10.1021/jasms.4c00061)
- Metric and scores:
  - The main metric is an "average-distance" evaluation score, not Top-1 site accuracy.
  - Basic (MF-N) 0.603, refined (MF-R) 0.625, oracle (MF-O) 0.652.
  - MF-R beats the random baselines in 81% and 80% of pairs. It raises the average score by 0.181/0.180 over random and by 0.266 over a CFM-ID approach.
  - [ModiFinder](https://par.nsf.gov/servlets/purl/10569079)
- The CFM-ID approach attaches the modification at every atom of the known structure and ranks the resulting regioisomers by predicted spectra. It "is found to be worse than RC and RD [random baselines]", because the simulated spectra of the regioisomers were highly similar — [ModiFinder](https://par.nsf.gov/servlets/purl/10569079)
- Limitations stated by the authors:
  - Only one modification can be localized.
  - MAGMa annotation supports only hydrogen rearrangements.
  - Performance is poor on symmetric or structurally ambiguous molecules.
  - On naphthomycin B, even after expert refinement the highest likelihood sat two atoms from the true site.
  - [ModiFinder](https://par.nsf.gov/servlets/purl/10569079)
- Code: github.com/Wang-Bioinformatics-Lab/ModiFinder_base; web app at modifinder.gnps2.org — [ModiFinder](https://par.nsf.gov/servlets/purl/10569079). The PyPI package `modifinder` 1.5.6 (uploaded 22 Feb 2026) carries an "Academic Software License ... © 2024 UCR": free use only for academic or nonprofit researchers, "solely for educational or academic research purposes" — [PyPI JSON](https://pypi.org/pypi/modifinder/json)

**ICEBERG + ModiFinder (Wang, Manjrekar, ..., Weng, ..., Coley; bioRxiv 10.1101/2025.05.28.656653, May/Jun 2025; preprint; CC BY-ND 4.0)**
- Method: MAGMa enumeration is replaced by ICEBERG-predicted fragments, with an m/z cutoff of 200. Per-atom scores are normalized, and atoms scoring above 0.8 are proposed as modification sites.
- Application: the multi-step *Withania somnifera* pathway from 24-methylene cholesterol, with 6 intermediates and their precursors as references. "The true modification site is always contained within the 3-8 proposed candidates" (perfect recall, no Top-1 rate).
- Retrieval against formula-matched PubChem isomers, NIST'20 [M+H]+: 40.0% Top-1 (95% CI 39.2-40.8) on the random split, 33.5% on the scaffold split, 92% of correct structures in the top 10. The models are trained on NIST'20.
- [Neural Spectral Prediction, PMC12154671](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12154671/)

**FOAM, structure optimization from seed candidates (Manjrekar, Wang, Goldman, Fromer, Coley; arXiv 2602.07709, 7 Feb 2026; preprint)**
- Seeds: formula-matched PubChem structures (January 2024 cache) with the true structure removed, plus 100 DiffMS samples per spectrum on MSG.
- Search: a formula-constrained graph genetic algorithm with seven mutation types (H/bond swaps, ring formation/breaking, heteroatom migration, and others) and subformula-matched crossover. Candidates are scored by ICEBERG entropy similarity and SAScore with NSGA-II. Population 200, up to 600 offspring per generation.
- NIST'20 (4,925 test instances): the true molecule is encountered in 68.1% of searches. After 3 generations it is in the top 10 for 31% and first for 11%.
- MSG: Top-1 1.50% and Top-10 10.28%, against DiffMS alone at 2.30% / 4.25%.
- Decoys: structures scoring higher than the truth appear in 95.2% of NIST'20 searches. Structural similarity to the truth peaks at 2-3 generations, then declines.
- A logistic-regression confidence model predicts a Top-10 exact match with AUROC 0.841.
- Runtime: about 3 min per MSG spectrum (1,500 ICEBERG calls); 4-20 min on NIST'20; GA on CPU with ICEBERG on GPU.
- [FOAM](https://arxiv.org/html/2602.07709v1)

**Network or class-level propagation (not exact structure)**
- SNAP-MS (Nat Commun 2023) annotates compound families of molecular-network subnetworks. It was correct for 164 of 184 subnetworks (89%), and for 31 of 35 subnetworks validated by standards or isolation. It "requires a reference database of known chemical structures, precluding predictions for subnetworks that only contain novel chemical structures" — [SNAP-MS, PMC9852437](https://pmc.ncbi.nlm.nih.gov/articles/PMC9852437)
- A Metabolomics 2025 talk described a SIRIUS workflow combining structure generation with BioTransformer, CSI:FingerID annotation, spectral and analog search, and combinatorial fragmentation. No accuracy figures were given (search summary) — [Bright Giant](https://bright-giant.com/tag/sirius-update/)

### Inferences
- If a class-3 molecule is a single-modification analog of a pool or library neighbour, site scoring of the ModiFinder/ICEBERG type narrows the attachment site to roughly 3-8 atoms. With 1-3 candidate modifications that are consistent with the mass difference, that fits within 25 slots. No source measures how often the full structure then lands at rank 1.
- Ranking regioisomers with a forward model alone is weak: CFM-ID did worse than random in ModiFinder's test, and FOAM's ICEBERG-driven search lost Top-1. Generated regioisomers should go below confident database hits, which is consistent with the team's current insertion at ranks 3-25.
- ICEBERG's published accuracy comes from NIST'20-trained models. Under the host's "reproducible weights, no NIST" rule, only a MassSpecGym-trained ICEBERG (FOAM's Zenodo release) would be usable. That is a compliance inference to check against the team's own rulings.

### Gaps
- No exact full-structure identification rate exists for analog-plus-delta-mass proposal (ModiFinder, ICEBERG-ModiFinder, MS2Query-style analog search). Not researched here: MS2Query, VarQuest/DEREPLICATOR+ (peptidic NPs), NAP.
- ModiFinder's evaluation is per-pair, on library compounds; nothing is reported on timsTOF spectra.

## Q3. NP-like generated structure databases and NP databases with non-PubChem entries; licences; evidence they contained blind-challenge truths

### Takeaway
Ready-made generated NP spaces exist: Tay et al.'s 67M COCONUT-trained LSTM library (37% of held-out COCONUT NPs regenerated) and MassKG's 266,353 generated NP structures. DeepMet (Nature 2026) is the strongest exact-hit precedent for language-model-generated candidates, though on mammalian metabolites. Ranking by sampling frequency at exact mass alone put the held-out metabolite at Top-1 in 29% of cases, and adding CFM-ID MS/MS raised this to 52% (positive mode). No source shows any generated database containing the truths of a blind challenge. No source gives the fraction of LOTUS, NPAtlas, KNApSAcK or COCONUT that is absent from PubChem.

### Cited Findings

**Tay et al. 67M NP-like database (Scientific Data 2023; peer-reviewed)**
- Generation: a SMILES LSTM trained on COCONUT (January 2022 version, 406,919 NPs; 81,384 held out) sampled 100M SMILES.
- Result: 67,064,204 unique valid molecules, all with stereochemistry removed.
- Recall test: 30,229 of the 81,384 held-out known NPs (37%) reappear in the generated set.
- Distribution: NP-score KL divergence from COCONUT is 0.064 nats; NPClassifier pathway KL is 0.047.
- Data on figshare (doi:10.6084/m9.figshare.c.6482266.v1), including a .json of the 67M SMILES with 38 descriptor columns. The article is CC BY 4.0; no separate dataset licence is stated on the article page. No mass spectrometry validation and no PubChem-overlap figure are reported.
- [Tay et al., PMC10199072](https://pmc.ncbi.nlm.nih.gov/articles/PMC10199072)

**MassKG (Comput Struct Biotechnol J 2024; peer-reviewed)**
- It compiles 407,720 known NP structures from COCONUT and "generated 266,353 new structures using chemical language models" (RNN). Both sets are fragmented into an in silico MS2 fragment database for annotation — [MassKG, PMC11415640](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11415640/)

**DeepMet (Qiang ... Skinnider; Nature 2026, published 14 Jan 2026, DOI 10.1038/s41586-025-09969-x; peer-reviewed; article CC BY-NC-ND 4.0)**
- Generation and frequency signal:
  - A chemical language model trained on known metabolites was sampled 1 billion times.
  - Withheld metabolites (10%-fold cross-validation) were among the most frequently generated molecules; sampling frequency separated them from other generated molecules with AUC 0.98.
  - Only 10% of held-out metabolites were never reproduced.
- Exact mass only:
  - Generated structures within ±10 ppm of the held-out metabolite's exact mass, ranked by sampling frequency: "the most frequently generated structure matched that of the held-out metabolite in 29% of cases".
- With MS/MS:
  - CFM-ID spectra predicted for the 2.4M structures generated at least 5 times; DeepMet + CFM-ID "correctly assigned the exact chemical structures for 52% and 49% of held-out metabolites" in positive and negative mode.
  - On known peaks in mouse tissue: 50% correct. A random-forest meta-learner over DeepMet score, MS/MS similarity, isotope match and retention-time error raised accuracy to 70%.
- Novelty and confirmation:
  - Among the 10,000 most frequent structures, 6,301 were absent from every HMDB version.
  - 16 previously unrecognized mammalian metabolites were confirmed with standards.
- Relation to rule-based enumeration: DeepMet reproduced 77.5% of the one-step transformations predicted by BioTransformer, but most DeepMet structures were not predicted by BioTransformer.
- In the blood-metabolome search, adding DeepMet structures to the in silico library increased matches beyond those to decoy spectra.
- [DeepMet, Europe PMC PMC12960238](https://europepmc.org/articles/PMC12960238); [DOI](https://doi.org/10.1038/s41586-025-09969-x)

**Curated NP databases**
- COCONUT 2.0 (NAR 2025, 53(D1):D634-D643) aggregates 63 collections, including KNApSAcK, NPAtlas, NPASS, Supernatural 3, CMNPD and PubChem NPs. "Approximately 1.5 million structure entries are imported" before curation. The article is CC BY 4.0 — [COCONUT 2.0, PMC11701633](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11701633/)
- Evidence that KNApSAcK holds structures not in PubChem: in COSMIC's evaluation, one top hit "is not contained in PubChem; we report the KNApSAcK compound identifier" — [COSMIC, PMC8926923](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8926923/)
- A recent comparison of COCONUT, NP-MRD and GSRS found overlap between NP databases to be "moderate to small" (search summary) — [PMC12919503](https://pmc.ncbi.nlm.nih.gov/articles/PMC12919503)

### Inferences
- A generated database is the only route in this review with documented exact hits on structures withheld from training: Tay 37% containment, DeepMet 29% Top-1 from exact mass alone. But those held-out sets are random splits of known databases, where close analogs remain in training. They overstate containment for truly novel class-3 plant NPs.
- COCONUT is already 96.6% inside the team's pool, so the 67M Tay set (generated from COCONUT) is the cheapest test of "does a generated NP space contain class-3 truths". Recipe: formula filter, then rank by the team's existing scorer; check containment on the team's held-out panels first. It is 2D only, with no stereochemistry.
- DeepMet's pipeline (frequency prior + forward-model score + meta-learner) is the template that turned generation into exact IDs. The meta-learner step (50%→70%) is what controls dilution.

### Gaps
- No source quantifies the fraction of LOTUS, NPAtlas, KNApSAcK or COCONUT 2.0 entries absent from PubChem. The final unique compound count of COCONUT 2.0 was not extracted.
- No evidence that the 67M set, MassKG or any other generated database contained truths of CASMI 2016/2017/2022 or another blind challenge. No 2025-2026 successor to Tay et al. was found besides MassKG.
- Not verified: the figshare dataset licence for the 67M set, the COCONUT data licence, and DeepMet's code and weight licence.

## Q4. Biosynthesis-aware enumeration for plant specialized metabolites (scaffold decoration, glycosides, enzymatic rules): exact-identification evidence

### Takeaway
Exact identification from enumerated structures absent from PubChem has been shown in narrow, chemistry-constrained families. COSMIC's 28,630 combinatorial bile-acid conjugates gave 12 "truly novel" top annotations, of which 1 was wrong and 2 were confirmed by synthesis. Sugar-added aglycone libraries annotated 108 novel glycosides. ICEBERG-ModiFinder localized enzymatic modifications in a withanolide pathway. No source gives exact-ID rates for broad terpenoid, flavonoid or alkaloid enumerators, or for BioNavi-NP-type tools.

### Cited Findings
- COSMIC bile acids (Hoffmann ... Dührkop, Böcker; Nat Biotechnol; peer-reviewed):
  - Library: "Plausible bile acid conjugate structures were computed by combinatorially adding amino acids to bile acid cores, yielding 28,630 plausible bile acid conjugates".
  - Results: the 12 highest-scoring "truly novel" annotations, with PubChem-present conjugates removed, had an exact FDR of 0% for the top 4 and 8.3% for the top 12 (one incorrect). Two were validated with synthetic standards (Phe-CDCA, Trp-CDCA); the rest were inspected manually.
  - COSMIC also reports 1,715 high-confidence annotations absent from spectral libraries across 17,400 experiments, and 315 manually validated structures absent from HMDB.
  - [COSMIC, PMC8926923](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8926923/)
- Glycosides via an in silico-modified aglycone library (Anal Chem 2023, PMID 37390485; search summary of the abstract, not opened):
  - 71 glycoside-aglycone pairs; the classic [M-sugar] product ion appeared for only 68% of glycosides, though most aglycone product ions were conserved.
  - Library: pentose and hexose units added to an MS/MS library of 3,057 aglycones.
  - Result: 108 novel glycosides annotated in chocolate and tea.
  - [PubMed 37390485](https://pubmed.ncbi.nlm.nih.gov/37390485/)
- Withanolide pathway: ICEBERG-ModiFinder kept the true modification site within 3-8 proposed atoms for 6 intermediates of a *W. somnifera* pathway, using each precursor as reference — [PMC12154671](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12154671/)
- DeepMet versus rule-based enumeration: 77.5% of BioTransformer one-step transformations were reproduced, but most generated structures lay outside BioTransformer's predictions. DeepMet + CFM-ID reached 52%/49% exact on held-out metabolites — [DeepMet](https://europepmc.org/articles/PMC12960238)
- FOAM's formula-constrained mutation operators (H/bond swaps, ring formation and breaking, heteroatom migration) are general chemistry edits, not biosynthetic rules. The search found decoys outscoring the truth in 95.2% of NIST'20 searches — [FOAM](https://arxiv.org/html/2602.07709v1)

### Inferences
- The pattern that produced verified novel IDs is a small, chemically constrained combinatorial space: core × substituent, such as bile acid × amino acid or aglycone × sugar. Searched with a confidence-calibrated scorer and only the top few accepted, it worked. For CASMI26 this suggests enumerating glycosylation and acylation of pool aglycones whose mass difference to the precursor matches a sugar or acyl unit, rather than broad reaction-rule enumeration (which the team already judged weak).
- Neutral-loss evidence is unreliable as a gate: [M-sugar] was seen for only 68% of glycosides. Matching conserved aglycone fragments is the safer test.

### Gaps
- No exact-identification rates were found for BioNavi-NP, MINE, BioTransformer-seeded enumeration, or terpenoid/flavonoid/alkaloid scaffold-decoration tools on blind data.
- A 2022 Anal Chem maize glycoside library study (274 tentatively annotated glycosides) appeared in search results, but I could not open it, so its accuracy figures are unverified and left out.
- No source evaluates enumeration on timsTOF spectra.

## Q5. How past blind challenges and their top entries handled compounds absent from structure databases, and what fraction was solved

### Takeaway
No CASMI before 2026 tested structures absent from PubChem at scale. CASMI 2016 guaranteed the truth was in a ChemSpider candidate list. CASMI 2017 used database candidates, plus open categories where participants' own lists sometimes missed the truth. CASMI 2022 used compounds absent from public spectral libraries, not from structure databases. The best structure-level results were 26-38% (CASMI 2022, search summary) and 30-70% Top-1 (CASMI 2016, with candidate lists). CASMI 2017's best Top-1 counts work out to 11/45 (24%) on natural products, 77/243 (32%) in silico only, and 91/238 (38%) with full information. The only standard evaluation without database support is MSG de novo, where the best uncontested Top-1 is about 9-10%. CASMI 2026 itself is the Enveda Kaggle contest.

### Cited Findings
- CASMI 2016 (J Cheminform 2017):
  - Candidates came from ChemSpider via MetFrag (exact mass ±5 ppm), and "the presence of the correct solution in the candidate list was verified".
  - Category 1 was 18 natural-product challenges with candidate lists.
  - Category 2 (in silico only): best methods above 30% Top-1, about 50% Top-10.
  - Category 3 (full information, e.g. reference counts): 70% Top-1, over 80% Top-10. Winners were IOKR (Brouard, 41% challenge wins) and MS-FINDER (Kind, 76% wins).
  - [CASMI 2016, PMC5368104](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5368104/)
- CASMI 2017 results (casmi-contest.org):
  - Category 1, natural products, 45 challenges: best "kai" 11 Top-1, 19 Top-3, 28 Top-10, 4 misses (correct structure absent from the submitted list); "Rakesh" 6 Top-1 with 36 misses.
  - Category 2, in silico, 243 challenges: kai_iso 77 Top-1, 147 Top-10.
  - Category 3, full information: tkind1 91 Top-1 and 193 Top-10 of 238.
  - Category 4, candidate ranking, 198 challenges: kai_iso 66 Top-1, 119 Top-10.
  - [CASMI 2017 results](http://www.casmi-contest.org/2017/results.shtml)
- CASMI 2022 (Fiehn lab):
  - 500 compounds, "not included in public libraries but comprise both metabolites and exposome chemicals", supplied as raw LC-MS/MS — [CASMI 2022](http://www.casmi-contest.org/2022/index.shtml)
  - 2D-structure results (search summary; the results page is behind a bot check I did not bypass): priority category "Duhrkop" 57/222 (26%), "Nikolic_KUCA" 21/55 (38%); bonus category Duhrkop 64/219 (29%). Challenges without a ClassyFire class were removed. No published summary paper was found — [CASMI 2022 results](https://fiehnlab.ucdavis.edu/casmi/casmi-2022-results)
- CASMI 2026 is organized by Enveda Biosciences as the Kaggle contest "Enveda CASMI 2026 - Molecule ID From Mass Spectra" — [CASMI 2026](http://www.casmi-contest.org/2026/index.shtml)
- MSNovelist on CASMI 2016, generating without any database: 26% Top-1, 57% retrieved. On the 47 challenges that database search solved, it retrieved 74% and ranked 64% first — [MSNovelist](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9262714/)
- In CASMI 2016, CSI:FingerID's top candidate matched a training-set compound in 67 challenges, prompting a retrain with those removed to test generalization. This is an early example of memorization inflating blind results — [CASMI 2016](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5368104/)
- MSG de novo: all original baselines 0%. The best uncontested later results are FRIGID v3 at 9.05% and MS-GPT at 10.2% Top-1 (formula given). LLM agents with de novo tools reached up to 38% Top-1 on 50 "undocumented" MSG analytes — [MassSpecGym](https://arxiv.org/html/2410.23326); [FRIGID v3](https://arxiv.org/html/2604.16648v3); [MS-GPT](https://arxiv.org/abs/2607.23607); [arXiv 2611.03308](https://arxiv.org/abs/2611.03308)

### Inferences
- No earlier blind challenge provides a solved-fraction baseline for class 3 (absent from PubChem). The class-3 share of CASMI 2026 is therefore new territory, and published "solve rates" from CASMI 2016/2017/2022 apply to class 1 and class 2, not class 3.
- In blind settings, generation-only approaches have been well below database search on database-solvable cases. MSNovelist ranked 64% first on CASMI-OK, and on GNPS its 25% Top-1 compares with 39% for CSI:FingerID. Generated candidates should therefore fill slots beneath database candidates rather than compete for rank 1, unless a calibrated confidence model (e.g., FOAM's AUROC 0.841) says otherwise.

### Gaps
- The CASMI 2022 summary paper, if published, was not found, and the results page could not be opened (bot check), so the per-team numbers come only from a search summary.
- Not determined: whether any CASMI 2017 or 2022 challenge compounds were absent from PubChem, and how the CASMI 2017 "misses" divide between database absence and method failure.
