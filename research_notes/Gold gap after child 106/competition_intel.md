# Enveda CASMI 2026: competition intel as of 21 Nov 2026 (0.50+ methods, host rulings, public notebooks, organizer side)

Collected 21 Nov 2026, 06:40-08:30 UTC. Kaggle pages were read logged out in the in-app browser. The board was read only through the official CLI. Exact comment times come from the pages' hover timestamps (shown in GMT+6) and are converted to UTC here. "Already logged" means the team's notes already had the ruling. Leaderboard file used: official CLI `kaggle competitions leaderboard -c enveda-CASMI26-molecule-id-mass-spectra -d`, saved as `C:/Users/Rafi/AppData/Local/Temp/claude/b4991f3c6670ffe9/af27789f-04c7-46f1-8362-529c5ced96eb/scratchpad/lb_now/enveda-CASMI26-molecule-id-mass-spectra-publicleaderboard-2026-11-21T06_50_00.csv` (scratchpad; the key numbers are copied below). It is compared with the team's snapshot `reports/lb_20261120b/...2026-11-20T16_40_38.csv`.

## Q1. Do any posts, write-ups or notebooks since 1 Nov by 0.50+ teams describe or hint at their method?

### Takeaway
No team at 0.50+ has published a method. As of 21 Nov, none of the top-15 teams has a public CASMI notebook or dataset, and none has posted a method write-up. The only direct hints are these: MarvinTMB (0.510, 29 submissions) says no NIST or extra data is needed, and he works from per-class accuracy estimates of his own model. The leader (Shehab Alshehabi) posted hidden-test stress-test facts that match the Data page. The nearest team that did publish components is heliosli (0.499). Its private stack has a commercial-catalogue membership prior (AnalytiCon MEGx via COCONUT), a spectrum/structure dual encoder trained with same-formula negatives over a natural-product (NP) structure table, a de novo decoder (fingerprint plus formula to SMILES), and FRIGID. The public copies of these datasets carry demo weights.

