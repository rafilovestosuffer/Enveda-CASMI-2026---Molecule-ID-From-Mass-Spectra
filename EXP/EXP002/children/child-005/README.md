# child-005: v18 + natural-product catalogue bonus (main list)

- **Parent:** v18 fork, public 0.433.
- **One lever:** `NP_BONUS = 0.5` × [the pool candidate is in LOTUS or NPAtlas], added in v18's top-60 popularity re-rank (`z + 0.15·pop`).
- **Evidence:**
  - expA20 (fold-safe FPNet, 12k held-out queries):
    - NP answers: MRR 0.467 → 0.540
    - non-catalogue answers: 0.815 → 0.812
  - fold0_np replay on top of global pop: +0.015 (CI −0.022 to +0.019, not significant)
- **Expected:** about +0.01 if the hidden test answers are mostly catalogued NPs. Low risk.
- **Fallback:** if `pool_np` can't be loaded, the bonus is 0, so it behaves as v18.

Result: (pending)
