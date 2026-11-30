## Ours: linked-neighbour analogue candidates (ranks 3+)

For every pair of test molecules whose spectra match (the N-1c rule: modified cosine ≥ 0.6 on ≥ 6 peaks), when one side's
rank 1 has a library match ≥ 0.825, each single edit of that answer is made with RDKit and the products whose neutral mass fits
the other side's precursor (≤ 10 ppm) are offered to it: up to two per molecule, at rank 3. A product already lower in the list
moves up; ranks 1 and 2 stay as the pipeline ranked them. If anything fails during scoring, the pipeline's own submission is kept.
