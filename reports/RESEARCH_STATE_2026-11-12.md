# Enveda CASMI: research state and work completed, 12 Nov 2026

Gold remains open. The current best is **child-098, public 0.487**. This session
continued the research with a new measured experiment and runnable validation
code. No submission, new cloud job, frozen-split change, or model-weight change
was made. No competition spectra or labels were sent to an external service.

## Verified current position

Official CLI only, Enveda contest only. The 12 Nov 06:47:59 UTC snapshot
(12:47:59 Dhaka) contains 5,165 ranked teams. CUET_AL_Masaar is rank 633,
public 0.487. Under the project's planning formula, gold cutoff rank 20 has
score 0.497; 18 teams are above that score and two are tied there. At the
displayed precision, 0.498 would clear that tie: **+0.011 above our current
best**. This is public-board calibration, not a prediction of private medals.

The official own-submission list has 94 records (93 with completed scores and
one error in the historical list); latest and best remains ref 58157293,
child-098, submitted 9 Nov 08:19 UTC. `userHasEntered` is True. Raw CLI outputs
and the downloaded board are saved locally; the compact verified reading is
`reports/val/expA212/current_position.json`.

## What is actually live

- Main is `becaeac` at session start. Its newest locked result is expA211 FAIL.
- The newer production line is in `.claude/worktrees/deep-research-gold-0d691a`,
  branch head `02140e1`: child-094/095/096 at 0.481, child-098 at 0.487, and
  the unsubmitted child-099 **rank-2 band**. This is different from the rejected
  source-C draft also called child-099 in `tmp/c099_1109`.
- Child-098 is child-096 plus A/B external-reference rank-1 promotion at cosine
  0.80, four matched peaks, with `library_max >= 0.90` protection. Child-096
  inherits the larger PubChem shortlist, mass prior/band and neural scoring
  from the earlier public-pipeline fork. Attribution remains in the project.
- Child-099 adds a 0.70–0.80 cosine band at rank 2. Its prior discovery result
  was +0.0091 NPX dbdrop, CI above zero, with 4/1,200 HOLD fires. Those lists
  are still the older cached lineage, not a current production replay.
- The 9 Nov handoff says the primary GPU quota next resets **14 Nov 06:00
  Dhaka**. That quota statement was not freshly queried this session. The
  candidate remains prepared, not submitted or newly scheduled here.
- The checkout is dirty with substantial pre-existing code and report changes.
  The session created `C:\Users\Rafi\Desktop\ENVEDA-CASMI-gold-20261112`, branch
  `codex/gold-research-20261112`, and merged main plus the live Claude line there
  (merge commit `37aeb5b`). Both decision histories were retained and the
  original dirty checkout and Claude worktree were not reset. The pulled
  child-098 code matches the consolidated notebook exactly; child-099 changes
  only configuration and the overlay. All 32 code cells compile.

## Validation is the main structural limitation

The available complete NPX lib/dbdrop caches are **child-020 lineage**. The
full current child-098 evidence and lists on all 250 NPX identities are absent;
full nospec remains missing. The child-098 downloadable commit output is the
12-molecule smoke with 388 placeholder rows. It is not the hidden scoring
rerun's final output and cannot be used to measure current full-pipeline MRR.

Even the old NPX harness carries explicitly documented pretrained-model
exposure. It is useful for paired diagnostics and harm checks, not proof of
performance on novel private molecules. HOLD-180 supplies a complementary
instrument-matched negative/control population. Natural-product examples
have much greater public-library coverage than HOLD; their large external-hit
gains must not be projected to the hidden test set.

The next production improvement must therefore earn both a useful new signal
and a current-pipeline, three-mask reading. A passed old-list lab is not an
automatic submission gate. No missing result is treated as a zero or a pass.

## Research choices

