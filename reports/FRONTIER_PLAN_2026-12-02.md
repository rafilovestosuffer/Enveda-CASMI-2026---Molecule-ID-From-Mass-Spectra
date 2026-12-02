# Frontier plan on top of child-153 (exp375 + g2m), 2-3 Dec 2026

Read-only lead synthesis of four verified mining passes (arms, solano, others, reservoir). Nothing was submitted, pushed or edited. Scratch evidence is under `C:/Users/Rafi/AppData/Local/Temp/claude/c90cae6b2a46e521/c1284971-f634-4ba9-894f-b4178d9623e2/scratchpad/wf2/` (abbreviated `wf2/`) and `.../scratchpad/wf1/` (`wf1/`).

## Bottom line

- **No child build on top of child-153 passes D-2026-12-02-04 on the evidence we have.** Every mined layer either is already in exp375, is a rank-1 lever whose best public evidence is at most about +0.005 (the bar is +0.016 after a one-candidate probe), is a ranks >= 2 lever that cannot plausibly reach +0.008, or depends on weights with no public training code (DQ risk).
- **No gold recall probe survives.** The one candidate (PCX, PubChem channel depth) was already measured on public in October (pcsub / pcdeep, reading (c)). Its only adoptable branch gives at most about +0.003.
- **Plan: 0 unconditional builds. 1 trigger-conditional reserve build. 3 zero-slot monitors.** Unused slots stay empty, as the audit's 3 Dec item 5 says (`reports/STATE_AUDIT_2026-12-02.md` line ~286).

## 0. Corrections the orchestrator should log (read-only here, so not done)

1. **exp375 runs NPX_LAM 0.35, not 0.38.**
   - Cell 0 sets `NPX_LAM = 0.35`. The NPX cell reads `globals().get('NPX_LAM', 0.38)`, so the 0.38 default never takes effect.
   - Our commit logs print `"lam": 0.35` for both runs: `reports/val/c153/enveda-exp002-c153-exp375-g2m.log` and `reports/val/p153b/enveda-exp002-p153b-exp375.log`.
   - So these are wrong in effect: D-2026-12-02-05 ("equals ps512 except NPX_LAM 0.38"), `reports/STATE_AUDIT_2026-12-02.md` line 48, and `EXP/EXP002/kernels/build_c153_exp375.py` line 4.
   - The child-153 vs P153B reading is unaffected, because both run 0.35. In effect, exp375 = ps512 + NLC + bounded shortlist + ICE/GL v2.
2. **Board numbers.** From `wf1/lb/new/...2026-12-02T10_57_11.csv`: the leader is 0.573 (not 0.569), and rank 22 is 0.532 (0.531 is rank 23). On the 19:18 board (`wf2/vf/lb`) we are rank 846 at 0.513, and rank 22 is still 0.532.
3. **dennis6886's 0.517 is his plain V66AG control (scriptVersionId 377016169), not his tail add-on.** This is UNVERIFIED author markdown in `wf2/nb/dennis6886_casmi26-candidate-rank-stability`.
4. **shalukumari456's 0.516 cannot be pinned to exp375.** exp375, 376, 379, 380 and 382 all ran inside the window in which her best went from 0.512 to 0.516 (`wf2/trail.py`). The P153B control reading is the only way to know what exp375 scores on our account.

## 1. Ranked child builds on top of child-153

### Unconditional builds: none

Why each family fails the binding rule:

