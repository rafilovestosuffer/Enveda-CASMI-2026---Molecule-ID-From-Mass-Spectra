# Contest evidence: what Enveda CASMI 2026 competitors and past MS/MS-ID challenge winners actually do (non-Kaggle sources)

Scope note: no kaggle.com page was fetched. GitHub READMEs were read via the GitHub API (`gh api repos/<r>/readme`) on 2026-11-01; GitHub code search for "casmi26 0.48", "casmi26 0.49", "CASMI26 public LB" returned nothing. All leaderboard numbers below are self-reported by repo authors and are unverified unless stated. Cited Kaggle submission IDs come from those READMEs, not from Kaggle.

## Q1. Which GitHub repos for Enveda CASMI 2026 exist, what pipelines do they describe, and which claim > 0.48 MRR@25 public?

### Takeaway
About 60+ public GitHub repos exist (searches "casmi26", "enveda casmi", "casmi 2026"). No repo claims a verified public score above 0.48. The highest self-reported public scores are 0.472 (Agnuxo1, a reproduction of "the strongest public pipeline") and 0.464 to 0.465 (SSanjay0614, naghulpranavks, Satsuki-Tam), all forks of the same public lineage (prvsiyan/haideptry Apache-2.0 pipeline, v16/v18 "GLACIER proxy" + gated PubChem merge + popularity prior). One README explicitly says an upstream notebook's "0.497" tag is not a real score.

