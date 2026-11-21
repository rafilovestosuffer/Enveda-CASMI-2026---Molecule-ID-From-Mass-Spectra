# Same-formula isomer ranking from MS/MS: 2025-2026 methods, MassSpecGym numbers, and offline/Kaggle usability (checked 21 Nov 2026)

Conventions used below. "Bonus" = MassSpecGym retrieval with formula-known candidates (up to 256 same-formula candidates per query). "Mass" = standard MassSpecGym retrieval (up to 256 candidates within the precursor-mass window). All numbers are top-1 hit rate (%) unless marked. [NEW] = first released after mid-2025. "Preprint" = not peer reviewed as far as the source page states.

## Q1. Best published hit@1 on MassSpecGym retrieval (especially the formula-known "bonus" setting) as of Nov 2026, and which models hold it

### Takeaway
On the bonus (same-formula) setting the best published top-1 numbers come from forward-simulation scorers and from a fingerprint encoder trained on simulated spectra. Contrastive spectrum-structure embeddings score lower. The leading numbers are GLACIER with contrastive fine-tuning at 49.88% (preprint, Oct 2026), ICEBERG 2.0 at 44.35%, and a FRIGID-version MIST encoder listed at 53.76%. That MIST figure comes from an audit table and its training recipe has caveats. The official MassSpecGym results files still stop at JESTR (11.85% bonus). Two kinds of claim above 60% on MassSpecGym should not be used. SpecBridge's 84.7% comes from a withdrawn paper. The audit's 64-99% "artifact" baselines come from embedding-alignment and SMILES models that exploit SMILES formatting. Forward models on the easier mass track legitimately exceed 60%: GLACIER scores 69.95%.