| Family | Status | Rule outcome |
|---|---|---|
| CUSTOM w_top/w_mid, ExtLib TAU 0.80, N1C_LAM 0.35, VT kmax 1 + third scorer 0.15, K14 dedup, PubChemLite, ExtLib GNPS/MassBank | already in exp375 at the best value found (alex78 cell 32 arms, exp375 cell 2) | nothing to add |
| APRIOR_KEEP1 False, GBM depth 7, RRF offset 1, NPX 0.38 effective, E180X 1.1, kmax-10 VT, TIMSTOF flip / DUAL 4.5, rishabh knobs + ExtLib2 C, AXV, corroborated_challenger | rank-1 levers; best observed paired public gain +0.004 (alex78 cell 32), most 0 or negative | need a probe and +0.016; none has evidence near it |
| SDR, vt_tail_restore, I1 rank-3 inserts, FORMULA/FIDDLE rank-2 hedge, Stage 12/13, LOTUS activation | ranks >= 2 only | need +0.008 vs a same-day control. SDR shifts at most 3 places (one 3->2 move is about 0.0013); FIDDLE panel delta is exactly 0 and jcag FORMULA fails closed; LOTUS made 0 fills; our rank-3 inserts read 0 on public |
| v66ag analog + agree (incl. dennis / koz517 repackaging) | rank-1 lever; about +0.005 over ps512 (UNVERIFIED, cross-account) | below +0.016, **and** `analog_ranker3.txt` (19-feature lambdarank) has no training code in any pulled notebook (`wf2/vchk4.py`); DQ risk under rulings 742265 / 750612 / 751373 / 753662 |

The audit's planned **F2** slot (child-153 + analog/agree, STATE_AUDIT line 294) should be **dropped**:
- It could never become a final pick (compliance), so a reading changes no decision.
- Its expected effect is below one molecule.
- The analog stage has a 6.5 h cap stacked on exp375's own budget.

### Reserve R1 (build only if its trigger fires): own reimplementation of the pre-VT top-5 head guard

- **Source:** dennis6886/casmi26-candidate-rank-stability (lastRunTime 2 Dec 15:38 UTC; `wf2/nb/dennis6886_casmi26-candidate-rank-stability`, decoded in `wf2/dennis_crs_decoded.ipynb`).
  - The logic is decoded cell 34: `apply_variant(..., 'vt_head_preserve', 5.0)` = `stable_unique(pre_vt[:5] + current)`.
  - **Do not graft the Replay class.** It reads `analog_cands.json` unconditionally with no try/except, and exp375 never writes that file (`wf2/vchk3.py`), so the cell would crash.
  - Reimplement the guard in about 15 lines of our own code instead. It reads exp375's `submission_before_vt.csv` (written by exp375 cell 31 / tier cell) and the final `submission.csv`. Place it as the last cell after ICE/GL, with a sentinel and fail-closed.
- **Trigger:** dennis6886's team best rises to >= 0.525 (+1 molecule over his 0.517 control) on an official CLI board, after a submission made after 2 Dec 15:38 UTC. That would be a free public probe by another author. Without the trigger, the evidence is offline only (+0.01159 on 413 molecules, author claim, UNVERIFIED), and offline panels may only veto.
- **Inputs:** none new. It needs only files exp375 already writes.
- **Runtime risk:** seconds; it runs after the 8.75 h fusion guard, so it must check remaining time and skip if under 10 min.
- **Compliance:** clean (own code, no weights). It does not touch x1full exposure beyond what child-153 already has.
- **Risk note:** it reverts VT rank-1 inserts and the shortlist / ICE/GL swaps in the head. Tier inserts held about 2.5-2.9 RR on public (`wf1/decomp.out`: VNEWO, P136P), so the prior is negative. That is why it is only a reserve.
- **Pre-registered reading** (rank-1 lever, D-2026-12-02-04 (b)):
  1. **One-candidate probe first.** Build a probe kernel on exp375 + g2m that, for molecules where the guard changes rank 1, emits only the guard's new rank-1 candidate. All other molecules are empty. It writes a sentinel row so a void rerun is detectable (memory enveda-probe-void-scale.md).
  2. **Continue only if the probe scores >= 2 units** (>= 0.016 at N about 127). Otherwise close the lever.
  3. **Then the full child** R1 = child-153 + guard, submitted the same day as child-153 (or P153B as control). **Adopt only if R1 - child-153 >= +0.016.** Otherwise close, with no relaxed re-reading.