### Cited Findings
**What 0.50+ teams have said**
- **MarvinTMB (now #14, 0.510, 29 submissions), 9 Oct 2026 18:27 UTC:** "You do not need NIST or any additional data for a better score." — [thread 744470](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/744470) (dated October, before the 1 Nov window).
- **MarvinTMB, 9 Oct 2026 05:28 UTC:** estimated the ceiling as "around 0.76", with a "more realistic maximum probably around 0.55". At 19:17 UTC he added: "I broke it down by class and did some extrapolations from my model's accuracies." — [thread 746302](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/746302).
- **Same thread, 9 Nov 2026 (inside the window):**
  - MarvinTMB to Shehab (02:48 UTC): "Looks like you're on track to prove my estimate wrong!"
  - Shehab (16:21 UTC) said he was impressed by how MarvinTMB "got to the top with so few submissions". So MarvinTMB led the board in early October.
  - Another user (12:16 UTC) asked Shehab whether his largest gain came from "retrieval, ranking or generation". Nobody has answered.
  - Source: [thread 746302](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/746302).
- **Shehab Alshehabi (#1, 0.552, 291 submissions), 8 Nov 2026 18:26 UTC:** gave crash-test advice built on hidden-test facts:
  - "1159 Da is the largest molecule on the real test"
  - "16 is the largest in the test set" (spectra per molecule)
  - test molecules can carry all 10 adducts, while 7 is the maximum in train
  - These match the Data page (see Q4). His only other posts are the ones above. His profile: joined about two months ago, one competition, 4 posts.
  - Sources: [thread 756912](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/756912); [profile discussion tab](https://www.kaggle.com/shehabalshehabi/discussion).
- **Profiles with no CASMI posts in the window:** democat, Oleksandr Parfionov, Savko, goonew, Terry Luo, both members of "Aneesh & Yash", Paweł Biernat, Jaret Arnold. pjmathematician had none among his ~10 most recent posts. Sources: [democat](https://www.kaggle.com/w1326627677/discussion), [Parfionov](https://www.kaggle.com/parfyon/discussion), [Savko](https://www.kaggle.com/savchenko/discussion), [goonew](https://www.kaggle.com/goonew/discussion), [Terry Luo](https://www.kaggle.com/eimhluo1764/discussion), [yash9439](https://www.kaggle.com/yash9439/discussion), [cassinicraft](https://www.kaggle.com/cassinicraft/discussion), [Paweł B](https://www.kaggle.com/pawebiernatingenix/discussion), [Jaret Arnold](https://www.kaggle.com/mjarnold/discussion), [pjmathematician](https://www.kaggle.com/pjmathematician/discussion). All read 21 Nov.
- **No public CASMI notebooks or datasets from 18 top-team usernames** (official CLI `kaggle datasets list --user` / `kaggle kernels list --user`, 21 Nov): shehabalshehabi, w1326627677, parfyon, savchenko, goonew, kkubuck, woominyo, eimhluo1764, cassinicraft, yash9439, marvintmb, pawebiernatingenix, mjarnold, pjmathematician, ryosukesaito, centralyds, stevelee2531, huytngo.
- **Only one 0.50+ team author among recent public notebooks.** I cross-checked the 1,100 newest competition notebooks (CLI `--sort-by dateCreated`, which reaches back to about 26 Oct before the API stops returning pages) against every member of the 61 teams at ≥0.500. The one match is analyticaobscura (team "OzanM.", 0.501, rank 47):
  - The notebook [analyticaobscura/casmi-2026](https://www.kaggle.com/code/analyticaobscura/casmi-2026) (last run 11 Nov) is a 0.484 public-lineage run.
  - Its negative-results table says that retraining its own FPNet/fe_D lost on all 7 board swaps (0.418-0.443 against a 0.456 base), despite "+26.5% better Tanimoto" offline.
  - prvsiyan's Fox notebook credits analyticaobscura and Rogers Johnson for the N-1c neighbour network idea at weight 0.35: [prvsiyan/casmi-fox-analog-propagation](https://www.kaggle.com/code/prvsiyan/casmi-fox-analog-propagation) (21 Nov).
- **Ishan Karnick (team at 0.500), 17 Nov 2026 19:24 UTC:**
  - He keeps his own pipeline "if it gets molecules right that the fork family misses".
  - He ignores fork differences under about 0.015.
  - A notebook page showing "0.487" gave him 0.483.
  - Source: [thread 758596](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/758596).
- **Ashot Mirzoyan (47th when he posted, 5 Nov 2026 05:47 UTC):** asked about reproducing the ahmedberatozer Engine-1 v4b stack, which includes:
  - a DreaMS fine-tune (fe_D)
  - a LightGBM LambdaRank ranker (ranker_v4b)
  - fragnet stages
  - This implies a then-top-50 team ran that stack. I could not find his current team on the board. Source: [thread 748882](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/748882).

**heliosli (team "Day: chem. Night: Say my name.", 0.499, rank 69): the closest team with disclosed components**
- [heliosli/casmi26-analyticon-megx](https://www.kaggle.com/datasets/heliosli/casmi26-analyticon-megx), updated 16 Nov:
  - The public version is a "public demonstration version" of 3,683 generated molecules.
  - The original is a private "AnalytiCon/COCONUT catalogue membership" table.
  - Its notebook keeps "the MEGx beta=5 ranking rule". This is a ranking bonus for candidates that appear in the AnalytiCon MEGx commercial NP catalogue.
- [heliosli/casmi26-rt-np](https://www.kaggle.com/datasets/heliosli/casmi26-rt-np), 16 Nov:
  - "RT" is a spectrum/structure dual encoder trained on the competition spectra "with same-formula database structures as negatives".
  - It ranks an NP candidate table built from COCONUT (2026-11), LIPID MAPS (2026-11-01) and HMDB 5.0.
  - The public copy has "initialized demo weights" and "is not a reproduction package for the 0.494 leaderboard result".
- [heliosli/casmi26-denovo-v3](https://www.kaggle.com/datasets/heliosli/casmi26-denovo-v3), 3 Nov:
  - A de novo decoder: fold-safe FPNet logits (10,226 bits) plus the molecular formula go in, SMILES come out.
  - Trained on out-of-fold training-structure logits plus NP structures from COCONUT, LIPID MAPS and HMDB.
  - The 250 panel NPs were held out.
- Other heliosli datasets (casmi26-frigid-e1, pxv2-deploy, rr-v3, joint-ranker, m5-v2d) carry the same demo-weights notice: [frigid-e1](https://www.kaggle.com/datasets/heliosli/casmi26-frigid-e1), [pxv2-deploy](https://www.kaggle.com/datasets/heliosli/casmi26-pxv2-deploy). The full list is in CLI `kaggle datasets list --user heliosli` (21 Nov).

**Context on the field**
- No member of the top-ten teams authored any of the 974 public notebooks on 27-28 Oct ([alexchilton notebook](https://www.kaggle.com/code/alexchilton/casmi26-0-495-what-moved-the-board-60-arms), 18 Nov), nor of the 1,009 on 29 Oct ([heliosli notebook](https://www.kaggle.com/code/heliosli/casmi26-0-496-public-demo)). These are dated before November.
- **alexchilton (0.495), 18 Nov 22:00 UTC:**
  - "of 60 one-knob arms on a fixed base, 4 gained more than +0.002"; the best gain was +0.006.
  - "a knob will not get there; a new signal will have to".
  - One rank-2-to-1 move is worth about +0.004 on the public board.
  - Source: [alexchilton/casmi26-0-495-what-moved-the-board-60-arms](https://www.kaggle.com/code/alexchilton/casmi26-0-495-what-moved-the-board-60-arms).
- **Zhenyu Zhang, 3 Nov 11:57 UTC** (codex-generated board comparison, not independently checked): 0 competition-Grandmaster teams in the top 20 or top 100, and 3 of the top-10 teams made only of accounts younger than 90 days. Source: [thread 755373](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/755373).
- **Directions reported by teams below 0.50 (non-top, for calibration):**
  - Toshiko Miyake: Monte Carlo class-3 isomer generation gave "+0.006 to +0.011" locally and "no visible change on the LB". He has switched to biosynthesis-like "X + M → Y" modification proposals, which "works better than MC for me" (13 Nov 19:40 UTC). Source: [thread 755089](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/755089).
  - You WeiLin: an LLM isomer reranker gained locally but "took a clear hit on the leaderboard", and was weak on glycosides (17 Nov). Source: [thread 759873](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/759873).
  - Rishabh Bafna (team 0.480): write-up of the public lineage with a 1,243,552-spectrum multi-library rank-1 promotion (19 Nov). Source: [thread 760347](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/760347).

**Board patterns (official CLI, 21 Nov 06:50 UTC)**
- 61 teams are at ≥0.500. Their median submission count is 127.
- 0.50+ teams with ≤60 submissions: Terry Luo 0.520 (60), Aneesh & Yash 0.514 (58), MarvinTMB 0.510 (29), XiangyuChao 0.503 (36), xafe aea 0.502 (14), Murat Kolic 0.501 (51), SMPL 0.501 (13), sixue yang 0.501 (53), Nick Smith1e 0.501 (37), BostonBio 0.500 (43), Alexander Stepanov 0.500 (24), pain in the mass 0.500 (31).
- **Moves since the team's 20 Nov 16:40 snapshot:**

  | Team | 20 Nov 16:40 | 21 Nov 06:50 | Submissions |
  |---|---|---|---|
  | Tyler Martin | 0.492 | 0.507 | +4 |
  | akmr | 0.489 | 0.507 | +5 |
  | Sergey Bryansky | 0.503 | 0.507 | |
  | DragonDu | 0.506 | 0.508 | |
  | huytngo | 0.507 | 0.508 | |
  | Oleksandr Parfionov | 0.537 | 0.539 | |
  | Legends | 0.515 | 0.517 | |
  | Muku | 0.515 | 0.516 | |
  | xafe aea | 0.495 | 0.502 | +1 (14 total) |
  | Murat Kolic | 0.499 | 0.501 | |

### Inferences
- The top teams' methods are undisclosed. The available hints point to own trained models judged per class (MarvinTMB), no NIST, and few submissions. Big jumps with 1-5 submissions (Tyler Martin, akmr, xafe aea, plus the second wave the team already logged) look like a private signal being switched on, not knob tuning. This is my reading, not stated by those teams.
- heliosli's component list is the best public map of what a near-0.50 team built beyond the public lineage. Two parts are worth testing:
  - a candidate-membership prior from commercial NP catalogues carried in COCONUT source annotations (AnalytiCon MEGx), which would fit a test set of purchased or isolated NPs;
  - a same-formula-negative dual encoder over COCONUT, LIPID MAPS and HMDB.
- Both are leads only. heliosli's public demo is at 0.496 and its team at 0.499, below gold.

### Gaps
- I found no write-up, comment or dataset from Shehab, democat, Parfionov, Savko, goonew, 한밭대학교 (kkubuck/woominyo), Terry Luo, Aneesh & Yash, Paweł Biernat or Jaret Arnold that describes a method.
- I did not check posts by members of Legends, tu tu tu du, grinders, Muku, CentralyDS, HMC_Stevelee, BMW, muse, DragonDu, Tyler Martin, Sergey Bryansky, GiantWizard, Shuta TAKANO or akmr one by one. The discussion pages 1-3 (activity back to about 28 Oct) show no method threads by them.
- The official Discord (linked from thread 740671) could not be read.
- The CLI notebook listing stops at about 1,100 notebooks (back to about 26 Oct). Older notebooks by 0.50+ teams were not cross-checked.
- I could not find Ashot Mirzoyan's current team or score.

## Q2. What exactly did the host say in threads 760328, 760683, 760376, 760172, 750330, and in other rulings since 1 Nov? Is there a ruling on the PubChem depositor flag that includes NIST MSDC?

### Takeaway
None of the five named threads has a host reply as of 21 Nov 07:30 UTC. That includes the NIST-MSDC depositor flag question, asked twice: 760328 on 19 Nov and a comment in 744470 on 20 Nov. Since 1 Nov the hosts (David Healey, Marie Killian) have ruled about 20 times. The main themes:
- Strict reproducibility: weights and intermediates need public generating code plus permitted data, "at your own risk" otherwise.
- New permissions: COCONUT, ChEBI, LIPID MAPS, NC licences, the official DreaMS ssl_model.ckpt, the ICEBERG PubChem atlas (with retrieval code), ICEBERG-predicted spectra as training data, GNPS-NIST14-MATCHES inside GNPS, MassSpecGym/MIST, and PubChem/COCONUT candidate indexes.
- Test-set facts: collision energy is nominal, and the hidden test has about the visible size.

### Cited Findings
**The five named threads (all without host replies)**
- **760328 "PubChem depositor flag that includes NIST MSDC: allowed?"** — Young Uk Song, 19 Nov 2026 08:15 UTC, 0 comments.
  - The `src_spectral_library` flag in the public PubChem popularity prior is set when a compound has a substance record from MassBank Europe, MoNA or the NIST Mass Spectrometry Data Center.
  - It is built from PubChem depositor files only (Source-Names, SID-Map, CID-SID).
  - He asks whether that fits the hosts' "10-14 answer on per-compound PubChem counts", or whether a NIST-free version is needed.
  - He has "switched it off" until he hears back.
  - Source: [760328](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/760328).
- **The same question in 744470** — Kurapapa, 20 Nov 2026 04:26 UTC, about `dmitriigluzdov/casmi26-pubchem-popularity-prior`:
  - The three depositors are "combined into a single flag", so NIST cannot be separated out.
  - He asks whether the whole flag must be removed.
  - No host reply. Source: [744470](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/744470).
- **The October rulings that bound this question:**
  - Marie Killian, 14 Oct 2026 18:32 UTC: "Per compound counts calculated from publicly available PubChem data are permitted." She added that information found "by following references in PubChem" depends on that source's licence. Source: [748882](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/748882).
  - David Healey, 29 Sep 2026 23:42 UTC: "any solution using or trained on NIST will be disqualified". Source: [744470](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/744470).
- **760683 "Hosted AI assistants (e.g. Claude Code, ChatGPT): which competition materials may be sent to them?"** — Aravindhan Chandran, 20 Nov 2026 15:18 UTC.
  - Asks yes/no for raw rows, derived data, weights, code and tool outputs, and whether local models or post-deadline use change the answer.
  - Cites rules 2.4.b, 3.5.d and 3.6.a.
  - One non-host reply (mikelou1, 15:33 UTC): "fairly sure the answer is 'yes'". No host reply.
  - Source: [760683](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/760683).
- **The rule text the 760683 question turns on:**
  - Rule 2.4.b (Data Security): you agree "not to transmit... or otherwise provide" Competition Data "to any party not participating".
  - Rule 3.5.d: "Privately sharing code or data outside of Teams is not permitted."
  - Rule 3.6.a bars private sharing of "Competition Code".
  - The Data page licence is CC BY-NC 4.0.
  - Sources: [Rules page](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/rules) and [Data page](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/data), read 21 Nov.
- **760376 "Clarification on three external spectral libraries..."** — Kurapapa, 19 Nov 2026 12:48 UTC, 0 comments.
  - The libraries: `samartalwar/casmi-2026-spectral-library-massbankharmonized` (CC BY-NC-SA 4.0), `taeyangg4/casmi26-extlib-gnps-full` (CC BY-NC-SA 4.0, "117 records derived from GNPS-NIST14-MATCHES") and `takumuhata/casmi26-extlib` (CC0, no generation code found).
  - Questions: whether NC-SA keeps prize eligibility, whether a build description can stand in for code, whether the GNPS-NIST14 records are allowed, and whether `is_casmi_subset` rows must be excluded (the poster intends to exclude them).
  - Source: [760376](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/760376).
- **760172 "Gotcha for forked public kernels: a silent IS_RERUN / scoring-detection switch"** — Jacob Cascone, 18 Nov 2026 19:08 UTC. A public service announcement, not a ruling request; 0 comments.
  - Some public notebooks "silently skip their expensive real inference pipeline" unless they detect the scoring rerun.
  - The detection "breaks the moment you fork the notebook", which still ends COMPLETE but takes the no-op path.
  - He advises grepping for IS_RERUN/KAGGLE_IS_COMPETITION_RERUN and hash-diffing outputs. This caught two byte-identical forks for him.
  - Source: [760172](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/760172).
- **750330 "Clarification regarding permitted external data sources"** — the host post itself, David Healey, about 17 Oct 2026. The exact timestamp was not captured; the 17 Oct edit to the welcome post links to it.
  - Removes the restriction on non-commercial open data.
  - Keeps the NIST ban, including derivatives "such as model weights".
  - Source: [750330](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/750330); [welcome post 741359](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/741359).
- **750330 newer comments (about 19 Nov, both unanswered; 2 other comments deleted):**
  - Amjath S asks whether prvsiyan's casmi26-fp-models-v2, "used by most public notebooks above 0.46", is reproducible enough. The training code is now at github.com/cubres/enveda-casmi-2026 but a retrain is not byte-identical, and the ranker-feature FP-logit inputs have no public code.
  - "Boss" asks about GLMR (AAAI 2026) and JESTR checkpoints.
  - Source: [750330](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/750330).

**Host rulings posted since 1 Nov 2026 (UTC)**

| Date (UTC) | Host | Thread | Ruling |
|---|---|---|---|
| 4 Nov 22:18 | David Healey | [748065](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/748065) | If only one of two selected submissions is reproducible, the team is still considered on it: "I believe so, unless kaggles rules say otherwise". Retraining every weight with your own code, using another participant's MIT inference code, counts as reproducible: "Yes". |
| 4 Nov 22:25, plus a 4 Nov addendum to his 30 Oct post | David Healey | [753662](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/753662) | Public weights may be loaded "if the code and data that produced those weights is available". Addendum: "Intermediates also need to be reproducible." (Already logged.) |
| 4 Nov 23:58 | David Healey | [754732](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/754732) | EnvedaDark: "IIRC it was not in fact published". If published, normal external-data rules would apply. |
| 5 Nov 00:24 | David Healey | [754610](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/754610) | "Officially released DreaMS checkpoints are fine to use." A final submission must be reproducible end-to-end from competition data and openly documented resources: "Yes". He reserves the right to disqualify. |
| 5 Nov 00:32 | David Healey | [754292](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/754292) | "Solutions need to be reproducible". This was about prvsiyan ranker-features and megayak simulated-ranker-rows. |
| 5 Nov 00:42 | David Healey | [753419](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/753419) | Test `collision_energy_ev` "is the nominal value". A list "means multiple acquisitions merged into one spectrum". |
| 11 Nov 00:09 | David Healey | [756064](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/756064) | COCONUT 2.0, ChEBI and LIPID MAPS "are fine". NC licences such as NPAtlas are permitted. The visible test is a placeholder, and the hidden test "has roughly similar size". |
| 11 Nov 00:15 | David Healey | [753662](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/753662) | "Intermediate data and models need to be reproducible"; missing generating code means "open to being disqualified"; "Use others' intermediate data artifacts at your own risk." (Already logged.) |
| 11 Nov 00:16 | David Healey | [756893](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/756893) | "Solutions that load intermediate data artifacts without being able to reproduce those artifacts are not reproducible." |
| 11 Nov 00:19 | David Healey | [757309](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/757309) | A PubChem CID-SMILES + COCONUT candidate index and a 95.1 MB package derived from the training data: "Those are fine to use". (Already logged.) |
| 11 Nov 00:20 | David Healey | [757307](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/757307) | "MassSpecGym and MIST models are fine". (Already logged.) |
| 16 Nov 00:52 | David Healey | [756893](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/756893) | Weights are fine only if code and permitted data exist so they "can be regenerated". "A statement that they were trained on train.parquet isn't enough". |
| 16 Nov 00:53 | David Healey | [757307](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/757307) | "GNPS-NIST14-MATCHES in GNPS is fine to use as". The text is cut off in the post as displayed. |
| 17 Nov 18:26 | Marie Killian | [758233](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/758233) | Fingerprint bit-index lists: "There needs to be justification for the choice of indices." (Already logged.) |
| 17 Nov 19:11 | Marie Killian | [759916](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/759916) | "COCONUT is allowed." Prohibited sub-datasets would need to be excluded. |
| 17 Nov 21:54 | Marie Killian | [745134](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/745134) | ICEBERG-predicted spectra available "without a NIST license are allowed to be used as training data". |
| 17 Nov 21:58 | Marie Killian | [745134](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/745134) | "ICEBERG PubChem atlas is permitted provided you include the code used to retrieve spectra." |
| 17 Nov 22:49 | Marie Killian | [754610](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/754610) | For a fingerprint bit-index list, a description of how it was chosen plus the list itself "is sufficient". |
| 17 Nov 22:53 | Marie Killian | [754610](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/754610) | "Yes, the official DreaMS ssl_model.ckpt is included" among the approved checkpoints. |

**Other open questions with no host reply as of 21 Nov 07:30 UTC**
- 760397 (19 Nov 14:24): retrained FPNet from `ahmedberatozer/casmi26-training-code`, which is not bit-exact, and whether the DreaMS SSL checkpoint counts as NIST-derived because its config "lists a NIST20 set among its probing datasets". The poster says this is unconfirmed. [760397](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/760397)
- 760387 (19 Nov 13:21): fine-tuning a small open LLM whose training data cannot be provenanced. [760387](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/760387)
- 756893 follow-ups (17 Nov 13:22; 20 Nov 03:48): non-byte-identical reruns, and whether removing one selected submission affects the whole team. [756893](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/756893)
- 757307 (19 Nov 08:12): the GNPS MULTIPLEX-SYNTHESIS-LIBRARY-ALL as an inference-time library. [757307](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/757307)
- 748882 (5 Nov): v4b artifacts whose scripts were edited after the runs. [748882](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/748882)

**Earlier organizer statements still in force (dated before November)**
- Marie Killian, 13 Oct 20:48 UTC:
  - The live scorer is "identical to the published scorer (casmi-mean-reciprocal-rank v13)".
  - The electron-mass correction was applied "only to the hidden test set". To match, subtract 0.000548 Da from positive-mode Enveda-180 m/z.
  - "expect members of all three classes in both sets".
  - PubChem CID-PMID, CID-Patent and CID-SID counts are allowed; so are LOTUS, NPAtlas, TabPFN and the FRIGID checkpoints.
  - Source: [748882](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/748882).
- Marie Killian, 27 Oct 21:28 UTC: non-reproducible submissions may be removed "regardless of ranking"; the "leaderboard would be updated accordingly". Source: [748882](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/748882).
- Kaggle staff "inversion", 7 Oct 19:43 UTC: "There is no overlap in IDs between train and test, or between dummy test and rerun test." Source: [745715](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/745715).

### Inferences
- The NIST-MSDC depositor flag has no ruling. The 14 Oct per-compound-count permission covers "public PubChem data". The NIST ban covers solutions "using or trained on NIST", and the flag carries NIST's depositor identity, not spectra.
- Both askers propose the same safe variant: rebuild the flag from MassBank Europe and MoNA depositors only. That removes the question entirely. Keeping the combined flag in a final selection is a live disqualification risk until the hosts answer.
- The truncated 16 Nov GNPS-NIST14-MATCHES answer most likely reads "fine to use as is". That would cover the 117 such records in `taeyangg4/casmi26-extlib-gnps-full` (760376 Q3). This is my reading of a cut-off sentence, not a confirmed ruling.
- The hosts' recent wording on shared artifacts ("at your own risk", "can be regenerated") means a final pick that loads third-party weights, ranker tables or bit lists without public generating code carries removal risk. This applies even when the board score is high.

### Gaps
- No host answer yet on 760328/744470 (NIST depositor flag), 760683 (AI assistants), 760376 (three libraries, NC-SA, GNPS-NIST14, `is_casmi_subset`), 760397, 760387, the 756893 follow-ups, or 757307 (MULTIPLEX).
- I did not capture the exact timestamp of the 750330 host post or of its two newest comments (pages showed "a month ago" and "2 days ago").
- Organizer statements on the official Discord could not be checked.

## Q3. Which public notebooks or datasets since 15 Nov claim 0.495 or more, and do the authors' team scores back the claims?

### Takeaway
No public notebook has a verified public score above 0.496. The best is heliosli's "casmi26-0.496-public demo", whose V1 shows a best score of 0.496 and whose author's team is at 0.499. Every title claiming 0.498, 0.500 or 0.510 is unsupported:
- k3rn3l "apex498" and jtheyogi "Apex 0498" pages both show 0.495.
- The authors behind gloriachen0816 "0500/0510", ozertuu "[0.500+]" and mohitnehete2005 "Apex 500" are all on teams at 0.495.
- adityaraj0612's "0498" is labelled a "Score Target".

On the board, 573 teams sit at exactly 0.495, 34 at 0.496, 140 at ≥0.496 and 61 at ≥0.500. The gold line, by Kaggle's standard top-10 + 0.2% rule, is 0.507-0.508.

### Cited Findings
**Board (official CLI download, 21 Nov 2026 06:50 UTC; file name in the header)**
- 5,684 teams; leader Shehab Alshehabi 0.552; democat 0.540; Parfionov 0.539; Savko 0.532; goonew 0.525.
- Score bands: 61 teams at ≥0.500; 27 at ≥0.507; 140 at ≥0.496; 34 at exactly 0.496; 573 at exactly 0.495; 310 at 0.492.
- Kaggle's standard medal rule for 1,000+ teams (top 10 + 0.2% gold, 5% silver, 10% bronze) puts gold at rank 21-22, which is 0.508/0.507 on this board. I did not re-open Kaggle's progression page in this session. Silver (rank 284) and bronze (rank 568) both fall inside the 0.495 tie.
- Overview page, 21 Nov: 14,156 entrants, 6,400 participants, 5,684 teams, 149,161 submissions. [Overview](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/overview)

**Notebooks claiming ≥0.495 (CLI lists 21 Nov, plus the team's watcher `reports/watch/*.txt`); author team scores from the 21 Nov CLI board**

| Notebook (last run) | Claim | Evidence | Author's team (rank) |
|---|---|---|---|
| [heliosli/casmi26-0-496-public-demo](https://www.kaggle.com/code/heliosli/casmi26-0-496-public-demo) (19 Nov; 109 votes; first in CLI `--sort-by scoreDescending`) | 0.496 | Page shows "Best Score 0.496 V1"; current V3 shows no public score. Its markdown is still the busyaprime "LB 0.477" write-up. The attached heliosli datasets are demo-weight versions (Q1). | 0.499 (69); last submission 15 Nov 13:35 |
| [taeyangg4/casmi26-lb-0-495-network-fr-p5-tail](https://www.kaggle.com/code/taeyangg4/casmi26-lb-0-495-network-fr-p5-tail) (18 Nov; 90 votes) | 0.495 | Reproduced at 0.495 on alexchilton's account (submission 58517542; [alexchilton](https://www.kaggle.com/code/alexchilton/casmi26-0-495-what-moved-the-board-60-arms)) | 0.495 (223) |
| [mathleteutd/casmi26-0-495-network-10-train-anchors](https://www.kaggle.com/code/mathleteutd/casmi26-0-495-network-10-train-anchors) (19 Nov; 98 votes) and four 20 Nov variants | 0.495 | — | Rohan 0.495 (393) |
| [flexonafft/casmi26-anchored-spectral-network](https://www.kaggle.com/code/flexonafft/casmi26-anchored-spectral-network) (19 Nov; 96 votes) | — | A code cell is named "0.500 APEX OVERLAY"; no 0.500 score is shown | Igor Zharov 0.495 (489) |
| [k3rn3l/casmi26-v606-apex498](https://www.kaggle.com/code/k3rn3l/casmi26-v606-apex498) (18 Nov) | "498" | Page: Public Score 0.495, Best Score 0.495 (V2) | POINT 0.495 (357) |
| [huangkx666/enveda-p2s-498fork](https://www.kaggle.com/code/huangkx666/enveda-p2s-498fork) (20 Nov) | Markdown: "Fork of k3rn3l/casmi26-v606-apex498 (public LB 0.498)" | Contradicted by k3rn3l's page (0.495) | Leo #3 0.492 (768) |
| [jtheyogi/enveda-casmi26-apex-0498-sovereign](https://www.kaggle.com/code/jtheyogi/enveda-casmi26-apex-0498-sovereign) (18 Nov) | "0498" | Page: Public Score 0.495, Best 0.495 (V1) | "JK #2" 0.492 (1046); last submission 18 Nov 17:02. Not consistent with the page's 0.495; unexplained. |
| [adityaraj0612/casmi26-exp320-sovereign-0498-apex](https://www.kaggle.com/code/adityaraj0612/casmi26-exp320-sovereign-0498-apex) (19 Nov), plus exp321/324 "sovereign gold zenith" | "0498" | Markdown says "Score Target: 0.498+ / 0.500+" | ADITYA RAJ 0.495 (210; 180 submissions) |
| gloriachen0816 "CASMI26 0500 n1c3", "0510 frigid", "0510 trainret(-full)" (17 Nov; team watcher list) | 0.500 / 0.510 | No score evidence | 0.495 (279) |
| ozertuu "👑 [0.500+] CASMI26 Dual-Neural & Physical Isomer" (14 Nov; watcher), retitled "👑 0.492+ ..." by 19 Nov ([page](https://www.kaggle.com/code/ozertuu/0-492-casmi26-dual-neural-physical-isomer)) | 0.500+ | — | 0.495 (212) |
| mohitnehete2005 "CASMI26 Apex 500 SOTA ..." V5-V8 (14-20 Nov; watcher/CLI) | 0.500 | — | JuniorParadox 0.495 (673; 8 submissions) |
| [chyibo/enveda-casmi-0496-fork](https://www.kaggle.com/code/chyibo/enveda-casmi-0496-fork) (20 Nov) and 0495-fork | 0.496 | — | 0.495 (236; 12 submissions) |
| [backtracking/casmi26-0496-current-assets-diagnostic-20261120](https://www.kaggle.com/code/backtracking/casmi26-0496-current-assets-diagnostic-20261120) | 0.496 | — | Le Trong Hieu 0.496 (111) |
| goodpjw2008 "Stack + UNIQ + Probes LB 0.495", gedouluhui "0.495 APEX v80 repro", alexchilton "0.495 60 arms", lbjyang/jacobcascone/moranzavdi/jiyuhao1213/liuzewen123/mraz1006 forks | 0.495-0.496 | — | All at 0.495 (goodpjw2008 296, gedouluhui 289, alexchilton 241, Jacob Cascone 360, Moran Zavdi 211, MINGHUN 243, liuzewen123 226, mraz1006 535, lbjyang 619) |
| [prvsiyan/casmi-fox-analog-propagation](https://www.kaggle.com/code/prvsiyan/casmi-fox-analog-propagation) (21 Nov) | reproduction target 0.495 | Own text: "Fox V2's recorded competition score is 0.488" | prvsiyan 0.488 (1184) |
| [kozykappa/enveda-casmi-2026-local-validation-set](https://www.kaggle.com/code/kozykappa/enveda-casmi-2026-local-validation-set) (21 Nov; 74 votes) | — | Builds a leak-free external validation set (about 400 molecules, 75% NP, MassBank minus `is_casmi_subset` plus the CC0 extlib, structures absent from train) for a planned reranker and confidence gate | 0.495 (408) |
| yw8837 "[0.492 LB] ... LOTUS MSI-L1 Wider Anchor"; ccuuuuy "0.492 Test-Set Network Rerank" (21 Nov) | 0.492 | — | 0.495 (167); 0.492 (888) |

- **Kaggle data datasets updated since 15 Nov that matter** (CLI `kaggle datasets list --search casmi --sort-by updated`, 21 Nov):
  - `flyfish666/casmi26-ms-gpt-20261031-public-assets`, 17 Nov: an offline mirror of the public MS-GPT release (VIKI623/MS-GPT): an MLM, the "official NPLIB1 MIST encoder", an r8 LoRA and a SAFE tokenizer. It states it is "not... a claim of a CASMI score". Author team "Weixuan Liu" 0.495.
  - `n10705013/casmi26-npclass-sidecar` (NPClassifier rerank, 18 Nov; team IDEA 0.495).
  - `xhhuang/casmi26-frigid-clean-src` (FRIGID + ScaledMIST runner, 18 Nov; team wqsh 0.495).
  - `hoowoo/casmi26-*` mirrors of heliosli's datasets, including "analyticon-megx", 17 Nov (team 0.481).
  - `coltondowning/natural-product-structure-library-full` (20 Nov).
  - Source: CLI output; metadata from `kaggle datasets metadata` for the MS-GPT and MEGx mirrors.
- **Earlier field notes:** most public notebooks above 0.46 share Dmitrii Gluzdov's v4g assets: 122 of 133 at ≥0.460 on 29 Oct ([heliosli notebook](https://www.kaggle.com/code/heliosli/casmi26-0-496-public-demo)). The notebook-page score is the best of all versions, so re-runs can score lower ([thread 758596](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/758596), 17 Nov).

### Inferences
- The public ceiling is 0.495-0.496. Every inflated title in the table traces back to the 0.495 family.
- The gap to gold (0.507-0.508) is about +0.012. At roughly +0.004 per rank-2-to-1 move on about 125 public molecules, that is 3 molecules. alexchilton found no single knob worth more than +0.006.
- heliosli's public datasets now carry initialized demo weights. Forks of the "0.496 demo" may not reproduce it, which fits the forks' 0.495 team scores.

### Gaps
- I could not explain why jtheyogi's page shows 0.495 while his team board entry is 0.492.
- I did not open the pages of the gloriachen0816, ozertuu and mohitnehete2005 notebooks to read their displayed scores. Only the authors' team bests were checked.
- How heliosli V1 got 0.496, and which dataset versions it used, is not documented.

## Q4. What has Enveda published (2023-2026) on MS/MS identification, and what do organizer pages and posts say about how the test set was built? Is there a CASMI 2026 organizer paper?

### Takeaway
Organizer facts about the test set:
- About 400 molecules; ~1,500 spectra per the Data page versus ~2,500 per the press release.
- 1-16 spectra per molecule (median 3), all Bruker timsTOF, masses 157-1,159 Da (median 348), 10 adducts.
- Minimal cleaning, nominal collision energies, an electron-mass correction applied only to the hidden set.
- All three novelty classes in both public and private splits; class proportions are secret.
- Molecules are NP-like "real or potential natural molecules and their analogs", generated on Enveda's isolation and profiling platforms.

Enveda's own ML work on MS/MS: multi-scale sinusoidal m/z embeddings (2022/ICLR-W 2023), MS2Mol de novo transformer plus the EnvedaDark set (2023), the PRISM masked-peak foundation model with Microsoft (2024), Enveda-180 (2026, the instrument-matched synthetic library in train) and TIMS-Bench (2026). I found no CASMI 2026 organizer paper. casmi-contest.org was unreachable.

### Cited Findings
**Organizer statements on the test set**
- **Data page** (read 21 Nov; [Data](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/data)):
  - "~1,500 spectra of ~400 molecules, 1–16 spectra per molecule (median 3), all acquired on a Bruker timsTOF".
  - "Monoisotopic masses range from 157 to 1,159 Da (median 348)".
  - Class 1 is in public spectral libraries; class 2 is in PubChem or COCONUT without public spectra; class 3 is not in PubChem and "must be predicted de novo".
  - "the distribution over classes — and which molecule belongs to which class — is hidden".
- **Data page, cleaning:** spectra inconsistent with the known structure/adduct were dropped; spectra with base peak "below 1,000 raw counts" were dropped; peaks above precursor + 2 Da were removed. Ten adducts, listed on the page. [Data](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/data)
- **Data page, focus and libraries:**
  - Focus: "confirmed natural products, hypothesised natural products, natural product analogs, and synthetic molecules that might plausibly occur in nature".
  - enveda-np-examples: 250 common NPs "gathered on the same instruments and processed through the same pipeline as the test spectra".
  - enveda-180: "synthetic drug-like screening compounds, a different region of chemical space from the test molecules".
  - Source: [Data](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/data)
- **Host statements:**
  - Hidden test "roughly similar size" to the visible 400 (11 Nov). [756064](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/756064)
  - Collision energy is nominal; lists mean merged acquisitions (5 Nov). [753419](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/753419)
  - All three classes in both splits; electron-mass correction applied only to the hidden test (13 Oct). [748882](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/748882)
  - Class categories will not be released; they were "used to describe the test set and in no way impact scores"; newer versions of the train sources are allowed (27 Oct). [750684](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/750684)
- **Participant speculation (unverified):** k256.dev (2 Nov 17:21 UTC) suggests class 3 may be concentrated in the private split, citing a 31:69 public/private split. Georgy Mamarin (16 Nov) cites Bengali.AI, where organizers put 88.4% of out-of-dictionary items in the private split. No host confirmation. [755039](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/755039)
- **Overview page** (read 21 Nov; [Overview](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/overview)):
  - Scoring uses RDKit tautomer canonicalization "pinned at 2026.03.3", then an InChIKey14 match.
  - Entry and team-merger deadline 7 Dec 2026; final submission 14 Dec 2026, 23:59 UTC.
  - Prizes $16k/$12k/$9k/$7k/$6k; ≤9 h runtime with internet off.
  - The CASMI name is revived with founders Schymanski and Neumann's permission.
  - Citation authors: David Healey, Christoph Krettler, Tobias Kind, Marie Killian, Seth Drake, Erik DeBloois, Ivy Lightheart, Yojana Gadiya, Pelle Simpson, Daniel Domingo-Fernandez, Viswa Colluru, August Allen, Walter Reade, Ashley Oldacre.
- **Enveda press release, 15 Sep 2026** (Business Wire returned HTTP 403; read via the [Webull mirror](https://www.webull.com/news/15582421858583552); original at [Business Wire](https://secure.businesswire.com/news/home/20260915334355/en/Enveda-Is-Launching-the-Next-AlphaFold-Contest.-This-Time-to-Solve-the-Structures-of-90-of-Biological-Molecules-That-No-One-Can-Identify.)):
  - About 400 molecules represented by about 2,500 spectra, "none previously published", generated on Enveda's "isolation and profiling platforms".
  - Molecules are "real or potential natural molecules and their analogs".
  - Training covers about 2.5 M spectra from 275,000 molecules.
  - Enveda-180 is about 1.16 M spectra from 184,330 synthetic molecules.
  - PRISM is trained on more than a billion spectra, and the contest "helps grow PRISM".
  - David Healey is lead organizer, with support from Schymanski and Neumann.
- **Spectrum-count conflict:** the press release says about 2,500 spectra; the Data page says about 1,500. The visible placeholder has 1,213. Sources: [press mirror](https://www.webull.com/news/15582421858583552) vs [Data](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/data).
- **Bruker customer page:** Enveda has used timsTOF since 2021; the timsTOF Pro 2 is used for structure prediction after LC fractionation of plant extracts; ion mobility gives CCS. No collision-energy settings are given. Page undated. [Bruker](https://www.bruker.com/en/landingpages/bdal/customer-insight-enveda.html)

**Enveda publications**
- **Voronov, Lightheart, Davison, Krettler, Healey, Butler, "Multi-scale Sinusoidal Embeddings Enable Learning on High Resolution Mass Spectrometry Data"**, arXiv 2207.02980 (6 Jul 2022, revised 5 May 2023; ICLR 2023 MLDD workshop oral). Reports library-search SOTA and MS2-to-property prediction. Read via search summary of the arXiv/ICLR pages: [arXiv](https://arxiv.org/abs/2207.02980), [ICLR](https://www.iclr.cc/virtual/2023/12949).
- **MS2Mol (Enveda, ChemRxiv, June 2023):**
  - A generative seq2seq transformer for de novo structures.
  - Released the EnvedaDark set: 226 NPs absent from major databases.
  - Figures from search summaries only; the [ChemRxiv page](https://chemrxiv.org/engage/chemrxiv/article-details/6492507524989702c2b082fc) showed a Cloudflare check, which I did not bypass.
  - The host said on 4 Nov that EnvedaDark "was not in fact published" ([754732](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/754732)).
- **PRISM (announced 29 May 2024 with Microsoft):** "Pretrained Representations Informed by Spectral Masking"; self-supervised masked-peak modelling on about 1.2 B unannotated spectra. From search summaries of [Business Wire](https://www.businesswire.com/news/home/20240529298878/en/Enveda-Biosciences-Announces-Microsoft-Collaboration-and-Reveals-Foundation-Model-to-Read-and-Translate-Chemistry) and the [Notion blog](https://structure-function.notion.site/PRISM-A-foundation-model-for-life-s-chemistry-Enveda-Biosciences-8a3b58b127df4e728978f3e5350e7df5). Neither page rendered for me; no peer-reviewed PRISM paper found.
- **Enveda-180 (Krettler, Kind, DeBloois, Killian, Prince, Taylor, Gadiya, Simpson, Domingo-Fernández, Allen, Colluru, Healey, 2026, ChemRxiv doi 10.26434/chemrxiv.15004319/v1):**
  - An MS/MS + ion-mobility library of drug-like Enamine REAL compounds.
  - The code is MIT; the pipeline reads Bruker `.d` folders; Zenodo code DOI 10.5281/zenodo.20436851.
  - Source: [GitHub README](https://raw.githubusercontent.com/enveda/enveda-180/main/README.md). The preprint page was blocked by the same Cloudflare check.
- **TIMS-Bench (2026 preprint doi 10.64898/2026.05.23.724673; Zenodo v1.0.0, 23 Jun 2026; code github.com/enveda/tims-bench):** benchmarks TIMS metabolomics feature finding and annotation (MZmine, MS-DIAL, MetaboScape) with ground-truth sets. Enveda authorship is inferred from the GitHub org; read via search summaries: [Sciety](https://sciety.org/articles/activity/10.64898/2026.05.23.724673), [Zenodo](https://zenodo.org/records/20816379).
- **CASMI site:** casmi-contest.org failed with a TLS certificate mismatch (served by SourceForge), both with and without "www". A search for a Schymanski/Neumann CASMI 2026 announcement found none. [search result set](https://digg.com/ai/49z7ok8u) (third-party summary only).

### Inferences
- The organizers frame the test as NP-like molecules from Enveda's own isolation pipeline, with enveda-np-examples as the closest proxy and Enveda-180 deliberately off-domain chemically. Instrument-matched but domain-mismatched training is the stated design.
- "Isolation and profiling platforms" plus "analogs" fits heliosli's AnalytiCon-MEGx catalogue prior (Q1): commercial NP catalogue compounds plausibly appear among test molecules. This is a hypothesis only.
- The hosts' 27 Oct statement that classes "in no way impact scores" means class labels are descriptive only; the scorer is a plain MRR over all molecules.

### Gaps
- The ~1,500 versus ~2,500 spectrum counts are not reconciled. They may differ because of cleaning (low-intensity or inconsistent spectra dropped); not verified.
- I could not read the MS2Mol, Enveda-180 and PRISM primary pages (Cloudflare check or 403), so their details rest on search summaries plus the Enveda-180 README.
- There is no organizer statement on class proportions, compound sources (in-house isolates versus purchased standards) or acquisition settings beyond nominal collision energy.
- No 2025-2026 Enveda paper specifically on NP annotation or structure elucidation was found, apart from Enveda-180 and TIMS-Bench.
- casmi-contest.org could not be checked.