### Cited Findings
**Official MassSpecGym results files (repo main branch, read 21 Nov 2026)**
- The bonus file lists these rows. Random 3.06 (CI 2.64-3.52). DeepSets 4.42. Fingerprint FFN 5.09. DeepSets + Fourier features 6.56. MIST 9.57 (hit@5 22.11, hit@20 41.12). ESP 11.05. JESTR 11.85 (hit@5 32.95, hit@20 61.46). The newest rows (ESP, JESTR) are dated 2025-06-10. — [retrieval_bonus.csv](https://raw.githubusercontent.com/pluskal-lab/MassSpecGym/main/results/retrieval_bonus.csv)
- The mass file lists Random 0.37, MIST 14.64 (hit@5 34.87, hit@20 59.15), ESP 10.71, and JESTR 15.13 (hit@5 36.75, hit@20 60.32). — [retrieval.csv](https://raw.githubusercontent.com/pluskal-lab/MassSpecGym/main/results/retrieval.csv)
- New results are added by pull request to the `results` folder. The README points to a leaderboard at massspecgym.onrender.com, which returned HTTP 503 on 21 Nov 2026. A README note dated 10/27/2025 says ICEBERG now has MassSpecGym-compatible weights and code. The repo licence is MIT. — [MassSpecGym GitHub](https://github.com/pluskal-lab/MassSpecGym)

**Forward-model retrieval on MassSpecGym: GLACIER paper [NEW]**
- Source status: arXiv 2606.29161v2, dated 5 Oct 2026, preprint prepared for NeurIPS 2026. Authors are Rui-Xi Wang, Runzhong Wang and Connor W. Coley (MIT). — [GLACIER, PMC13692681](https://pmc.ncbi.nlm.nih.gov/articles/PMC13692681)
- **Formula challenge (bonus):**
  - GLACIER without CF: 48.49 (46.88-50.15).
  - GLACIER with CF: **49.88** (48.25-51.49). Top-5 is 78.13 and top-20 is 90.75.
  - Baselines: ICEBERG 2.0 44.35, MARASON 34.03, FraGNNet 31.93, NEIMS FFN 7.62, NEIMS GNN 3.63.
  - "CF" means contrastive fine-tuning. The paper says negatives are sampled from PubChem and by random mutation, following ICEBERG 2.0. — [GLACIER](https://pmc.ncbi.nlm.nih.gov/articles/PMC13692681)
- **Mass challenge:**
  - GLACIER without CF: 69.69. GLACIER with CF: **69.95**. Top-5 is 86.47 and top-20 is 93.52.
  - Baselines: ICEBERG 2.0 63.95, FraGNNet 46.64.
  - MolSpecFlow scores 55.32. The GLACIER paper notes it uses a different bin width and is not open source. — [GLACIER](https://pmc.ncbi.nlm.nih.gov/articles/PMC13692681)
- "ICEBERG 2.0" is Wang, Manjrekar, Mahjour et al., "Neural spectral prediction for structure elucidation with tandem mass spectrometry", bioRxiv 2025 (doi 10.1101/2025.05.28.656653). — [GLACIER](https://pmc.ncbi.nlm.nih.gov/articles/PMC13692681); [ICEBERG 2.0 preprint, PMC12154671](https://pmc.ncbi.nlm.nih.gov/articles/PMC12154671/)

**Audit paper: "MassSpecGym in the Wild" [NEW]**
- Source status: arXiv 2606.19624v1, 17 Jun 2026, preprint. The authors come from the Pluskal and Coley labs and others.
- Its Table 3, block "Reported performance in retrieval task w/ bonus (formula known)", lists:

  | Model | Bonus hit@1 |
  |---|---|
  | Random | 3.06 |
  | MIST vMassSpecGym | 9.57 |
  | JESTR | 11.82 |
  | MVP | 13.96 |
  | FLARE | 22.66 |
  | Nearest neighbour | 9.58 |
  | DiffMS (generative retrieval) | 32.29 |
  | ICEBERG (forward-model retrieval) | 36.18 |
  | MIST+MolForge | 39.09 |
  | FRIGID (generative retrieval) | 45.27 |
  | MIST vDiffMS | 46.42 |
  | MIST vFRIGID | **53.76** |

  — [Wild paper](https://arxiv.org/html/2606.19624v1)
- **Caveats on that table:**
  - The ICEBERG row was run on the full test split. About half the test spectra had no collision energy. The missing value was imputed by trying a grid of 0-150% NCE in 5% steps and keeping the best-matching value as a pseudo-label. — [Wild paper](https://arxiv.org/html/2606.19624v1)
  - "MIST vDiffMS" is called an "erroneous MIST (vDiffMS) checkpoint". The authors tie it to a batched-inference padding-mask bug and "cannot reproduce this inflation from the documented training recipe". In Table 4, MIST+MolForge scores 31.75 with batch size 24 and 10.73 once corrected. — [Wild paper](https://arxiv.org/html/2606.19624v1)
- **Spectrum-blind baselines.** Re-ordering candidates by PubChem CID deposition count, without using the spectrum, gives **49.98% hit@1 (48.72-51.20)**. Its hit@5 is 54.13, hit@20 is 61.04 and MCES@1 is 7.43. The row sits in the "Exploiting other structure biases (spectrum-blind stress test)" block, and the paper does not say whether it uses the formula or mass track. Ranking by number of chiral atoms gives 4.88. — [Wild paper](https://arxiv.org/html/2606.19624v1)
- **Canonicalization artifacts.** Ground-truth SMILES kept repository formatting while decoys were RDKit-canonicalized, so a model could spot the true answer from its string format. Inflated vs corrected hit@1:
  - DreaMS + ChemBERTa alignment: 82.41 → 6.70.
  - ChemFormer two-stage retrieval: 63.89 → 7.60.
  - ChemBERTa SMILES classifier: 99.66 → 8.2.

  MassSpecGym v1.5 applies uniform RDKit canonicalization by default. The paper counts problems in "at least 17 of 26 papers"; elsewhere it says 34 papers, so its own counts disagree. — [Wild paper](https://arxiv.org/html/2606.19624v1)
- **Mass track, Table 2:**
  - Random: 0.43. Random with ground-truth formula filtering: 12.98.
  - MIST with MIST-CF top-1 formula: 26.64.
  - MIST with ground-truth formula: 51.45.

  The paper recommends reporting ground-truth-formula results in the formula track. — [Wild paper](https://arxiv.org/html/2606.19624v1)
- The paper notes that ground-truth test molecules are "predominantly well-characterized natural products and common metabolites". — [Wild paper](https://arxiv.org/html/2606.19624v1)
- **Recommended evaluation practice:**
  - Match by 14-character InChIKey.
  - Use 2048-bit ECFP4 for Tanimoto.
  - Use MCES with threshold 15.
  - Report 99.9% bootstrap CIs.
  - Before claiming generalization, exclude exact 2D InChIKey matches from pretraining, plus analogs with Tanimoto ≥0.7 or MCES <10.
  - Check that performance drops when the spectrum is masked.

  — [Wild paper](https://arxiv.org/html/2606.19624v1)

**MIST encoder in FRIGID [NEW]**
- The FRIGID README describes the revised MassSpecGym MIST encoder, "MIST 4M-aug". It is trained on the experimental training split plus GLACIER-simulated spectra for the 4 million official MassSpecGym molecules.
- The README also says the earlier MIST version selected its synthetic PubChem spectra using test-set formulae, and that the revised encoders replace it. — [FRIGID README](https://raw.githubusercontent.com/coleygroup/FRIGID/main/README.md)
- FRIGID itself was published at ICML 2026 (PMLR v306). — [PMLR](https://proceedings.mlr.press/v306/bohde26a.html)

**Contrastive and embedding models**
- FLARE [NEW; bioRxiv 28 Jan 2026, preprint, also on PMC]. FLARE's own Table 1:

  | Model | Mass rank@1 | Formula rank@1 | Formula rank@5 | Formula rank@20 | Formula MCES@1 |
  |---|---|---|---|---|---|
  | FLARE | 43.15 | **22.66** | 50.00 | 75.15 | 9.00 |
  | MVP | 26.37 | 11.10 | | | |
  | JESTR | 15.13 | 11.85 | | | |
  | ESP | 10.71 | 11.05 | | | |
  | MIST | 14.64 | 9.57 | | | |

  — [FLARE, PMC12873900](https://pmc.ncbi.nlm.nih.gov/articles/PMC12873900/)
- MVP's formula-setting number conflicts between sources: 11.10 in FLARE's table vs 13.96 in the audit's Table 3. — [FLARE](https://pmc.ncbi.nlm.nih.gov/articles/PMC12873900/); contradicted by [Wild paper](https://arxiv.org/html/2606.19624v1)
- "On objective mismatch in molecular retrieval from tandem mass spectrometry" [NEW; arXiv 2602.16507, v2 9 Nov 2026, accepted at NeurIPS 2026] reports transformer fingerprint models, mean of 5 runs:
  - Bonus: BCE 12.98, focal 14.22, contrastive Fp-Cos 14.79, contrastive Emb-Cos **15.28**.
  - Mass: best is contrastive Fp-Cos at 18.50.

  — [Objective mismatch](https://arxiv.org/html/2602.16507v2)
- MSAlign [NEW; arXiv 2605.19752, v3 2 Nov 2026; code repo named "MSAlign-NeurIPS2026"; the arXiv page lists no venue] aligns frozen DreaMS and MolDeBERTa encoders. Results on the official MCES split, R@1 mean of 3 seeds:
  - MSAlign: 19.0.
  - MSAlign with 7-score fusion: 30.8.
  - Fusion plus "Filter (formula oracle)": 37.7.
  - The authors' re-runs of baselines: MIST 16.4, MVP 25.6, FLARE 28.4, JESTR 7.9.
  - On a formula-based *data split* (my reading of the table label; the paper also studies splitting strategies): MSAlign 47.5, fusion 58.2, fusion plus filter 60.4.
  - The fusion combines 4 alignment scores and 3 precursor-mass-error scores (σ ∈ {0.01, 0.1, 1} ppm), weighted to maximize validation R@1. — [MSAlign](https://arxiv.org/html/2605.19752v3)

**Withdrawn or invalid claims**
- SpecBridge (arXiv 2601.17204) fine-tuned DreaMS into frozen ChemBERTa space. v1 is dated 23 Jan 2026 and v2 27 Jan. v3 on 3 Mar 2026 **withdrew** the paper with the note "We have found a problem in the preprocessing/evaluation pipeline." — [SpecBridge arXiv](https://arxiv.org/abs/2601.17204)
- A search-engine summary of the withdrawn PDF quotes 84.7% Recall@1 vs 68.5% for "GLMR". I did not see this in a primary page. — [SpecBridge PDF (search result)](https://arxiv.org/pdf/2601.17204)
- "Separability Is Not Alignability" [NEW; arXiv 2610.37979, 27 Oct 2026, NeurIPS 2026 RPS workshop poster]. It re-audits aligned frozen encoders using encoders retrained without test-fold contamination. It reports that a candidate-based objective "rewards a spectrum-independent prior over the benchmark's decoys" and concludes that "simulated spectra surpass frozen geometry". The abstract page gives no numbers. — [arXiv abs](https://arxiv.org/abs/2610.37979); [NeurIPS page](https://neurips.cc/virtual/2026/174022)

**Not comparable to bonus retrieval**
- GEMS [NEW; arXiv 2610.23617, 16 Oct 2026, preprint] reports MassSpecGym Hit@1 30.22 and NPLIB1 29.64. Its search starts from the top same-formula PubChem isomers *after removing the target's InChIKey14 group*, so every correct answer needs at least one edit. — [GEMS](https://arxiv.org/html/2610.23617v1)

### Inferences
- For same-formula decisions, the published frontier is forward-model scoring: GLACIER 49.88 and ICEBERG 2.0 44.35 against FLARE 22.66 and JESTR 11.85. The other strong entry is a MIST encoder trained on GLACIER-simulated spectra of the whole candidate pool (53.76, with caveats). Both lines already resemble what the team's stack does (GLACIER-style scoring, simulated-spectrum training). The literature does not offer a public model clearly above roughly 50% bonus hit@1.
- The spectrum-blind PubChem-order baseline (49.98) is about as strong as the best spectrum models. The team's popularity prior is therefore expected to carry a large share of the rank-1 signal. Fame bias can also hurt on panels; the team's memory records this.
- Candidate-set construction changes numbers by large factors. For MIST, the bonus result is 9.57, while ground-truth-formula filtering of mass candidates gives 51.45. MSAlign's "+Filter" rows (37.7) are therefore not comparable with bonus numbers.
- The jump from "MIST vMassSpecGym" (9.57) to "MIST vFRIGID" (53.76) is unexplained in the audit. The FRIGID README admits an earlier encoder used test-set formulae to select synthetic spectra. Until the revised encoder's bonus number is published, treat 53.76 as unverified.

### Gaps
- The live leaderboard site (massspecgym.onrender.com) was down. The repo CSVs have no entries after JESTR, so no "official" bonus entry for FLARE, GLACIER or ICEBERG 2.0 could be confirmed.
- I could not confirm which MIST revision produced 53.76, or a bonus number for the revised "MIST 4M-aug" encoder.
- The track (formula vs mass) of the 49.98% PubChem-order baseline is not stated.
- I found no MassSpecGym bonus numbers for DreaMS, LSM-MS2, MS-BART, FIORA or SCARF.
- I could not find primary text for GLMR's number.

## Q2. Which approaches specifically improve discrimination between structural isomers, and what rank-1 gains do they give as re-rankers on an existing candidate list?

### Takeaway
Measured rank-1 gains from adding one more scorer to a decent ranker are small: about 1-2 points hit@1. Examples are adding ICEBERG re-scoring of MIST's top 10, and contrastive (isomer-decoy) fine-tuning of a forward model on MassSpecGym. Bigger reported jumps come from three places:
- Changing the fingerprint model's training loss to a contrastive loss with candidate-set negatives: about +10 HR@1 on Enveda-180 with mass candidates, and about +2.3 on the MassSpecGym bonus.
- Validation-tuned fusion of several scores: about +11 R@1, though partly from mass-error scores that carry no signal inside a single formula.
- Contrastive fine-tuning of GLACIER on NIST'20: +13.5. The same step gives only +1.4 on the MassSpecGym bonus.

### Cited Findings
**1. Forward simulation vs fingerprint retrieval on the bonus setting.** GLACIER with CF scores 49.88, ICEBERG 2.0 44.35, MARASON 34.03 and FraGNNet 31.93. The fingerprint and contrastive models score MIST 9.57, JESTR 11.85 and FLARE 22.66. — [GLACIER](https://pmc.ncbi.nlm.nih.gov/articles/PMC13692681); [FLARE](https://pmc.ncbi.nlm.nih.gov/articles/PMC12873900/)

**2. Contrastive fine-tuning of forward models with isomer decoys**
- **ICEBERG 2.0 ablation** (NIST'20 random split, averaged over adducts, seed 1). Each step adds to the one before.

  | Step | Top-1 | Top-5 | Top-10 |
  |---|---|---|---|
  | Original ICEBERG | 0.203 | 0.617 | 0.765 |
  | + collision energy | 0.214 | | |
  | + entropy loss | 0.288 | | |
  | + contrastive fine-tune | 0.294 | 0.729 | 0.842 |
  | + ×2 batch | 0.307 | | |
  | + charge migration (final) | 0.335 | 0.774 | 0.892 |

  Contrastive fine-tuning alone adds +0.6 top-1. Top-5 for the entropy-loss step was 0.718. — [ICEBERG 2.0, PMC12154671](https://pmc.ncbi.nlm.nih.gov/articles/PMC12154671/)
- **ICEBERG 2.0 contrastive recipe:**
  - Negatives are half PubChem structures with the same formula and half single-step graph mutations.
  - Each step uses 1 positive and 3 negatives; 10 decoys per training sample were run through ICEBERG-Generate.
  - The loss is the entropy loss plus w·ReLU(−log d̄₁ + δ), where d̄₁ is a Sinkhorn soft-rank of the positive (w=1, δ=0.5, τ=0.05).
  - Training times reported: Generate 6.2 h, Score 9.2 h, fine-tuning 7.9 h. The hardware for these times was not captured. — [ICEBERG 2.0](https://pmc.ncbi.nlm.nih.gov/articles/PMC12154671/)
- **ICEBERG 2.0 headline retrieval** (NIST'20 [M+H]+, PubChem isomer candidates): random split top-1 40.0% (CI 39.2-40.8), up from 25.1%; scaffold split 33.5%, up from 22.9%. — [ICEBERG 2.0](https://pmc.ncbi.nlm.nih.gov/articles/PMC12154671/)
- **GLACIER without → with CF:**

  | Benchmark | Without CF | With CF | Change |
  |---|---|---|---|
  | NIST'20 random split | 0.390 | 0.525 | +13.5 |
  | NIST'20 scaffold split | 0.384 | 0.460 | +7.6 |
  | MassSpecGym formula | 48.49 | 49.88 | +1.4 |
  | MassSpecGym mass | 69.69 | 69.95 | +0.3 |

  — [GLACIER](https://pmc.ncbi.nlm.nih.gov/articles/PMC13692681)

**3. Hybrid re-ranking (fingerprint generator plus forward model)**
- In GEMS, ICEBERG spectral re-ranking of the top ten adds **+2.24** Hit@1 on NPLIB1 and **+1.38** on MassSpecGym.
- Ranking is the bottleneck. With MIST ranking, the target is in the search pool for 57.78% of NPLIB1 queries, but Hit@1 is only 29.64. On MassSpecGym the pool contains the target 46.88% of the time against 30.22 Hit@1.
- Ranking the same pools with the *exact* fingerprint raises Hit@1 to 56.66 (NPLIB1) and 45.12 (MassSpecGym). — [GEMS](https://arxiv.org/html/2610.23617v1)

**4. Loss choice for spectrum-to-fingerprint models**
- **Enveda-180** (equal-mass PubChem candidates, ±10 ppm, cap 256), transformer models, HR@1:

  | Loss | HR@1 | HR@20 |
  |---|---|---|
  | IoU | 43.14 | |
  | Cosine | 50.88 | |
  | BCE | 53.01 | 79.28 |
  | Focal | 57.30 | |
  | Contrastive Emb-MLP | 61.90 | |
  | Contrastive Emb-Cos | 63.05 | 92.98 |
  | Contrastive Fp-Cos | **63.11** | 89.97 |

  — [Objective mismatch](https://arxiv.org/html/2602.16507v2)
- Contrastive training lowers fingerprint Tanimoto accuracy. Fp-Cos reaches 4.64 on Enveda-180 against 32.49 for BCE. The authors call this a Pareto frontier between fingerprint accuracy and retrieval, and say "the best retrieval scores are obtained with contrastive losses". — [Objective mismatch](https://arxiv.org/html/2602.16507v2)
- Contrastive models on MassSpecGym are trained against the benchmark's candidate sets (equal-mass or equal-formula, capped at 256). The loss is top-1 cross-entropy over the candidate list. Best temperatures were τ=1/256 for Fp-Cos and 1/64 for Emb-Cos. — [Objective mismatch](https://arxiv.org/html/2602.16507v2)

**5. Score fusion.** MSAlign's convex fusion of 7 scores, with weights tuned on validation R@1, raises R@1 from 19.0 to 30.8 on the MCES split and from 47.5 to 58.2 on the formula data split. Adding a formula-oracle filter gives a further +6.9 and +2.2. — [MSAlign](https://arxiv.org/html/2605.19752v3)

**6. Fine-grained peak-atom alignment (FLARE)**
- How it works:
  - Peaks get subformula annotation (±20 ppm, MIST enumeration) and the top 60 peaks are kept.
  - The parent formula is added as an extra token with intensity 1.1; including it "empirically improved model performance".
  - Peak-node cosine similarities are max-pooled in both directions and trained with a symmetric contrastive loss.
- FLARE roughly doubles bonus hit@1 against JESTR and MVP (22.66 vs 11.85 and 11.10).
- The paper reports no ablations on hard or same-formula negatives. — [FLARE](https://pmc.ncbi.nlm.nih.gov/articles/PMC12873900/)

**7. Test-time search and generation**
- FRIGID uses ICEBERG-guided masking and regeneration at inference. It reports log-linear gains with inference compute and triples NPLIB1 top-1 exact match. — [FRIGID (PMLR)](https://proceedings.mlr.press/v306/bohde26a.html)
- Hit@1 numbers as reproduced in the GEMS tables:

  | Method | MassSpecGym | NPLIB1 |
  |---|---|---|
  | FRIGID | 18.29 | 25.03 |
  | MS-GPT (reproduction) | 23.23 | 21.05 |
  | FOAM (MassSpecGym only) | 1.50 (Hit@10 10.28) | |
  | GEMS | 30.22 | 29.64 |

  — [GEMS](https://arxiv.org/html/2610.23617v1)
- FOAM [NEW; arXiv 2602.07709, 7 Feb 2026, preprint] couples a formula-constrained graph genetic algorithm with spectral simulation. — [FOAM](https://arxiv.org/abs/2602.07709)

**8. Isomer claim with no numbers.** LSM-MS2 [arXiv 2510.26715, 30 Oct 2025] claims a "30%" accuracy improvement for "challenging isomeric compounds". The abstract gives no absolute figures and no open release was found. — [LSM-MS2](https://arxiv.org/abs/2510.26715)

### Inferences
- On a list where a forward model and a fingerprint model are already fused, the evidence predicts only about 1-2 hit@1 points from one more scorer of the same family. That matches the team's experience: the fine-tuned GLACIER/E1, MS2DeepScore and DreaMS heads all added nothing.
- Isomer-decoy contrastive fine-tuning helps a lot on NIST'20 (+7.6 to +13.5) but little on the MassSpecGym bonus (+1.4). The gain appears to depend on the dataset and candidate distribution. The team's own pairwise isomer-contrast loss on a held-out panel fits that pattern.
- The largest documented in-domain gain is on Enveda-180: contrastive candidate-list training over BCE fingerprints gives +10.1 HR@1. But it was measured with *equal-mass* candidates on drug-like held-out molecules, not same-formula natural-product isomers. The bonus analogue on MassSpecGym is only +2.3.
- MSAlign's fusion gain is partly mass-error scoring. Inside one formula every candidate has the same exact mass, so those three scores carry no information for the team's same-formula decisions.

### Gaps
- I found no paper that measures rank-1 gain from re-ranking a *strong fused* candidate list (forward model + fingerprint + popularity prior) with one more model.
- Appendix J.3 of GEMS (how ICEBERG and MIST scores were combined) was truncated.
- I found no 2025-2026 ablation that isolates same-formula hard negatives from random or in-batch negatives for fingerprint encoders.

## Q3. Evidence on timsTOF (QTOF) vs Orbitrap transfer, collision-energy handling, and natural-product performance (2025-2026)

### Takeaway
I found no 2025-2026 small-molecule study that measures timsTOF↔Orbitrap transfer for structure retrieval. The main forward-model papers either train on Orbitrap HCD only (ICEBERG 2.0) or report no instrument analysis (GLACIER, FIORA). Enveda-180 has now been used as a public retrieval benchmark (NeurIPS 2026). On it, models reach 53-63% HR@1, far above MassSpecGym, but only on drug-like held-out molecules. For natural products, NPLIB1 numbers exist only for generative and search methods, and the best is about 30% Hit@1.

### Cited Findings
**Enveda-180 as a benchmark**
- Version v1.0.0 with 184,330 molecules. The cited dataset paper is Krettler et al. 2026, "Enveda-180: generation of a large open multimodal ms/ms and ion mobility spectral library for drug-like small molecules".
- Splits use adaptive MCES clustering: 936,835 / 115,091 / 106,367 spectra over 149,054 / 17,969 / 17,307 molecules (train/val/test).
- Candidates are equal-mass PubChem compounds (±10 ppm, cap 256).
- The same architectures score 43-63 HR@1 on Enveda-180 against 9-18.5 on the MassSpecGym mass setting.
- The instrument is not stated in the visible text. — [Objective mismatch](https://arxiv.org/html/2602.16507v2)

**Instrument coverage in other models**
- ICEBERG 2.0 trains on NIST'20 Orbitrap HCD only (530,640 spectra, 25,541 molecules). QTOF spectra are excluded; the paper says the approach "can be extended" to them by retraining or fine-tuning. — [ICEBERG 2.0](https://pmc.ncbi.nlm.nih.gov/articles/PMC12154671/)
- FIORA takes instrument type as a covariate and collision energy as a continuous 0-100 eV input. NCE is converted to eV where possible, and spectra without a collision energy were excluded. It reports no dedicated cross-instrument evaluation. — [FIORA, PMC11889238](https://pmc.ncbi.nlm.nih.gov/articles/PMC11889238/)

**Collision-energy handling**
- ICEBERG 2.0 embeds eV with a 64-dimensional sinusoidal encoding and converts NCE with NCE × precursor m/z / 500. For stepped energies it simulates each energy and sums intensities. — [ICEBERG 2.0](https://pmc.ncbi.nlm.nih.gov/articles/PMC12154671/)
- GLACIER positionally encodes collision energy and one-hot encodes the adduct. It describes no handling for missing collision energies. — [GLACIER](https://pmc.ncbi.nlm.nih.gov/articles/PMC13692681)
- For ICEBERG retrieval on MassSpecGym, the audit imputed missing collision energies by scanning 0-150% NCE and keeping the best-matching value per query. About half the test set needed this. — [Wild paper](https://arxiv.org/html/2606.19624v1)

**Instrument-shift evidence from adjacent tasks**
- FIDDLE (formula prediction, Nature Communications 2025) ran same-instrument and cross-instrument validation between Q-TOF (MoNA) and Orbitrap (NIST23). This comes from a search-result summary; the per-direction numbers were not verified. — [FIDDLE](https://www.nature.com/articles/s41467-025-66060-9)
- For peptides, timsTOF and Orbitrap MS/MS spectra are described as considerably dissimilar, which motivates instrument-specific models. — [Nat Commun 2024, timsTOF peptides](https://www.nature.com/articles/s41467-024-48322-0)

**Natural products**
- **NPLIB1 Hit@1 / Hit@10**, as reported in GEMS Table 1:

  | Method | Hit@1 | Hit@10 |
  |---|---|---|
  | MIST+MolForge | 2.24 | 5.11 |
  | DiffMS | 8.34 | 15.44 |
  | FRIGID-base | 19.80 | 24.41 |
  | MS-GPT (reproduction) | 21.05 | 28.64 |
  | FRIGID | 25.03 | 33.37 |
  | GEMS | 29.64 | 50.81 |

  — [GEMS](https://arxiv.org/html/2610.23617v1)
- MassSpecGym test molecules are described as "predominantly well-characterized natural products and common metabolites". — [Wild paper](https://arxiv.org/html/2606.19624v1)
- FLARE's case study uses NPClassifier superclasses and HMDB/COCONUT candidates but reports no natural-product accuracy. — [FLARE](https://pmc.ncbi.nlm.nih.gov/articles/PMC12873900/)
- ICEBERG 2.0's withanolide case study relaxes the top-20 peak limit because these molecules fragment richly. — [ICEBERG 2.0](https://pmc.ncbi.nlm.nih.gov/articles/PMC12154671/)

### Inferences
- The step from Enveda-180 HR@1 (about 60) to the team's natural-product test is mainly a shift in *molecule population*: drug-like Enveda-180 vs natural products. It is not an instrument shift, because both are timsTOF. The literature gives no transfer correction to borrow.
- The audit's collision-energy imputation (best-fit NCE per query) is a test-time trick a forward-model scorer could reuse when timsTOF collision-energy metadata is missing or ramped. Whether it helps rank-1 was not isolated in any source.

### Gaps
- I found no paper that reports structure retrieval accuracy trained on QTOF/timsTOF and tested on Orbitrap, or the reverse, for small molecules.
- I found no MassSpecGym per-instrument breakdown for 2025-2026 models.
- I found no natural-product-specific bonus-retrieval benchmark.
- The instrument metadata of Enveda-180 is not stated in the objective-mismatch text read here.

## Q4. Training recipes that worked at about 1M spectra, and open models that could be fine-tuned on a Kaggle GPU in under about 30 GPU-hours

### Takeaway
The only published recipe already run on the team's own data scale and instrument is the objective-mismatch study. It is MIT-licensed and trained on 936,835 Enveda-180 spectra: a peak-token transformer, a 4096-bit Morgan fingerprint head, and top-1 cross-entropy against the candidate list. MSAlign (frozen DreaMS + MolDeBERTa, under 2 min/epoch on MassSpecGym) is the cheapest training option. The strongest bonus-setting encoder recipe is MIST trained on simulated spectra of the whole candidate pool (FRIGID's MIST 4M-aug). It requires bulk forward simulation first, and the team has already tried simulated-spectrum training without gain.

### Cited Findings
**Objective-mismatch recipe** — [Objective mismatch](https://arxiv.org/html/2602.16507v2)
- Architecture: transformer over peak tokens with sinusoidal m/z and intensity encodings, plus a binned-MLP variant. The output is a 4096-bit Morgan (r=2) fingerprint, σ(W·E(x)).
- Compute: each MassSpecGym model was trained on a single A100 with a 16-hour budget.
- Enveda-180 runs used the MassSpecGym hyperparameters with at most 20 epochs instead of 50.
- Code: [gdewael/ms-mole](https://github.com/gdewael/ms-mole), MIT licence per the GitHub API on 21 Nov 2026.

**MSAlign recipe**
- Frozen DreaMS spectrum encoder and frozen MolDeBERTa molecule encoder, with a lightweight alignment layer.
- Trains in under 2 minutes per epoch on MassSpecGym. Training data: MassSpecGym (231,104 pairs) and SpectraVerse (488,797 pairs).
- Code: [KrzakalaPaul/MSAlign-NeurIPS2026](https://github.com/KrzakalaPaul/MSAlign-NeurIPS2026), MIT per the GitHub API. — [MSAlign](https://arxiv.org/html/2605.19752v3)

**FRIGID's MIST encoders** — [FRIGID README](https://raw.githubusercontent.com/coleygroup/FRIGID/main/README.md)
- Model: FormulaTransformer over peak-formula pairs predicting 4096 Morgan bits.
- MassSpecGym "4M-aug" adds GLACIER-simulated spectra of the 4M official MassSpecGym molecules. NPLIB1 "2M-aug" uses 2M sampled PubChem molecules.
- Weights are on Zenodo record 23303289 (noaug and aug variants). Training code is in coleygroup/MIST.
- The audit describes MIST encoders trained on 194,119 MassSpecGym training pairs, with synthetic pairs mixed in at frac_orig = 0.08. — [Wild paper](https://arxiv.org/html/2606.19624v1)

**FLARE recipe** — [FLARE](https://pmc.ncbi.nlm.nih.gov/articles/PMC12873900/)
- Top-60 subformula-annotated peaks, transformer, GCN over atoms, symmetric peak-atom contrastive loss.
- Training data is implied to be the MassSpecGym training and validation sets.
- Parameter count, training time and GPU are given only in supplement Table S2, which was not read.

**ICEBERG 2.0 and GLACIER (forward models, code in ms-pred, MIT)**
- ICEBERG 2.0 training: Generate 6.2 h, Score 9.2 h, contrastive fine-tune 7.9 h. Hardware not captured. — [ICEBERG 2.0](https://pmc.ncbi.nlm.nih.gov/articles/PMC12154671/)
- GLACIER inference: 1.3 ms/spectrum (368.7 spectra/s/GPU on 2×A5000), against 10.8 ms for ICEBERG 2.0. — [GLACIER](https://pmc.ncbi.nlm.nih.gov/articles/PMC13692681)

**Large pretraining (not feasible in the team's budget)**
- GEMS pretrains on 125M same-formula edit examples sampled from 986,681,148 mined pairs. — [GEMS](https://arxiv.org/html/2610.23617v1)
- FRIGID-base pretrains on up to 230M structures with batch 2048 for 500k steps. — [FRIGID README](https://raw.githubusercontent.com/coleygroup/FRIGID/main/README.md)

**Multi-spectrum aggregation per molecule**
- MVP preprocesses "consensus spectra" per molecule; the method is not described in the README. — [MVP repo](https://github.com/HassounLab/MVP)
- ICEBERG 2.0 sums simulated intensities across stepped energies. — [ICEBERG 2.0](https://pmc.ncbi.nlm.nih.gov/articles/PMC12154671/)

### Inferences
- ms-mole is the closest public recipe to the team's setting: same dataset, 4096-bit fingerprints, candidate-list cross-entropy. Its published Enveda-180 head-to-head is exactly what the team needs as a reference point. It is one of the few levers with documented in-domain gains (+10 HR@1 over BCE). The caveats are equal-mass candidates and a drug-like test set.
- The team's failed pairwise isomer-contrast model differs from ms-mole in loss form: pairwise rather than list-wise cross-entropy over the candidate list. This distinction is not tested in any source found.
- 16 A100-hours for MassSpecGym-scale training would probably exceed 30 T4-hours at Enveda-180 scale. That is an inference: no T4 timing is published, and the speed ratio depends on the workload.

### Gaps
- No source reports T4/P100 training times for any of these models.
- No source reports hard same-formula negatives vs in-batch negatives at 1M-spectrum scale.
- I found no 2025-2026 study of per-molecule multi-spectrum aggregation (merging collision energies or replicates) for retrieval accuracy.

## Q5. Per-model availability: GitHub, licence, weights, training data (NIST flag), inference cost

### Takeaway
All main open forward models (ICEBERG, ICEBERG 2.0 code, MARASON, GLACIER) live in coleygroup/ms-pred under MIT. Usable non-NIST checkpoints exist for MassSpecGym and NPLIB1: the FRIGID Zenodo archive and the MassSpecGym-compatible ICEBERG release. These NIST-trained weights are banned: ICEBERG 2.0 and GLACIER NIST'20 models, and default FIORA (NIST'17). Several 2026 models either have no licence on the repo (MVP, the FLARE HF Space) or have no code released yet (GEMS). Others are closed or not open source (LSM-MS2, MolSpecFlow) or were withdrawn (SpecBridge).

### Cited Findings
Repository licences come from the GitHub API on 21 Nov 2026. A "No (licence) file detected" result means the API reported none.

| Model / resource | Code / licence | Weights | Training data (NIST?) | Inference cost | Status |
|---|---|---|---|---|---|
| ICEBERG / ICEBERG 2.0 / MARASON / GLACIER | [coleygroup/ms-pred](https://github.com/coleygroup/ms-pred): MIT, pushed 2026-11-03 | ICEBERG 2.0 NIST'20 weights only "to those with a license" (**NIST: banned**) ([ICEBERG 2.0](https://pmc.ncbi.nlm.nih.gov/articles/PMC12154671/)). MassSpecGym-compatible ICEBERG weights announced 27 Oct 2025 ([MassSpecGym README](https://github.com/pluskal-lab/MassSpecGym)). GLACIER weights not mentioned in the paper ([GLACIER](https://pmc.ncbi.nlm.nih.gov/articles/PMC13692681)). | ICEBERG 2.0: NIST'20 Orbitrap HCD. GLACIER: NIST'20 and MassSpecGym models trained separately | GLACIER 1.3 ms/spectrum; ICEBERG 2.0 10.8 ms (A5000) ([GLACIER](https://pmc.ncbi.nlm.nih.gov/articles/PMC13692681)). ICEBERG CPU 0.64 s/spectrum ([FIORA](https://pmc.ncbi.nlm.nih.gov/articles/PMC11889238/)) | ICEBERG 2.0 bioRxiv Jun 2025, preprint. MARASON ICML 2025 ([arXiv](https://arxiv.org/abs/2502.17874)). GLACIER preprint Oct 2026 |
| FRIGID (+ MIST encoders, ICEBERG ckpts) | [coleygroup/FRIGID](https://raw.githubusercontent.com/coleygroup/FRIGID/main/README.md): README says Apache-2.0 (in `LICENSE/license_code.txt`; API detects none) | Zenodo 23543494 (decoder + 4 ICEBERG ckpts for CANOPUS/MassSpecGym). Zenodo 23303289 (MIST noaug/aug) | Benchmark training splits only; NIST not mentioned | FRIGID-base 6.58 s/spectrum; 10 refinement rounds 41.3 s (6000 Ada) | ICML 2026 ([PMLR](https://proceedings.mlr.press/v306/bohde26a.html)) |
| MIST | [coleygroup/mist](https://github.com/coleygroup/mist): MIT, pushed 2026-10-21. [samgoldman97/mist](https://github.com/samgoldman97/mist): MIT | See FRIGID Zenodo 23303289 | MassSpecGym / NPLIB1 (+ simulated) | n/a | 2023 model; revised encoders 2026 |
| DiffMS | [coleygroup/DiffMS](https://github.com/coleygroup/DiffMS): MIT | not checked | not checked | 131.2 s/spectrum (per FRIGID README) | |
| DreaMS | [pluskal-lab/DreaMS](https://github.com/pluskal-lab/DreaMS): MIT, pushed 2026-06-05 | not re-checked here | Pretraining on unlabeled public spectra (not re-verified here) | n/a | Nat Biotech 2025 (not re-verified here) |
| JESTR | [HassounLab/JESTR1](https://github.com/HassounLab/JESTR1): MIT, pushed 2026-05-08 | not checked | MassSpecGym | n/a | arXiv 2411.14464 ([CSV](https://raw.githubusercontent.com/pluskal-lab/MassSpecGym/main/results/retrieval.csv)) |
| MVP | [HassounLab/MVP](https://github.com/HassounLab/MVP): **no licence** stated or detected | README says a pretrained model exists; no link found | MassSpecGym | n/a | Anal Chem 2026 (per [Wild](https://arxiv.org/html/2606.19624v1) citation) |
| FLARE [NEW] | [HF Space HassounLab/FLARE](https://huggingface.co/spaces/HassounLab/FLARE): code + pretrained models; licence not stated ([FLARE](https://pmc.ncbi.nlm.nih.gov/articles/PMC12873900/)) | HF Space | MassSpecGym (implied); NIST23 used only as case-study candidates | not reported | bioRxiv 28 Jan 2026, preprint |
| ms-mole (objective mismatch) [NEW] | [gdewael/ms-mole](https://github.com/gdewael/ms-mole): MIT, pushed 2026-11-09 | not checked | MassSpecGym, Enveda-180 | A100 16 h training budget (MassSpecGym) | NeurIPS 2026 |
| MSAlign [NEW] | [KrzakalaPaul/MSAlign-NeurIPS2026](https://github.com/KrzakalaPaul/MSAlign-NeurIPS2026): MIT, pushed 2026-11-06 | relies on DreaMS + MolDeBERTa | MassSpecGym, SpectraVerse; NIST not mentioned | under 2 min/epoch training | arXiv v3 Nov 2026 |
| FIORA | [BAMeScience/fiora](https://github.com/BAMeScience/fiora): MIT | FIORA-OS (MSnLib only) weights on GitHub. Default model trained on NIST'17 + MS-DIAL (**NIST: banned**) | see left | GPU 0.03 s/spectrum; CPU 0.92 s ([FIORA](https://pmc.ncbi.nlm.nih.gov/articles/PMC11889238/)) | Nat Commun, 7 Mar 2025 |
| GEMS [NEW] | code "will be released upon publication" | none yet | PubChem isomers + NPLIB1/MassSpecGym training; NIST not mentioned | about 3.3 min end-to-end on NPLIB1 (vs 26.2 h for the authors' FRIGID run) | arXiv 16 Oct 2026, preprint ([GEMS](https://arxiv.org/html/2610.23617v1)) |
| MolSpecFlow [NEW] | "not open source" per [GLACIER](https://pmc.ncbi.nlm.nih.gov/articles/PMC13692681) | none | n/a | n/a | bioRxiv Jan 2026 ([bioRxiv](https://www.biorxiv.org/content/10.64898/2026.01.28.702438v1.full)) |
| LSM-MS2 | no release found; paper is CC BY-NC-ND | none found | "millions of spectra", sources not named | n/a | arXiv 30 Oct 2025 ([arXiv](https://arxiv.org/abs/2510.26715)) |
| SpecBridge | repo HassounLab/SpecBridge not found (API 404) | none | n/a | n/a | **Withdrawn** 3 Mar 2026 ([arXiv](https://arxiv.org/abs/2601.17204)) |
| MolForge (used in MIST+MolForge) | [knu-lcbc/molforge](https://github.com/knu-lcbc/molforge): NOASSERTION | n/a | n/a | n/a | |
| MassSpecGym data/code | [pluskal-lab/MassSpecGym](https://github.com/pluskal-lab/MassSpecGym): MIT | n/a | n/a | n/a | v1.5 adds uniform canonicalization ([Wild](https://arxiv.org/html/2606.19624v1)) |

### Inferences
- These offline-usable, NIST-free assets have public training code, which meets the host's reproducibility rule:
  - ms-pred forward models retrained on non-NIST data, or the MassSpecGym/CANOPUS ICEBERG checkpoints in FRIGID's Zenodo archive.
  - FRIGID's MIST encoders.
  - FIORA-OS.
  - ms-mole and MSAlign (MIT).
- MVP and the FLARE HF Space carry no stated code licence, which is a compliance risk for a winner-licence requirement.
- GLACIER's speed (1.3 ms/spectrum) means scoring 25 same-formula candidates per test spectrum is cheap on a T4. Inference cost is not the constraint for forward-model re-ranking; model quality is.

### Gaps
- FraGNNet's official repository could not be found under the two names tried; its licence and weights are unverified.
- DreaMS checkpoint training data and download location were not re-verified here. A NIST check is needed for any DreaMS fine-tuned checkpoint, not only the pretrained one.
- The source libraries behind MassSpecGym and NPLIB1 (to confirm they contain no NIST) were not re-verified in this session.
- GLACIER weight availability, the MassSpecGym-compatible ICEBERG checkpoint location, and the T4 throughput of any model are not stated in the sources read.
