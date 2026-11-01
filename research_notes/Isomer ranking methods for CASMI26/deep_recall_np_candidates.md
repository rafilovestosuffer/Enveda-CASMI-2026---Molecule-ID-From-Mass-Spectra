# Deep recall for natural-product MS/MS identification: two-stage retrieval, candidate databases, formula errors, analog strategies (2023 - Nov 2026)

Scope note: about 18 search/fetch calls were made. Several primary pages (bioRxiv PDFs, PMC, ChemRxiv) returned HTTP 403 or a CAPTCHA, so some numbers come only from search-result snippets. Those are marked [snippet-only]. Anything from background knowledge that could not be re-opened in this session is marked [unverified] and must be checked before use. No kaggle.com page was fetched.

NIST flag legend: [NIST-TRAINED] = the reported model or checkpoint was trained on NIST20, which disqualifies it for the user. [NIST-free] = training data stated as non-NIST. [NIST-status unknown] = not stated in what was read.

## Q1. Two-stage retrieval and recall of the true structure at top 25 vs top 100 / 500 / full window (PubChem formula or mass windows); does deeper forward-model or fingerprint re-scoring help hit@1?

### Takeaway
Published benchmarks almost never report a recall-vs-k curve for k = 100-1000 on full PubChem formula windows. What exists: rank@1/5/20 on full PubChem formula windows (average about 2,200 candidates per query on NPLIB1; JESTR paper) and hit@1/5/20 on windows capped at 256 candidates (MassSpecGym). On full PubChem formula windows, the best fingerprint/embedding rankers place the true structure in the top 20 for about 80-96% of NPLIB1 queries, but top-1 stays at about 28-46%. So a deep first stage loses little recall by k = 20-100, and the hard part is the top-1 ordering. I found no published curve showing that forward-model re-scoring of a deeper top-k (k = 100-1000) raises hit@1 monotonically. The one forward-model ranker with NPLIB1 numbers (ESP) is weaker than fingerprint and embedding rankers, so deeper forward-model re-scoring has no published evidence of a hit@1 gain and can add false positives.

