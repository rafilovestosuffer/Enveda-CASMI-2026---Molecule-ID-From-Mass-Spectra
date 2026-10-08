# Leaderboard policy (Enveda CASMI 2026)

**Dated:** 17 Sep 2026. Pause persist; the command itself was **not** run.

## Allowed

Rafi joined (human claim; CLI `userHasEntered` last verified **False**) and explicitly authorized official CLI leaderboard for **this contest only**:

- Slug: `enveda-CASMI26-molecule-id-mass-spectra`
- Wrapper: `python scripts/kaggle_ops.py leaderboard` (`--csv`, `--download` → `reports/`)
- Official CLI:

```
kaggle competitions leaderboard -c enveda-CASMI26-molecule-id-mass-spectra -s
kaggle competitions leaderboard -c enveda-CASMI26-molecule-id-mass-spectra -v
kaggle competitions leaderboard -c enveda-CASMI26-molecule-id-mass-spectra -d -p reports
```

- Own public scores: `python scripts/kaggle_ops.py own-submissions`  
  (`kaggle competitions submissions -c enveda-CASMI26-molecule-id-mass-spectra`)

**Purpose:** CV ↔ own-public **calibration** and **gold-cutoff / field-size math** (field already &gt;250: Featured gold is top 10 + 0.2%). Not “we are 2nd by 0.002” ranking games. Do not paste hundreds of team names into chat.

## Forbidden

- **DATATHON / REACT** and every other contest’s leaderboard unless Rafi authorizes that slug separately. Do not edit DATATHON `CLAUDE.md` from this repo. DATATHON still forbids live LB.
- **HTML scrape** of kaggle.com (including the leaderboard page). Official Kaggle CLI only.
- Auto-submit. `kaggle competitions submit` is never run by this repo.
- Sending competition spectra, labels, or raw rows to LLM APIs.

## Wrapper behavior (`scripts/kaggle_ops.py`)

As of this pause persist (after `reports/join_session.md`): the wrapper **allows** an Enveda `leaderboard` subcommand and **refuses** other `-c` slugs and leaderboard argv that omit this contest. Join-session snapshot described the **old** refuse-all state; that is historical.

Do not run the leaderboard command while work is paused. See `HANDOFF.md`.