| Direction | Evidence and decision |
| --- | --- |
| More scorer members / fingerprint reranking | Already failed: child-087 0.467, child-093 0.475; SIM-FP negative. No repeat. |
| Hand fragment features / MetFrag-lite | expA178 and expA181 failed the isomer/list guards. No repeat. |
| GNPS source C expansion | expA210 had 24/1,200 HOLD false fires against ceiling 6. Closed; no retuning. |
| Adduct/polarity pattern prior | expA211 confirm delta +0.0008 with CI crossing zero. Closed. |
| Existing A/B libraries, entropy similarity | expA212 completed: one correct new reference, already at rank 1; delta 0 on both NPX masks, 0/1,200 HOLD false fires. **FAIL; no retuning.** |
| MARLIN generation | Reviewed primary paper, repository README/config and augmentation scripts. Research lead only; not admitted to this pipeline. |

**Entropy rationale.** Li et al. introduced an entropy-based similarity and
tested it against alternative library-search scores. The authors' current
implementation recommends precursor exclusion, centroiding, and noise
removal. This motivated a training-free test on the *existing* A/B references,
not new weights or the rejected library C. No accuracy claim from their
benchmark is transferred to CASMI. Sources:
https://doi.org/10.1038/s41592-021-01331-z and
https://msentropy.readthedocs.io/en/latest/classical_entropy_similarity.html.

**MARLIN audit.** The primary README reports about 34 seconds per spectrum on
an L40S at 384 decodes, which is already about 3.8 hours for 400 spectra on that
hardware, before the rest of our pipeline. That is not a T4 timing prediction.
The released evaluation config sets `mass_source: true_mass`; any legitimate
future pilot must use measured precursor/adduct mass. Its DreaMS encoder was
augmented with ICEBERG-simulated spectra, but the inspected preparation/training
scripts do not identify the simulator checkpoint needed to establish a
NIST-free provenance chain. No weights were downloaded or run. Sources:
https://arxiv.org/abs/2607.04774,
https://github.com/du-lab-data-science/MARLIN,
https://api.github.com/repos/du-lab-data-science/MARLIN/contents/src/marlin/configs/infer_nplib1_dreams.yaml.

## Concrete work from this session

1. Registered expA212 before entropy matches; wrote the matcher and evaluator.
   The matcher uses the authors' `ms_entropy==1.5.3`, streams the local training
   parquet in bounded batches, and records input, code and frozen-marker hashes.
   It searched 324,884 reference spectra over 1,200 HOLD identities and 251 raw
   NP groups (250 metric identities) in **133.016 seconds** on local CPU.
2. Added numerical and evaluation-contract tests: identity/disjoint spectra,
   precursor exclusion, centroiding, one-to-one matching, independently merged
   duplicate identities, baseline mismatch rejection, and insertion semantics.
3. Tested the **actual** notebook overlay function from each of child-098 and
   child-099 on ten synthetic cases. Both pass. Child-099's test exercises four
   band matches, two actual rank-2 changes, a strong rank-1 promotion, protected
   heads, existing top-2 hits, wrong polarity, insufficient peaks and mass misses.
   This adds coverage to the previous smoke, which had zero band fires. It is
   runtime correctness evidence, not an empirical improvement claim.
4. Corrected expA212's evaluator to use the official stereo-stripped tautomer
   key for candidate scoring. Its first evaluation stopped before a verdict on
   a reference-key discrepancy. All 250 frozen label keys and assignments agree
   under both functions; the discrepancy is in reference representation. No
   split or label file was modified and no threshold was changed.

Experiment reading and runnable commands are in
`reports/expA212_result_2026-11-12.md`. Raw match tables remain under ignored
`tmp/extlib_entropy_212`; report JSON files contain aggregate statistics only.

## Next decision

The solid path is to make the existing child-098/099 line measurable on a
production-matched NPX manifest with all masks, then apply its existing gates.
The exploratory path in this cycle was expA212's fixed entropy fallback; its
zero-gain result does not justify integration. Do not revive failed variants by
renaming them or choosing thresholds after this reading. Keep the user's
current limits: no NIST-trained weights, free Kaggle compute for cloud runs,
at most two gated submits/day, official CLI, unchanged frozen CV.

Neither gold nor a higher public score has been achieved in this session.