### Cited Findings
**MassSpecGym (NeurIPS 2024 Datasets and Benchmarks; arXiv 2410.23326v3), [NIST-free]: sources are MoNA, MassBank, GNPS and in-house MSnLib; NIST is mentioned only as unavailable for ML due to licensing.**
- Candidate sets: at most 256 per query. Same-mass candidates (or same-formula candidates for the bonus task) are drawn in order from about 1M natural/environmental molecules, then 4M diverse molecules, then PubChem's 118M molecules, until 256 is reached. If more matches exist, 256 are sampled at random. — [MassSpecGym arXiv HTML](https://arxiv.org/html/2410.23326v3)
- Data: about 231k spectra of about 29k unique molecules. About 10k molecules (33%) come from MSnLib. The split clusters molecules by MCES distance, with no cross-fold pairs at MCES < 10. — [MassSpecGym](https://arxiv.org/html/2410.23326v3)
- Retrieval, mass-based candidates (HR@1 / HR@5 / HR@20 in %, MCES@1 lower is better): Random 0.37 / 2.01 / 8.22 / 30.81; DeepSets 1.47 / 6.21 / 19.23 / 25.11; Fingerprint FFN 2.54 / 7.59 / 20.00 / 24.66; DeepSets + Fourier 5.24 / 12.58 / 28.21 / 22.13; **MIST 14.64 / 34.87 / 59.15 / 15.37**. — [MassSpecGym Table 5](https://arxiv.org/html/2410.23326v3)
- Retrieval, formula-based ("bonus") candidates: Random 3.06 / 11.35 / 27.74 / 13.87; Fingerprint FFN 5.09 / 14.69 / 31.97 / 14.94; **MIST 9.57 / 22.11 / 41.12 / 12.75**. Formula windows are harder than mass windows for MIST (HR@20 41.12 vs 59.15): same-formula decoys are all isomers. — [MassSpecGym Table 5](https://arxiv.org/html/2410.23326v3)
- De novo generation: top-1 and top-10 exact accuracy are 0.00 for every baseline. The best top-10 MCES is about 21.8 (SELFIES Transformer, 21.84). — [MassSpecGym Table 3](https://arxiv.org/html/2410.23326v3)

**JESTR (Kalia, Hassoun et al.; arXiv 2411.14464; Bioinformatics 2025, PMID 40574677): full PubChem formula windows.**
- Candidates: all PubChem molecules with the target's formula. NPLIB1 test targets average 2,274 candidates (max 25,929). Training targets average 2,220 (max 44,374). — [JESTR arXiv HTML](https://arxiv.org/html/2411.14464v1)
- NPLIB1 rank@1 / @5 / @20 (%): ESP 23.7 / 44.7 / 60.2; MIST 27.9 / 62.4 / 82.1; **JESTR (with regularization) 45.8 / 81.5 / 95.8**; JESTR without regularization 41.1 / 81.1 / 96.1. — [JESTR Table 2](https://arxiv.org/html/2411.14464v1)
- NIST2020 rank@1 / @5 / @20: ESP 20.5 / 30.1 / 48.8; MIST 21.0 / 57.4 / 78.8; JESTR 38.6 / 59.6 / 81.0. **[NIST-TRAINED]**: each model is trained per dataset, so the NIST2020 rows are NIST-trained models. — [JESTR](https://arxiv.org/html/2411.14464v1)
- MoNA rank@1 / @5 / @20: ESP 19.4 / 38.4 / 53.0; MIST 32.3 / 52.9 / 75.3; JESTR 26.6 / 64.2 / 91.2. On MoNA, JESTR wins at depth but loses to MIST at top-1. — [JESTR](https://arxiv.org/html/2411.14464v1)
- Regularization with about 77M extra PubChem candidates (hard negatives sorted by Tanimoto to the target) mostly moves targets into rank 1 (41.1 to 45.8 on NPLIB1). Rank@20 drops 0.3 points. — [JESTR](https://arxiv.org/html/2411.14464v1)
- The paper does not analyse rank vs candidate-set size. — [JESTR](https://arxiv.org/html/2411.14464v1)
- ESP (forward-type spectral prediction ranker, Bioinformatics 2024, btae490): the ESP paper itself states that ranking results depend on the size and composition of the NPLIB1 training/test data, and that ESP does not beat MIST in cosine similarity or top rank in one comparison. [snippet-only] — [ESP Bioinformatics PDF](https://academic.oup.com/bioinformatics/article-pdf/doi/10.1093/bioinformatics/btae490/58914502/btae490.pdf)

**ICEBERG / forward fragmentation models.**
- A 2025 bioRxiv paper ("Neural Spectral Prediction for Structure Elucidation with Tandem Mass Spectrometry", 10.1101/2025.05.28.656653) reports that its ICEBERG-based improvements raise top-1 annotation accuracy on the NIST'20 benchmark from 25% to 40%, and that it beats SIRIUS on that task. It also runs PubChem-candidate retrieval, but no numbers for that setting were readable. **[NIST-TRAINED]**. The PDF returned 403. [snippet-only] — [bioRxiv 2025.05.28.656653](https://www.biorxiv.org/content/10.1101/2025.05.28.656653.full.pdf)
- A FraGNNet comparison on the NIST 2020 [M+H]+ subset lists ICEBERG at about 0.251 top-1 / 0.850 top-10, and about 0.270 / 0.877 with collision energy. One table cell was garbled in the snippet. **[NIST-TRAINED]**, [snippet-only]. — [arXiv 2502.17874 (snippet)](https://arxiv.org/pdf/2502.17874)
- ICEBERG's public "PubChem Atlas" lists 91,424,208 unique PubChem structures with predicted spectra. Which checkpoint generated it is [NIST-status unknown]; the ICEBERG paper's headline model is trained on NIST20 [unverified]. — [ICEBERG Spectrum Retrieval](https://iceberg-ms.mit.edu/)
- The SCARF/prefix-tree paper (arXiv 2303.06470) benchmarks retrieval on NIST20 and NPLIB1, with top-k tables in its appendix. The NPLIB1 values were not readable in the snippet. In the original ICEBERG/SCARF papers, retrieval used small isomer sets (about 50 PubChem isomers per query) [unverified], not full windows. — [arXiv 2303.06470](https://arxiv.org/pdf/2303.06470)
- One retrieval-then-refine pipeline was found: a contrastive model retrieves top candidates, a generative model refines structures, and the refined structures re-rank the candidates by molecular similarity. No hit@1 curve vs k was found in the snippet. — [arXiv 2502.17874](https://arxiv.org/pdf/2502.17874)

**Formula-error propagation in a generate-and-rank setting (arXiv 2601.00941, Jan 2026).** DiffMS with 20 structures for each of the top-5 MIST-CF formulas (up to 100 candidates) reaches top-5 0.662 on NIST, vs 0.664 with the oracle formula. On MoNA it is 0.630 vs 0.634. Structure top-1 is not reported. These retrained models are **[NIST-TRAINED]** on the NIST rows. — [Che, Du, Xu 2026](https://arxiv.org/html/2601.00941)

### Inferences
- On full PubChem formula windows (about 2,000+ candidates), a strong first-stage ranker already holds about 82% (MIST) to 96% (JESTR) of true structures in its top 20 on NPLIB1. Going from k = 25 to k = 100-500 can only add the remaining 4-18%, and no paper quantifies that tail. A k = 100-500 rescoring stage is mainly a top-1 ordering problem, not a recall problem, on NPLIB1-like data.
- MassSpecGym's MCES-disjoint split is harsher than NPLIB1: MIST HR@20 is 41% on formula windows of at most 256. On a novel-molecule NP test, expect much lower recall at small k, so extending k matters more there.
- Hard-negative training on near-isomers (JESTR regularization) moved targets into rank 1 more than it changed rank@20. This is the published evidence that isomer-aware training, not deeper k, drives hit@1.
- Forward-model ranking (ESP) scored below fingerprint/embedding rankers on NPLIB1 at every k. Adding a forward-model score to deeper candidates can promote isomer decoys unless it is fused with the first-stage score. This is an inference: no published false-positive-vs-k curve was found.

### Gaps
- No published recall@k curve at k = 25 / 100 / 500 / full window for PubChem formula windows on NP test sets was found. The JESTR and MassSpecGym codebases could produce it, but the papers report only @1/@5/@20.
- No ICEBERG, GLACIER or CFM-ID top-k re-scoring curve with hit@1 vs k on NIST-free data was found. GLACIER: no primary paper was located in this session.
- The ICEBERG NPLIB1 retrieval numbers and the 2025 bioRxiv PubChem-retrieval numbers could not be read (403).
- SIRIUS 6 / CSI:FingerID COSMIC structure top-1 on NP sets was not re-checked in this session [unverified]. Note that CSI:FingerID's training data include licensed libraries; it may include NIST-derived spectra [unverified] and needs a check before use.

## Q2. Candidate-database choices for natural products and their coverage of LC-MS-detected plant NPs

### Takeaway
COCONUT 2.0 (NAR 2025) is the largest open NP structure set: its Zenodo release lists 695,133 molecules from 63 collections and 53,092 organisms. LOTUS is smaller but every structure has a documented producing organism. PubChem (118M in MassSpecGym's count, 91.4M in ICEBERG's atlas) is the recall ceiling. I found no 2023-2026 benchmark that measures what fraction of LC-MS-detected plant NP features each database covers. The only coverage numbers found are for compound-family (subnetwork) annotation (SNAP-MS) and for MassSpecGym's candidate-tier design.

### Cited Findings
- COCONUT 2.0: Chandrasekhar ... Steinbeck, Nucleic Acids Res. 2025; 53(D1): D634-D643, doi 10.1093/nar/gkae1063. Rewritten web app, newly assembled and curated data, community submissions and curation. — [PMC11701633](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11701633/) (PMC returned a CAPTCHA; bibliographic data from the search snippet)
- COCONUT 2.0 complete-database release: 695,133 molecules, 63 collections, 53,092 unique organisms. Per-source examples: FoodDB 70,385; InterBioScreen 68,372; Marine Natural Products 14,220. The paper's own "unique structures" count was not seen. [snippet-only] — [Zenodo 13897048](https://zenodo.org/records/13897048)
- COCONUT 1 (2021): only 31.5% of compounds have at least one organism taxon, and 16.6% have a literature reference. — [COCONUT online, J Cheminform 2021](https://link.springer.com/article/10.1186/s13321-020-00478-9)
- LOTUS: every NP structure is linked to at least one documented producing organism. The authors call COCONUT and LOTUS complementary (like TrEMBL and SwissProt). LOTUS data are integrated into PubChem. — [LOTUS, eLife (PMC9135406)](https://pmc.ncbi.nlm.nih.gov/articles/PMC9135406/); [eLife 70780](https://elifesciences.org/articles/70780). LOTUS size of about 750k referenced structure-organism pairs and about 270k unique structures: [unverified], not re-read in this session.
- SNAP-MS compound-family annotation reported coverage of 59% with the COCONUT database and 77% for NPAtlas-relevant subnetworks, but 26% for in-house extract libraries. This measures molecular-networking subnetwork annotation, not exact-structure presence. [snippet-only] — [Nature Communications 2023, s41467-022-35734-z](https://www.nature.com/articles/s41467-022-35734-z)
- MassSpecGym's candidate pool is tiered: about 1M natural/environmental molecules first, then 4M diverse molecules, then PubChem 118M. MSnLib supplies about 33% of its molecules. — [MassSpecGym](https://arxiv.org/html/2410.23326v3)
- PubChem scale in ICEBERG's atlas: 91,424,208 unique structures. — [ICEBERG atlas](https://iceberg-ms.mit.edu/)

### Inferences
- For a plant-NP test set, an NP-only window (COCONUT, about 0.7M) cuts the number of decoys per formula by orders of magnitude compared with PubChem (about 91-118M), which raises hit@1. The cost is lost recall for any target not in COCONUT/LOTUS. With no published coverage rate, the safe design is a tiered window (NP set first, then PubChem fill), as MassSpecGym does, plus an NP-membership prior rather than a hard filter.
- The 26% figure for in-house extract libraries (vs 59-77% for literature-backed compound sets) suggests that real extracts contain many structures absent from curated NP databases [inference from a subnetwork-level metric].

### Gaps
- No 2023-2026 paper was found that reports the exact-structure coverage of COCONUT 2.0, LOTUS, NPAtlas (v2024), PubChemLite or full PubChem on an LC-MS plant-NP test set.
- Exact sizes of NPAtlas 2024 and PubChemLite (current release) were not checked.
- MSnLib (Nat Methods 2025?) size and structure overlap with COCONUT were not checked [unverified].
- Biotransformation-expanded libraries (BioTransformer 3.0, MINE, SMIRKS enumeration): no 2023-2026 recall numbers for NP MS/MS identification were found in this session. Search not completed: tool-call budget.

## Q3. Formula and adduct annotation errors as a source of misses (SIRIUS/ZODIAC, BUDDY, MIST-CF, FIDDLE)

### Takeaway
Formula top-1 accuracy from MS/MS alone is far from solved on library benchmarks (SIRIUS 0.284 on NIST and 0.193 on MoNA top-1 across all adducts in a 2026 benchmark). It is much higher for [M+H]+ (top-5 0.94 on NIST for SIRIUS) and collapses for in-source loss and multi-Na adducts. Top-5 formula hedging recovers almost all structure accuracy lost to formula errors (0.662 vs 0.664 oracle). Formula/adduct errors therefore matter mostly when a pipeline commits to the top-1 formula, and for non-[M+H]+ adducts. I found no timsTOF-specific error rate at 5-10 ppm.

### Cited Findings
- Benchmark: Che, Du, Xu, "Comparative Analysis of Formula and Structure Prediction from Tandem Mass Spectra", arXiv 2601.00941 (2 Jan 2026). — [arXiv HTML](https://arxiv.org/html/2601.00941)
  - Formula top-1 / top-5 / top-10, all adducts: NIST SIRIUS 0.284 / 0.758 / 0.825; NIST MIST-CF (pretrained on NPLIB1) 0.296 / 0.685 / 0.727; NIST MIST-CF (retrained on NIST, **[NIST-TRAINED]**) 0.378 / 0.503 / 0.622; MoNA SIRIUS 0.193 / 0.435 / 0.500; MoNA MIST-CF pretrained 0.402 / 0.655 / 0.744; MoNA MIST-CF retrained on MoNA 0.744 / 0.892 / 0.915.
  - Top-5 by adduct (SIRIUS / MIST-CF pretrained / retrained): [M+H]+ NIST 0.940 / 0.970 / 0.990, MoNA 0.730 / 0.869 / 0.869; [M+Na]+ NIST 0.750 / 0.840 / 0.950, MoNA 0.520 / 0.780 / 0.930; [M+H-H2O]+ NIST 0.950 / 0.850 / 0.160; [M-H+2Na]+ NIST 0.176 / 0.000 / 0.143.
  - Propagation: DiffMS top-5 structure accuracy with the MIST-CF top-5 formulas is 0.662 vs 0.664 oracle (NIST), and 0.630 vs 0.634 (MoNA).
  - Dataset sizes: NIST 86,435 spectra / 19,511 molecules; MoNA 76,196 spectra / 11,894 molecules.
  - No BUDDY results, no per-ppm or per-instrument breakdown.
- BUDDY: Xing, Shen, Xu et al., Nature Methods 20, 881-890 (2023), doi 10.1038/s41592-023-01850-x. It is bottom-up: it prioritises candidate formulas that explain the MS/MS in a chemically feasible way, while SIRIUS is top-down (MS1-derived candidates first, MS/MS explanation last). msbuddy is Apache-2.0 per its docs (PyPI lists MIT; the two sources conflict). Accuracy numbers were not retrieved. — [BUDDY preprint](https://www.biorxiv.org/content/10.1101/2022.08.03.502704.full.pdf); [msbuddy docs](https://msbuddy.readthedocs.io/en/stable/)
- FIDDLE (Hong et al., Nature Communications 16, 2025): a deep model predicts the formula from binned MS/MS, a breadth-first refinement step generates candidates, and a second model scores them. It can take BUDDY and SIRIUS outputs (top-5 SIRIUS candidates) as inputs. The published accuracy figures were not retrieved; the bioRxiv PDF returned 403. Claims of ">90% top-1 on Orbitrap" appear only on third-party claudskills.com pages and are **unverified and not to be used**. — [FIDDLE bioRxiv](https://www.biorxiv.org/content/10.1101/2024.11.25.625316.full.pdf); [msfiddle docs](https://msfiddle.readthedocs.io/); [NSF PAR record](https://par.nsf.gov/biblio/10702306-fiddle-deep-learning-method-chemical-formulas-prediction-from-tandem-mass-spectra)
- MassSpecGym shows that a known formula narrows the window: Random HR@1 rises from 0.37% (mass window) to 3.06% (formula window). Because the decoys are then all isomers, MIST's HR@20 falls from 59.15% to 41.12%. — [MassSpecGym](https://arxiv.org/html/2410.23326v3)

### Inferences
- For [M+H]+ spectra, SIRIUS or MIST-CF top-5 already contains the true formula about 94-99% of the time on NIST-like data (lower on MoNA: 0.73-0.87). Keeping the top 3-5 formulas (or the full mass window) costs little and removes most formula-driven misses. A single committed formula would lose about 70% of cases at SIRIUS top-1 (0.284) in the all-adduct setting.
- The largest risk is adduct mis-assignment: [M+Na]+ top-5 drops to 0.52 (SIRIUS, MoNA), and multi-Na adducts are near 0. A mass window across plausible adducts is safer than a single-adduct formula window.

### Gaps
- No timsTOF-specific or 5-10 ppm formula error rate for NP spectra was found. The 2026 benchmark gives no per-ppm breakdown.
- ZODIAC (network-based formula re-ranking) 2023-2026 numbers were not retrieved. The original ZODIAC paper predates 2023 [unverified that it is still the latest].
- BUDDY and FIDDLE accuracy tables were not retrieved (primary PDFs blocked).
- Training data of SIRIUS formula scoring and MIST-CF pretrained weights: MIST-CF "pretrained on NPLIB1" is reported, and NPLIB1 is the CANOPUS public-library set, probably NIST-free [unverified].

## Q4. Analog / nearest-structure strategies when the exact structure is absent (MS2Query, FastEI, spectral-similarity analog search, MCES metrics)

### Takeaway
When the true structure is missing, analog search returns structurally similar, not identical, molecules. MS2Query gives reliable analogues for about 35% of query spectra at an average Tanimoto of 0.63 (vs 0.45 for modified cosine at the same recall). Under an exact-match MRR metric, analog hits score zero unless the analog is the scored structure. They help only through partial-credit metrics (MCES@1, Tanimoto) or by seeding candidate generation. MassSpecGym's MCES@1 shows how far the top-1 is from the truth (MIST 15.37 mass-based, 12.75 formula-based; random 30.81 / 13.87).

### Cited Findings
- MS2Query (de Jonge et al., Nature Communications 14, 1752, 2023; doi 10.1038/s41467-023-37446-4): it combines MS2DeepScore, Spec2Vec and precursor m/z, and a random forest re-ranks the top 2,000 MS2DeepScore library hits using five features. — [MS2Query PMC10060387](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10060387/); [Springer link](https://link.springer.com/10.1038/s41467-023-37446-4)
- At random-forest score threshold 0.633, recall is 35% on the analogue test set (exact matches removed), with average Tanimoto 0.63. Modified cosine at 35% recall gives average Tanimoto 0.45. For molecules above 600 Da without exact matches, the preprint reports average Tanimoto 0.85 at 63% recall. [snippet-only]; verify against the published version. — [MS2Query bioRxiv](https://www.biorxiv.org/content/10.1101/2022.07.22.501125.full.pdf); [PMC](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10060387/)
- MS2Query's default library models were trained on GNPS public spectra [unverified; likely NIST-free]. — (not re-checked)
- MCES-based evaluation: MassSpecGym reports MCES@1 (lower is better), as listed in Q1. De novo top-10 MCES is about 21.8 at best, with exact accuracy 0.00. — [MassSpecGym](https://arxiv.org/html/2410.23326v3)
- FastEI (EI-MS, 2023): not re-checked. It is an EI (GC-MS) method with NIST-derived training [unverified] and is not applicable to ESI MS/MS. **Flag as probable [NIST-TRAINED]**; exclude.

### Inferences
- Under an exact InChIKey MRR metric, analog search contributes only indirectly: (a) it finds a close library analog, then (b) candidates in the formula/mass window that are MCES- or Tanimoto-near that analog are up-weighted. The "fraction of points recovered" under MRR is therefore bounded by how often the true structure sits in the window near the analog. No paper reports this number.
- The MS2Query numbers (35% reliable analogs, Tanimoto 0.63) set a realistic ceiling for the analog-prior signal on novel molecules.

### Gaps
- No paper was found that reports MRR or hit@1 gains from analog-guided re-ranking of a PubChem/COCONUT window.
- Myopic MCES (Kretschmer et al., J Cheminform) details were not retrieved in this session [unverified].
- Search not completed for "nearest-structure" methods 2024-2026 (e.g., ms2deepscore 2.0 analog search, DreaMS analog search): tool-call budget.
