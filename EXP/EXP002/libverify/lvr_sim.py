"""Library-verified rejection (LVR): spectral similarity used both for calibration and in the scoring notebook.

Self-contained numpy re-implementation of weighted spectral-entropy similarity (Li et al., Nat Methods 2021,
doi:10.1038/s41592-021-01331-z; reference implementation ms_entropy 1.5.3): clean (drop peaks at or above
precursor - 1.6, centroid (chain-merge peaks closer than 0.05 Da), 1 % noise floor, sum-normalise), entropy weighting, one-to-one
peak matching within 0.02 Da. Because centroiding leaves peaks >= 0.05 Da apart, nearest-neighbour matching
at 0.02 Da is one-to-one, so it is done with searchsorted (vectorised).
"""
import numpy as np

TOL = 0.02
MIN_DIFF = 0.05
NOISE = 0.01
LN4 = np.log(4.0)


def _centroid(m, i, min_diff=MIN_DIFF):
    """Vectorised centroiding: m sorted; consecutive peaks closer than min_diff form one group (chain merge);
    a group becomes one peak at its intensity-weighted mean m/z with the summed intensity."""
    if len(m) < 2:
        return m, i
    gap = np.diff(m) >= min_diff
    if gap.all():
        return m, i
    gid = np.concatenate([[0], np.cumsum(gap)])
    w = np.bincount(gid, weights=i)
    mz = np.bincount(gid, weights=m * i) / w
    return mz, w


def clean(mz, it, prec):
    m = np.asarray(mz, dtype=np.float64)
    i = np.asarray(it, dtype=np.float64)
    if m.size == 0 or m.size != i.size:
        return None
    ok = np.isfinite(m) & np.isfinite(i) & (m > 0) & (i > 0)
    if prec is not None and np.isfinite(prec) and prec > 0:
        ok &= m < prec - 1.6
    m, i = m[ok], i[ok]
    if m.size == 0:
        return None
    o = np.argsort(m)
    m, i = _centroid(m[o], i[o])
    keep = i >= NOISE * i.max()
    m, i = m[keep], i[keep]
    if m.size == 0:
        return None
    i = i / i.sum()
    # entropy weighting
    s = -np.sum(i * np.log(i))
    if s < 3.0:
        w = 0.25 + 0.25 * s
        i = np.power(i, w)
        i = i / i.sum()
    return m, i


def _h(p):
    p = p[p > 0]
    return float(-np.sum(p * np.log(p)))


def entropy_sim(a, b, tol=TOL):
    """a, b: cleaned (mz, intensity) tuples from clean(). Returns weighted entropy similarity in [0, 1]."""
    if a is None or b is None:
        return 0.0
    ma, ia = a
    mb, ib = b
    j = np.searchsorted(mb, ma)
    jl = np.clip(j - 1, 0, len(mb) - 1)
    jr = np.clip(j, 0, len(mb) - 1)
    dl = np.abs(ma - mb[jl]); dr = np.abs(ma - mb[jr])
    jn = np.where(dl <= dr, jl, jr)
    dn = np.minimum(dl, dr)
    hit = dn <= tol
    if not np.any(hit):
        return 0.0
    # guard one-to-one (holds after 0.05 Da centroiding; keep the closest a for any shared b)
    ai = np.nonzero(hit)[0]; bj = jn[hit]
    if len(np.unique(bj)) != len(bj):
        o = np.lexsort((dn[ai], bj))
        ai, bj = ai[o], bj[o]
        first = np.ones(len(bj), bool); first[1:] = bj[1:] != bj[:-1]
        ai, bj = ai[first], bj[first]
    pa = ia[ai]; pb = ib[bj]
    # 2H(merged) - H(a) - H(b) with merged = (a + b) / 2: unmatched peaks contribute p*ln2 each,
    # matched pairs contribute 2*h((pa+pb)/2) - h(pa) - h(pb) with h(x) = -x ln x.
    m = (pa + pb) / 2.0
    ha = -(pa * np.log(pa)); hb = -(pb * np.log(pb)); hm = -(m * np.log(m))
    tot = np.sum(2 * hm - ha - hb) + np.log(2.0) * (2.0 - pa.sum() - pb.sum())
    return float(max(0.0, min(1.0, 1.0 - tot / LN4)))
