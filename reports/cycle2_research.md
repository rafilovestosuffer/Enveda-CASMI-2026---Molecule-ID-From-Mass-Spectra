# Cycle 2 research — structure index after the first kernel

Written 24 Sep 2026. Not a leaderboard score. No competition spectra or SMILES.

## What is already measured

Child-004 public-GNPS leave-InChIKey14-out MRR@25 is **0.263** (400 queries). The exclusive hole that moved when the isomer list grew is **formula-OK, true SMILES not in the index**: 17.2% → **11.0%** of 400 after the time-capped ChEBI all-star lite parse (240 s, then union with 3-star). Index on disk: **39,958** compounds / **20,654** formulas. Child-002 also showed that when the formula is right **and** the SMILES is in the index, the hit rate on that slice was 170/170. Coverage of the structure list is the lever. A second retriever on the same list is not.

Frozen real-train OOF (child-005) fitted 15,000 library spectra and predicted, then the score join failed. A patched rerun is in progress. Do not copy 0.263 into that cell.

## License-checked options

| option | what it adds | license as checked | use now? |
| --- | --- | --- | --- |
| Uncapped ChEBI lite, then full SDF if the hole stays large | Same CC BY 4.0 structures, no new source family. FTP 14 Aug 2026: `chebi_lite.sdf.gz` 64 MB, `chebi.sdf.gz` 139 MB, `chebi_lite_3_stars.sdf.gz` 15 MB. | **CC BY 4.0** ([OBO](http://obofoundry.org/ontology/chebi.html), [ChEBI LICENSE](https://github.com/ebi-chebi/ChEBI/blob/master/LICENSE), [FTP listing](https://ftp.ebi.ac.uk/pub/databases/chebi/SDF/)) | **Yes. First.** Already wired. Remove the 240 s cap. Keep the 3-star union so coverage cannot fall. |
| COCONUT 2.0 Zenodo snapshot (Oct 2024) | Natural-product structures. SDF zip **287.7 MB**. | File page says **CC BY 4.0** ([Zenodo 13897048](https://zenodo.org/records/13897048)) | **Later, after ChEBI full.** Do not take the Aug 2026 website dump just because the download page says CC0. Maintainers wrote that source databases inside COCONUT can still be non-commercial (NP Atlas, KNApSAcK) and should be filtered for commercial reuse ([GitHub issue 767](https://github.com/Steinbeck-Lab/coconut/issues/767), closed 1 Jun 2026). |
| LOTUS | NP structures, on the order of 2e5 PubChem annotations (source page updated 26 Aug 2026). | Initiative states **CC0** ([lotus.nprod.net](https://lotus.nprod.net/), [eLife 70780](https://elifesciences.org/articles/70780), [PubChem source 25132](https://pubchem.ncbi.nlm.nih.gov/source/25132)) | After ChEBI. Prefer the frozen Zenodo dump cited by eLife (10.5281/zenodo.5794106) over a live scrape. |
| PubChem CID-SMILES | Broadest formula coverage. FTP file listed **1.4 GB** (31 Aug 2026). | Not a blanket public-domain grant. NCBI says PubChem includes contributor-licensed material ([NCBI policies](https://www.ncbi.nlm.nih.gov/home/about/policies/), [PubChem downloads](https://pubchem.ncbi.nlm.nih.gov/docs/downloads)). | **No for this cycle.** Size and mixed contributor terms. |
| NIST | Spectral library | Not freely public | **No.** |

## What not to open next

Focal loss, class reweight, inference-time correction, EMA, and an ensemble of the same retriever stay off. A 30B de novo generator does not fill an 11% “missing from the list” hole inside a 9-hour internet-off notebook. MSNovelist-style generation stays behind a larger licensed structure list (H02).

## Order

1. ~~Patched frozen OOF~~ → child-005 **0.004** measured.
2. ~~Uncapped ChEBI lite~~ → **killed** (child-010/012 ≈0.206 vs keep 0.263; child-013 formula-top3 **0.154**). Live index stays 39,958. Do **not** run `--source full` as a drop-in.
3. ~~Larger novel-holdout train library~~ → child-014 25k **0.000 kill**. Keep 15k.
4. **Now:** different lever before another submit — public spectral DB scale for the kernel, or ranking-safe NP structures (LOTUS / filtered COCONUT) only after a ranking fix exists. Fix also landed: `find_structure_index_path` must not prefer `chebi_uncapped/`.
