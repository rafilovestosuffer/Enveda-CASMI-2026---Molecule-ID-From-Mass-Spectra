# Run sheet — rhrhrhrhrh, batch 2026-10-12 (Enveda CASMI 2026, team Rafiur Rahman)

Push these from **your own** Kaggle CLI (your token never leaves your machine). Nothing here submits to the
leaderboard. All inputs are public datasets + the competition data, so no dataset sharing is needed.

## 0. Check (once)
```
kaggle --version
kaggle kernels list --mine --page-size 5
```
Your account must show the competition as entered (team merge done 12 Oct).

## 1. GPU job (1 of your 2 GPU slots, ~8 GPU-hours)
E1-v2: GLACIER fine-tune on enveda-180 timsTOF + a **clean** evaluation (truths and decoys never seen by any model).
```
kaggle kernels push -p kernel_e1v2
```

## 2. CPU jobs (free, no GPU quota; ~11 h each)
HOLD-180 PubChem candidate dumps, shards 4..7 of 40 (Rafi's account runs shards 0..3).
```
kaggle kernels push -p kernel_h180_4
kaggle kernels push -p kernel_h180_5
kaggle kernels push -p kernel_h180_6
kaggle kernels push -p kernel_h180_7
```
If Kaggle refuses a push because of a session limit, push the rest after the first ones finish.

## 3. Status
```
kaggle kernels status rhrhrhrhrh/enveda-exp002-glacier-ft-v2
kaggle kernels status rhrhrhrhrh/enveda-exp002-pc-dump-h180-4of40
```
When each is COMPLETE, tell Rafi. Do not change the code or the ids. Do not submit anything.