### Zero-slot monitors (daily, official CLI only)

- `kaggle competitions leaderboard -c enveda-CASMI26-molecule-id-mass-spectra -d -p reports`, joined to `kaggle kernels list --user <u> --sort-by dateRun` for dennis6886, kozykappa, josepedrosolano, alexchilton, shalukumari456 and adityaraj0612.
- **kozykappa/casmi26-0-517-nlc-overlay-ice-gl.** It was RUNNING about 19:20 UTC on 2 Dec. Code cells 0-33 are v66ag (dennis rebuild), and cells 34-35 are exp375's shortlist + ICE/GL.
  - If the kozykappa team best goes >= 0.525, analog/agree + ICE/GL is a free probe. It is still blocked by the analog compliance problem, so the only action would be to consider retraining the analog ranker with our own code. That needs a separate D-entry and is unlikely to fit before 14 Dec.
- **alexchilton 0.517.** The source is still unidentified: the newest CASMI kernel is the 78-arms one (1 Dec 11:14), and two `[Private Notebook]` rows exist. If a new public kernel appears with a layer that is not in exp375, run one fork + control (2 slots) under the rule.

## 2. Gold side bet: recall probe

**None survives.**

The PCX premise ("PubChem channel ranks 6-25 never probed on public; lib >= 0.9 molecules get no PubChem candidates") is false:
- pcsub-c027 scored 0.043 = 5.5 RR (ref 57413868; the channel's full 25 minus engine-1 base keys, all molecules).
- pcdeep-pop scored 0.039 and pcdeep-fp 0.042 (refs 57551581 / 57551590; `EXP/EXP002/children/probes/build_pcdeep.py` lines 33-41). Their pre-registered reading was (c), "unreached mostly class 3" (D-2026-10-22-04).
- exp375 already re-uses channel ranks 6-25 through outsiders.py, which feeds the K14 dedup backfill (cell 02 `OUTSIDER_FILL True`; cell 19 lines 208-214, 303), the safe tail and the pubchem_rank features (`wf2/gr/frozen_all.py` ~2588-2592, ~2757).
- The only adoptable branch is a tail child at slots 11/13/15. It gains at most 3.9 x 1/11 = 0.35 RR, about +0.003, which can never reach +0.008.

All other reservoir sources are closed or already in the pipeline, each with its public reading:
- PC_N1 widening: child-084 0, child-104 -0.006.
- ppm window: max error 7.1 ppm.
- COCONUT: 96.6 % already in the pool.
- Tier depth: 9+ probes.
- Two-step derivatives: +1.6 % reach on windows 18x larger.
- Generators: G1T* 0.000.
- E180: 0.000.
- Networking: 0.001.
- FRIGID: Tanimoto gap.

The gold gap is 2.16-2.41 RR on public (`wf1/decomp.out`; N = 127 assumed), and there is no in-hand source to convert it. **Recommend formally closing the gold side-bet slot** on the existing pcsub / pcdeep / pcdis evidence (orchestrator D-entry). Do not spend a slot on PCX.

## 3. Skip list (with reason)

| Layer | Source | Reason |
|---|---|---|
| ANALOG channel (dump) + AGREE | josepedrosolano/casmi26-v66ag cells 30/32 (= jcag, p518ag; apxag 25/27; dennis / koz517 repackaging) | rank-1; about +0.005 (UNVERIFIED) < +0.016; `analog_ranker3.txt` has no training code -> DQ risk; private "" dataset in josepedrosolano versions |
| Pre-VT top-5 guard | dennis6886 candidate-rank-stability | offline-only evidence; held as reserve R1 with a public trigger |
| vt_tail_restore (cutoff 4) | dennis6886 parent-spectrum-reranking cell 34 | ranks 5-25; cannot reach +0.008; would undo shortlist/ICE/GL tail; crashes without analog_cands.json |
| APRIOR_KEEP1 False | dfenglei p514-keep1f etc.; exp375 cell 2 | rank-1; paired +0.001 / +0.004 / +0.000; dfenglei best stayed 0.514 |
| GBM depth 7 | alexchilton v461-depth7 | 3 of 5 arms -0.006; breaks FROZEN_SHA256 pin |
| RRF offset 1 | 78-arms | +0.001 / -0.002, sign unstable |
| NPX_LAM 0.38 (effective) | jcag, p518ag, p520, exp382 | rank-1, no paired evidence; notebooks running it are not above their authors' bests |
| E180X 1.1 | jcag / p518ag / p520 cell 23 | rank-1, our 25 Nov reading delta 0 (worktree HANDOFF line 759) |
| kmax-10 VT / 47.7M tier | jcag 31, p518ag 31, p520 30 | downgrade of exp375's own tier (drops PS / vtpid); 0.509-era |
| TIMSTOF sign flip + DUAL_MODE 4.5 | jcag / p520 cells 0, 15 | unexplained flip; memory enveda-mass-prior.md gives no support |
| rishabh knobs + ExtLib2 Source C | p518ag cell 0 | rank-1; closed by our expA210; nakhun extlib2 reproducibility UNVERIFIED; author's best 0.509 |
| AXV (APRIOR inside VT comparison) | apxag / apxpl 24 | rank-1, no public number, older base; attaches takumuhata/casmi26-extlib (no generating code) |
| I1 linked-neighbour rank-3 inserts | apxag 28 / apxpl 26 | rank 3 only; networking read 0.001 for us |
| corroborated_challenger shortlist mode | shalukumari exp379 (one-line diff) | rank-1 vs exp375; docs term is a fame prior (memory enveda-fame-bias.md); no separating reading |
| SDR | adityaraj exp381 cell 27 | ranks 2-25, max shift 3; not like-for-like (block `_swap_to_ours` vs exp375 dual-neural) |
| FORMULA / FIDDLE rank-2 hedge | jcag 33 / p520 31 | fails closed (jcag) / panel delta 0.00000 (p520) |
| Stage 12 Sovereign + Stage 13 de novo | p520 32-33 | ranks >= 3, no positive reading, 2400 s budget |
| LOTUS backfill activation | qwertykeypadapple/casmi26-lotus-candidates | 0 fills in jcag / p518ag logs; no build script; licence UNVERIFIED |
| linalg cache | ozertuu/quantum-sim-linalg-cache | read by nothing; opaque 1 GB input containing `submission.npz`; never attach |
| PCX PubChem depth | own | already probed (pcsub / pcdeep); adoptable branch at most +0.003 |
| alexchilton 0.517 line | private | no public code |

## 4. Runtime and compliance notes for child-153 itself (no action, for the record)

- Commit runs on the visible 400-molecule test: child-153 notebook end about 2,479 s, P153B about 2,291 s (log timestamps at nbconvert, `reports/val/c153/...log`, `reports/val/p153b/...log`). The g2m cell took 167 s (`reports/val/c153/c153_check.json`). Hidden-rerun wall time is UNVERIFIED. Any added cell must sit after ICE/GL and check remaining time.
- child-153 still attaches `ishankarnick/casmi-scorer-x1full` (public code 403, forum 762314 unanswered) and vt0 / vtlp / vtpid. That is why Pick B stays child-113 (D-2026-12-02-06). None of the layers above changes that exposure, and none should add new unreproducible inputs.

## 5. Unverified

- Per-version public scores of v66ag, jcag, p518ag, apxag, apxpl, exp375-382 and dennis versions (the API returns none). All notebook-to-score links come from team-best timing.
- The hidden-rerun runtime of exp375 / child-153.
- Whether dfenglei's keep1f and dennis's head_preserve versions were ever submitted.
- vtpid generating-code status; the LOTUS licence; DeeperNet CC BY-NC-SA coverage under 760376.
- Public N (127 vs 267).