### Cited Findings
**Competition facts from non-Kaggle sources**
- Enveda runs the contest with CASMI founders Emma Schymanski and Steffen Neumann plus Kaggle; the test set is about 400 molecules from Enveda's own platforms, "roughly 2,500 mass spectra", none published; winning methods will be open-sourced; prize pool $50,000; opened 14 Sep 2026, closes 14 Dec 2026, entry deadline 7 Dec 2026 — [BusinessWire press release](https://www.businesswire.com/news/home/20260915334355/en/Enveda-Is-Launching-the-Next-AlphaFold-Contest.-This-Time-to-Solve-the-Structures-of-90-of-Biological-Molecules-That-No-One-Can-Identify.) (as summarised by search; prize/entry deadline attributed to [Kaggle on X](https://x.com/kaggle/status/2099840045330948535)).
- A GitHub README copying the overview says: test set "~1,500 spectra of ~400 molecules, 1-16 spectra per molecule (median 3), all acquired on a Bruker timsTOF", monoisotopic masses 157 to 1,159 Da (median 348); train ~2.5M spectra / ~275k structures; matching via RDKit 2026.03.3 tautomer canonicalisation + InChIKey14 — [kara-9610/Enveda-CASMI-2026](https://github.com/kara-9610/Enveda-CASMI-2026). CONFLICT: press release says ~2,500 spectra; README says ~1,500. Unresolved.
- A participant states public LB uses ~31% of the hidden test, private the remaining 69% — [NoName7n11 results log](https://github.com/NoName7n11/Enveda_CASMI_2026-results).
- A participant reports "4,200+ teams" — [Agnuxo1/enveda-casmi-2026-metfrag-ranking](https://github.com/Agnuxo1/enveda-casmi-2026-metfrag-ranking); senanurcetin logs an 8 Oct snapshot of rank 353 of 2,797 teams — [senanurcetin/enveda-casmi26](https://github.com/senanurcetin/enveda-casmi26) (via search summary).

**Repos with public-score claims (highest first)**
- **Agnuxo1/enveda-casmi-2026-metfrag-ranking**: base is "The strongest public pipeline (0.465 → 0.472)" run unchanged as control; submission 57729674 "COMPLETE, public score 0.472", up from the account's earlier 0.348. Adds MetFrag (Java 21) rescoring and candidate-weighting variants; local simulated MRR (not official): fixed HGB control 0.79122 (library removed) / 0.64561 (true-structure spectra removed); M6 50/50 blend 0.81796 / 0.64308 (+0.02674 in library-removed regime, +0.01210 overall mean). Its MetFrag variant C01 had "scored zero molecules" in one version; no scored C01 public result yet — [Agnuxo1](https://github.com/Agnuxo1/enveda-casmi-2026-metfrag-ranking).
- **SSanjay0614/Enveda-CASMI-Kaggle**: V1 multi-engine 0.423; V2 RRF tuning (α=0.65, k=2.5) 0.429; V3 "Lineage A" 0.460 (an overlay cell `metric_identity_fusion` lowered it from 0.464); V4 "Lineage B / N1 proxy GLACIER" 0.457; **V5 RRF blend of Lineage A and B 0.460 — "diluted high-confidence top-1 answers where one model had direct evidence"**; V6 dual-gated loose PubChem merge 0.464 ("the claimed 0.497 in the upstream notebook tag is not our score"); V7/V8 candidate-aware PubChem promotion 0.465; V12 neural candidate-only rerank (RRF weight 0.15) 0.465 (tie); V11 0.455 — [SSanjay0614](https://github.com/SSanjay0614/Enveda-CASMI-Kaggle).
- **naghulpranavks/enveda-casmi**: best 0.464 (submission 57513029, "CASMI26 Upstream Data 0464", notebook `casmi26-upstream-data-v16.ipynb`); 0.462 "Evidence Gap N1 proxy"; 0.456 "AlphaMS"; dual-engine FPNet + forward model 0.443 → neural forward-simulation rescoring 0.446 → two-ranker BIO + AFIX 0.450; **multi-engine rank-1 swap dropped 0.450 → 0.415**; popularity saturation clamping 0.446 → 0.438; heuristic graph cleavage 0.438 → 0.430; "2D descriptors cannot solve isomers" 0.456 → 0.123 — [naghulpranavks](https://github.com/naghulpranavks/enveda-casmi).
- **Satsuki-Tam/CASMI2026**: goal "Public LB >= 0.480"; E0 faithful reproduction of public lineage (`baseline-v18`) = public 0.464 (submission 57567821); experiments on ICEBERG/GLACIER forward models vs fingerprint model on unseen molecules; own B1 baseline (library similarity, FPNet, GL/ICE, fixed fusion → LambdaRank) "results pending" — [Satsuki-Tam](https://github.com/Satsuki-Tam/CASMI2026).
- **billylu24**: best verified public 0.441 (Flexonafft V15, submission 57217289); Samanyu ICEBERG V1 reproduction 0.438 — [billylu24](https://github.com/billylu24/Enveda-CASMI-2026---Molecule-ID-From-Mass-Spectra).
- **senanurcetin/enveda-casmi26** (NEXUS): retrieval + LightGBM LambdaRank over D1 library match, D2 spectral analog, D3 learned fingerprints, D4 fragment explanations, candidate generation; 8 Oct logs: own pipeline 0.309, external v4n base 0.420, their rank-list fusion 0.422 ("+0.002 … not established as statistically significant"). Audit: "All 1,213 public spectra / 400 molecules match stored training content; examples are not an independent holdout"; C3 (novel) lacks the true candidate for 224/250 queries, fixed-list oracle MRR ceiling 0.1040 — [senanurcetin](https://github.com/senanurcetin/enveda-casmi26).
- **shiferaxa/casmi26**: fork of prvsiyan/haideptry Apache-2.0 public pipeline: median neutral mass, candidates within 8.5 ppm from ~712k pool (COCONUT + train), four channels (entropy library, mass-shifted analog Tanimoto, 1–2 bond-break fragmentation explained intensity, fingerprint dot product), GBM ranker. States "The only split that has predicted the public leaderboard is the 250 structures the host measured on the test instrument (`ingest_lib == enveda-np-examples`)" under three masks; random held-out training structures "predicted the opposite ordering of three rankers" — [shiferaxa](https://github.com/shiferaxa/casmi26).
- **christianmcb/enveda-casmi26**: own Ridge fingerprint model: LB 0.076 (train-only library) → 0.128 (+COCONUT) → 0.146 (+popularity prior) → 0.229 (public FPNet ranker). Mass-defect-aware 0.02 Da sub-bins gave the largest local gain (0.3214 → 0.4084); Ridge beat MLP at 62k spectra; pooling a molecule's spectra into one query +0.03 to +0.06 MRR; estimated per-score SE ≈ 0.014 at ~400 molecules and MRR ~0.14 — [christianmcb](https://github.com/christianmcb/enveda-casmi26).
- **NoName7n11**: transformer + own system; best public 0.330 (30 Oct); offline held-out MRR up to 0.816/0.848 vs random-order floor 0.447/0.178 (shows local held-out sets are far easier than LB) — [NoName7n11](https://github.com/NoName7n11/Enveda_CASMI_2026-results).
- **jagjeet-singh-23/kaggle-competitions**: public 0.213 vs "Leader 0.425" (date unknown); reports that ChEMBL (2.6M) expansion raised class-3 coverage 8.0% → 9.5% but cut ranking quality 0.366 → 0.269 and LB 0.213 → 0.187 — [jagjeet-singh-23](https://github.com/jagjeet-singh-23/kaggle-competitions).
- **mardhav-2008**: 0.8723 MRR@25 on a 50-query local benchmark (no LB) — [mardhav-2008](https://github.com/mardhav-2008/Enveda_CASMI_2026_Solution).
- Design-only repos (no scores): OctaLuna three-pillar cascade (DreaMS+FAISS retrieval, MIST fingerprints vs PubChem/COCONUT/LOTUS/HMDB, DiffMS de novo + CFM-ID/ICEBERG forward, LightGBM rerank) — [OctaLuna](https://github.com/OctaLuna/enveda-casmi-2026); Vaidik-Parsai two-tower contrastive retrieval (10k-bin spectrum vs ECFP4) — [Vaidik-Parsai](https://github.com/Vaidik-Parsai/Enveda_CASMI_2026); lyyynx cleaning (intensity floor 0.001, drop peaks > precursor+1.5 Da, deisotope, top-6 per 50 Da, sqrt) + precursor/adduct label repair (isotope misassignments, adduct swaps, in-source losses, dimers) — [lyyynx](https://github.com/lyyynx/enveda_casmi).

### Inferences
- The visible public frontier on GitHub is one lineage at 0.464–0.472; differences among forks are within ~1 SE (≈0.014–0.03 for ~124 public molecules). A 0.472 claim is plausibly noise over 0.465.
- Two independent repos (SSanjay V5, naghulpranavks V11.1) report that naive rank fusion / rank-1 swapping between engines lowered public score; gains came from gated promotion where one engine had direct evidence.
- Several repos converge on the same validation lesson: the host-measured timsTOF subset (enveda-np-examples) is the only predictive local split; random held-out training structures mislead.

### Gaps
- No public repo or post claiming > 0.48 public was found; whether the 0.497 "upstream notebook tag" is real could not be checked without Kaggle.
- No blog posts, LinkedIn/Reddit write-ups or talks with method details were found beyond the press release and a hustleailab listing ([hustleailab](https://hustleailab.com/enveda-casmi-2026-kaggle-competition/)); X/LinkedIn not searched in depth.

## Q2. What did CASMI 2016/2017/2022 winners use, and what were the decisive components?

### Takeaway
CASMI 2016: Category 2 (in-silico only) won by CSI:IOKR (machine-learned fingerprint/kernel), Category 3 (all info) won by MS-FINDER using metadata; metadata lifted top-1 from >30% to 70%. CASMI 2017: SIRIUS/CSI:FingerID won categories 1, 2 and 4 (66/198 = 33.3% correct in Cat 4). CASMI 2022 was a non-ranked "trial"; no winners list found.

### Cited Findings
- CASMI 2016 (Schymanski et al., J. Cheminform. 2017): Category 2 "In Silico Fragmentation Only" best was CSI:IOKR (Team Brouard, 41% challenge wins); Category 3 (full information) won by Team Kind (MS-FINDER) with 76% challenge wins; best Cat 2 methods >30% Top 1, Top 10 ~50%; Cat 3 70% Top 1, Top 10 >80%; "machine learning and chemistry-based approaches perform in complementary ways" — [PMC5368104](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5368104/).
- A CASMI 2016 consensus of MAGMa+, CFM-ID and compound-importance (reference/citation counts) reached 93% (training) and 87% (challenge) success — [PMC5445034](https://pmc.ncbi.nlm.nih.gov/articles/PMC5445034) (via search summary; success-rate definition not checked).
- MetFrag 2.2 with reference + retention info + CFM-ID combination: up to 343 Top 1 of 473 spectra vs 30 (MetFrag HR-MS/MS only) and 43 (CFM-ID only) — [J. Cheminform. 10.1186/s13321-016-0115-9](https://jcheminf.biomedcentral.com/track/pdf/10.1186/s13321-016-0115-9).
- CASMI 2017: SIRIUS/CSI:FingerID won Category 1 (natural products), 2 (in-silico only) and 4 (automatic candidate ranking); 66 of 198 (33.3%) correct in Cat 4, "more than 6-fold" the best non-CSI:FingerID entry; no isotope patterns given, so SIRIUS often missed the formula — [Jena group news](https://bio.informatik.uni-jena.de/2017/11/casmi-2017-results-are-out) (self-reported by the winning group).
- CASMI 2022 (UC Davis WCMC, Metabolomics Society 2022, Valencia): raw LC-MS/MS for 500 compounds not in public libraries; aimed "to gauge which methods are used by the community"; categories began with adduct and formula annotation; participants include Adamo Young, Adriano Rutz, Shipei Xing, Si Wei, Habtom Ressom, Yuhui Hong — [fiehnlab CASMI 2022 results](https://fiehnlab.ucdavis.edu/casmi/casmi-2022-results) (search snippet only; direct fetch failed with connection refused).
- MSNovelist (SIRIUS + CSI:FingerID formula/fingerprint then de novo): 26% correct, 57% retrieved on CASMI 2016 — [Nat. Methods s41592-022-01486-3](https://link.springer.com/article/10.1038/s41592-022-01486-3).

### Inferences
- Decisive components across CASMI years: (a) correct formula/adduct, (b) a learned spectrum→fingerprint model (CSI:FingerID/IOKR), (c) metadata priors (reference counts, retention), which give the largest single jump; (d) combining ML with chemistry-based fragmentation is complementary. This matches the CASMI26 public lineage (fingerprint + fragmentation + popularity prior).

### Gaps
- CASMI 2022 per-category results and methods (in the organisers' Google Drive) could not be read; fiehnlab and archive.org fetches failed.
- Whether SIRIUS/CSI:FingerID production models include NIST-licensed training data was not verified. **Flag:** any NIST-trained model is disqualifying under the brief given for this note (note: project CLAUDE.md decision D-2026-10-17-01 says public NIST-trained weights are allowed; the brief and the project rule conflict and this must be resolved by Rafi).

## Q2b. MassSpecGym and ML benchmark top entries

### Takeaway
MassSpecGym retrieval leaderboard numbers (hit@1 ≈ 15%) are self-reported; a 2026 paper says some MIST variants were inflated by test-spectrum leakage.

### Cited Findings
- SOTAVerified lists MassSpecGym retrieval: JESTR_NR hit@1 15.62, JESTR 15.13, MIST 14.64, all marked unverified — [sotaverified](https://sotaverified.org/tasks/molecule-retrieval-from-msms-spectrum).
- "MassSpecGym in the Wild" (arXiv 2606.19624) reports MIST-CF versions with leakage of test spectra inflate results; corrected formula-aware (top-5 formula) MIST rows ~28–33 hit@1, not comparable with the leaderboard — [arXiv 2606.19624](https://arxiv.org/pdf/2606.19624) (via search summary, not opened).
- Benchmark definition: [MassSpecGym arXiv 2410.23326](https://arxiv.org/pdf/2410.23326); related critique: [arXiv 2602.16507](https://arxiv.org/pdf/2602.16507).

### Gaps
- No NeurIPS/ICML MS/MS workshop challenge with ranked winners was found.

## Q3. timsTOF vs Orbitrap domain shift, collision energy, and CCS use

### Takeaway
Direct small-molecule timsTOF-vs-Orbitrap studies were not found; evidence is from peptides (timsTOF and Orbitrap spectra "quite dissimilar", fixed by timsTOF-specific fine-tuning) and from Q-TOF/Orbitrap small-molecule work (≈4 eV CE offset; instrument-specific models transfer poorly). CCS can filter candidates (one AllCCS example 129th → 6th) but isomers often differ by < 2% CCS, close to prediction error; CCS needs a measured ion-mobility value per feature.

### Cited Findings
- timsTOF and Orbitrap peptide MS/MS spectra are dissimilar; fine-tuning Prosit on timsTOF data improved non-tryptic peptide identification — [Nat. Commun. s41467-024-48322-0](https://www.nature.com/articles/s41467-024-48322-0).
- Small-molecule cross-instrument: Agilent Q-TOF spectra best match Orbitrap Elite at ~4 eV higher CE; spectral interpolation improved identification ~10% and helped cross-instrument matching — [ACS JCIM 10.1021/acs.jcim.2c00620](https://pubs.acs.org/doi/10.1021/acs.jcim.2c00620).
- CE comparisons between Q-TOF and Orbitrap — [Révész et al. 2020 JMS](https://pak.elte.hu/media/e1/ce/9334abc6d72ce36960209f80781fd123eaccec7e175973d91b12c8ddbbcf/2020_R%C3%A9v%C3%A9sz_QTOF-Orbi_JMS.pdf) (not opened).
- Spectral entropy outperforms dot product for small-molecule ID — [PubMed 34857935](https://pubmed.ncbi.nlm.nih.gov/34857935/).
- MassSpecGym is 83.86% Orbitrap, 13.81% QTOF; QTOF top-1 5.24% vs Orbitrap 2.86% in one de novo model — [arXiv 2510.23746](https://arxiv.org/pdf/2510.23746).
- FIDDLE ships separate Orbitrap and Q-TOF checkpoints and warns cross-use may give poor predictions; 3DMolMS documents separate QTOF/Orbitrap training and transfer learning — [3DMolMS docs](https://3dmolms.readthedocs.io/en/latest/usage/msms_training.html).
- Peptide analogue: pDeep3 few-shot fine-tuning on an unseen instrument raised accuracy 69.7% → 86.4% — [bioRxiv pDeep3](https://www.biorxiv.org/content/10.1101/2020.09.13.295105.full.pdf).
- CASMI26 participant evidence: only the host's timsTOF subset predicted LB ordering — [shiferaxa](https://github.com/shiferaxa/casmi26).
- **CCS:** AllCCS atlas: adding CCS match cut 6-hydroxycoumarin candidates 956 → 181 and moved the correct one 129th → 6th; isomers remain hard due to limited IM resolution — [Nat. Commun. s41467-020-18171-8](https://www.nature.com/articles/s41467-020-18171-8).
- "Ion Mobility for Unknown Metabolite Identification: Hope or Hype?": SIRIUS 4 candidates + CCSP 2.0, discard > 3% error; isomers often differ < 2% CCS; results compound-dependent (N-acetyl aspartate filtered > 50% of candidates while keeping the true one) — [bioRxiv 2022.08.26.505158](https://www.biorxiv.org/content/10.1101/2022.08.26.505158v1.full).
- CCS Predictor 2.0 uses a ±2% window and warns of over-filtering the true answer — [ResearchGate](https://www.researchgate.net/publication/362602221_CCS_Predictor_20_An_Open-Source_Jupyter_Notebook_Tool_for_Filtering_Out_False_Positives_in_Metabolomics); JASMS 2025 tightened to ±1% on top-20 SIRIUS lipid candidates with 0.4% mean error — [PMC12142677](https://pmc.ncbi.nlm.nih.gov/articles/PMC12142677/).
- Bruker CCS-Predict Pro ranks candidates by predicted vs measured CCS (commercial) — [Bruker](https://www.bruker.com/en/landingpages/bdal/ccs-predict-pro.html).

### Inferences
- CCS ranking requires (1) a measured CCS or 1/K0 per spectrum plus calibration, (2) the adduct, (3) a predictor trained on the same adduct type. If the competition parquet has no ion-mobility column, CCS is unusable. With typical 2–3% predictor error and < 2% isomer differences, CCS is a weak filter for connectivity isomers, the hard case here.
- For timsTOF shift, the most transferable remedies in the literature are CE alignment/offset and few-shot fine-tuning on target-instrument spectra (here: host timsTOF training spectra).

### Gaps
- No small-molecule paper directly measuring timsTOF vs Orbitrap MS/MS similarity or model transfer was found. SigmaCCS and CCSbase head-to-head isomer-ranking results were not found. Whether CASMI26 data carries ion mobility is unknown (not checked).

## Q4. Evidence on rank fusion of independent pipelines

### Takeaway
Literature shows complementary tools help when combined at score level (CASMI 2016, MetFrag+CFM-ID, IOKRfusion late fusion). In CASMI26 itself, two repos report plain RRF / rank-1 swaps between engines hurt the public score; gains came from gated, evidence-aware promotion.

### Cited Findings
- CASMI 2016: ML and chemistry methods complementary — [PMC5368104](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5368104/); MAGMa+ + CFM-ID + compound importance consensus 87% challenge success — [PMC5445034](https://pmc.ncbi.nlm.nih.gov/articles/PMC5445034).
- MetFrag + CFM-ID + metadata: 343 Top 1 vs 30/43 single-tool — [10.1186/s13321-016-0115-9](https://jcheminf.biomedcentral.com/track/pdf/10.1186/s13321-016-0115-9).
- Late fusion (IOKRfusion) beat early fusion (CSI:IOKR) and outperformed CSI:FingerID — [BMC Bioinformatics s12859-019-2954-7](https://bmcbioinformatics.biomedcentral.com/articles/10.1186/s12859-019-2954-7/tables/2) (via search summary).
- CASMI26: RRF blend of two lineages 0.460 vs 0.464 single — [SSanjay0614](https://github.com/SSanjay0614/Enveda-CASMI-Kaggle); multi-engine rank-1 swap 0.450 → 0.415 — [naghulpranavks](https://github.com/naghulpranavks/enveda-casmi); own + v4n rank-list fusion 0.422 vs 0.420 (not significant) — [senanurcetin](https://github.com/senanurcetin/enveda-casmi26).

### Inferences
- "Large" fusion gains appear only when engines are independent and fusion is learned or gated; on CASMI26 the public engines are not independent (shared lineage), so fixed rank fusion has shown no gain.

### Gaps
- No CASMI26 source reports a two-engine fusion gain > 0.01 public.
