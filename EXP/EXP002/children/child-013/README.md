# child-013

Parent: c001 v18 (public 0.433).

One change: if `lib_max < 0.5`, move a same-formula isomer from the top 5 to rank 1 only when both ICEBERG and GLACIER beat the current head by more than 0.02.

Hypothesis: pool-absent molecules are the right formula and the wrong isomer. Promoting the isomer both forward models agree on raises dbdrop rank-1, and the margin is high enough that the lib class does not move.

Result: `result.json`. Lib delta 0. dbdrop +0.0238, 95% CI +0.0089 to +0.0407. Not submitted. Day-4 submits stay c009 then c008.
