import csv
DL = "DECISION_LOG.md (production worktree)"
ES = "main EXP_SUMMARY.md"
SUB = "official CLI own submissions (wf1/subs_all.csv)"
HO = "production HANDOFF.md"
# lever, ids, group, offline panel, offline delta, offline ci, public child, public parent, offline source, notes
R = [
 # HOLD-180 (leak-free enveda-180 synthetic library; weak base)
 ("E1 weight 1 in PubChem cross-formula reorder", "child-020 vs child-015", "HOLD", "HOLD-180 fwd_hold PC-list shards 0-3 (4-7: +0.045)", 0.030, "[+0.023,+0.038]", 0.439, 0.439, ES + " expA59", "candidate-list gain; final-list NPX replay +0.0001"),
 ("PubChem pass-2 shortlist PC_N1 5k->15k", "child-082 vs child-078b-a", "HOLD", "HOLD-180 H final slot (expA182)", 0.0215, "[+0.0177,+0.0255]", 0.466, 0.466, DL + " D-2026-10-29-08", ""),
 ("PubChem pass-2 shortlist PC_N1 5k->15k on m1", "child-084 vs child-083", "HOLD", "HOLD-180 H final slot (expA182)", 0.0215, "[+0.0177,+0.0255]", 0.477, 0.477, DL + " D-2026-11-01-02", ""),
 ("PubChem M45 mass band", "child-096 vs child-094", "HOLD", "HOLD-180 (expA195 M45 vs A1)", 0.0039, "[+0.0023,+0.0055]", 0.481, 0.481, DL + " D-2026-11-08-05 / D-2026-11-09-00", ""),
 ("PC_N1 15k + M45 band on network notebook", "child-104 vs child-100", "HOLD", "HOLD-180 expA182 + expA195 (sum)", 0.0254, "sum of two readings", 0.486, 0.492, DL + " D-2026-11-19-01", "offline = sum of two separate HOLD readings"),
 ("sanpier neural rerank w0.15 off3", "child-078 vs child-064b r3", "HOLD", "HOLD-180 H (leaky model)", 0.0001, "[-0.0002,+0.0003]", 0.465, 0.465, DL + " D-2026-10-25-06", ""),
 ("neural rerank recipe (a) RRF 0.25 off1", "child-078b-a vs child-064b r3", "HOLD", "HOLD-180 H (own E16 stand-in)", 0.0004, "n/a", 0.466, 0.465, DL + " D-2026-10-26-06", "N_lib -0.0003, N_dbdrop -0.0012"),
 ("E1 third re-scorer in block fusion E5 + library guard", "child-147 vs child-146", "HOLD", "HOLD-180 hold half (expA234)", 0.0468, "[+0.0391,+0.0548]", 0.507, 0.512, DL + " D-2026-12-01-13", "86 W / 0 L rank-1 on HOLD"),
 ("E1 third re-scorer E5 on own-prior line", "child-148 vs child-145", "HOLD", "HOLD-180 hold half (expA234)", 0.0468, "[+0.0391,+0.0548]", 0.504, 0.506, DL + " D-2026-12-01-13", ""),
 ("E1 weight 3.0 (W30) vs E5", "child-149 vs child-147", "HOLD", "HOLD-180 hold half, second use (expA235)", 0.061, "[+0.052,+0.071]", 0.474, 0.507, DL + " D-2026-12-01-16", "116 W / 3 L rank-1 on HOLD; moves rank 1 of 17% of HOLD molecules"),
 # NPX / fold0_np famous panels
 ("engine-2 fusion off (alpha 0)", "child-001 vs v18 c001", "NPX", "fold0_np nospec_fs", 0.192, "[+0.159,+0.224]", 0.374, 0.433, ES + " expA30 / expA32", ""),
 ("S1 learned PubChem-tier ranker", "child-006 vs v18 c001", "NPX", "simulated dbdrop PC-list (hold x NP, no NP bits)", 0.090, "[+0.081,+0.100]", 0.432, 0.433, ES + " expA37 / expA46", ""),
 ("lib-hit forward rerank off", "child-007 vs v18 c001", "NPX", "fold0_np lib", 0.034, "[+0.018,+0.052]", 0.433, 0.433, ES + " expA41 / expA45", ""),
 ("PubChem promotion rel>150", "child-012 vs child-009", "NPX", "expA67 pooled 5 panels", 0.0001, "NPX dbdrop [0,+0.0013]", 0.443, 0.439, DL + " D-2026-10-15-01", ""),
 ("cross-formula PubChem reorder ICE+GL", "child-015 vs child-009", "NPX", "fold0_np dbdrop replay (expA51)", 0.011, "[+0.004,+0.022]", 0.439, 0.439, ES + " expA51 / expA58", "lib +0.002, nospec -0.0007"),
 ("learned PubChem-lead gate", "child-016 vs child-015", "NPX", "fold0_np dbdrop (expA52 t0.7)", 0.024, "[+0.009,+0.041]", 0.415, 0.439, ES + " expA52 / expA58", "nospec -0.0036"),
 ("E1 in PubChem reorder (final-list replay)", "child-020 vs child-015", "NPX", "NPX full dbdrop production replay (expA59)", 0.0001, "3 W / 3 L vs c009", 0.439, 0.439, ES + " expA59", ""),
 ("engine-2 metric-keyed rank-2 hedge", "child-026 vs child-025", "NPX", "expA67 pooled (expA71 dbdrop -0.0169, 0 W / 37 L)", -0.0098, "CI<0 on 4/5 panels", 0.450, 0.448, DL + " D-2026-10-15-01; " + ES + " expA71", "only offline-negative lever that went public"),
 ("E1 in final-list rerank (chosen by pooled delta)", "probe final (c028 top-1) vs probe final-c027", "NPX", "six-panel pooled (nospece2 -0.0189 [-0.040,-0.0008])", 0.0063, "pooled; nospece2 CI<0", 0.393, 0.417, DL + " D-2026-10-17-03 / D-2026-10-18-06", "top-1-only probes"),
 ("engine-1 generated top-1 at rank 2", "child-029 on c027 vs child-027", "NPX", "NPX dbdrop (expA76)", 0.011, "lib 0, class-3 +0.023", 0.450, 0.450, SUB + " description", ""),
 ("class-aware arbiter, switch to pool/generated only", "child-038 vs child-027", "NPX", "nospece2 (expA105 filter)", 0.0173, "class-3 +0.1026; dbdrop -0.0001", 0.441, 0.450, DL + " D-2026-10-17-04 / D-2026-10-18-06", ""),
 ("class-aware arbiter + genr2", "child-040 vs child-027", "NPX", "NPX dbdrop (expA96)", 0.170, "nospece2 +0.028", 0.441, 0.450, DL + " D-2026-10-17-02 / D-2026-10-18-06", ""),
 ("engine-1 generator config D", "child-042 vs child-040", "NPX", "class-3 sim (expA109)", 0.113, "[+0.076,+0.153]", 0.434, 0.441, DL + " D-2026-10-17-06 / D-2026-10-18-06", "lib -0.0083 (do-no-harm failed)"),
 ("E1 for forward-model-blind molecules (e1gap_lock)", "c053-c028 vs c053-c027", "NPX", "expA72 pooled", 0.0053, "no panel CI<0", 0.454, 0.454, DL + " D-2026-10-18-11 / D-2026-10-22-09", "second reading c053-c047c028 - c053-c047 = +0.001"),
 ("Ertl NP-likeness 0.25 in PubChem order", "child-056 vs c053-c027", "NPX", "NPX PubChem windows with popularity", 0.003, "CI90 [+0.0003,+0.007]", 0.453, 0.454, DL + " D-2026-10-19-06", ""),
 ("DreamsFP D2 in PubChem order", "child-054-d2 vs c053-c027", "NPX", "NPX PubChem windows with popularity (fp-only +0.046)", -0.003, "[-0.009,+0.003]", 0.453, 0.454, DL + " D-2026-10-20-03", "deployed config has popularity"),
 ("D2 forward-model gap rerank (dfpgap)", "child-057 vs c053-c027", "NPX", "c027 stack replay pooled (expA127-d2)", 0.0033, "n/a", 0.449, 0.454, HO + " (dfpgap entry)", ""),
 ("r2b DreamsFP in PubChem order", "child-062b vs child-060b", "NPX", "NPX PubChem windows with popularity (fp-only +0.066)", -0.0022, "[-0.0082,+0.0038]", 0.463, 0.464, DL + " D-2026-10-22-06", ""),
 ("PC_N1 15k (NP hold panel N)", "child-082 vs child-078b-a", "NPX", "N NP hold panel 2,818 (expA182)", 0.0076, "[+0.0051,+0.0105]", 0.466, 0.466, DL + " D-2026-10-29-08", "same pair as HOLD row"),
 ("ExtLib rank-1 overlay TAU 0.80", "child-098 vs child-096", "NPX", "NPX dbdrop (expA196)", 0.240, "[+0.200,+0.280]", 0.487, 0.481, DL + " D-2026-11-09-02 / -04", "HOLD-180: 0 fires (cannot measure)"),
 ("ExtLib rank-2 band", "child-099 vs child-098", "NPX", "NPX dbdrop (expA197)", 0.0091, "[+0.0028,+0.0167]", 0.486, 0.487, DL + " D-2026-11-09-06 / D-2026-11-15-01", ""),
 ("vendor reference-standard prior", "child-103 vs child-100", "NPX", "NPX dbdrop K3 (expA217)", 0.069, "[+0.046,+0.093]", 0.468, 0.492, DL + " D-2026-11-17-02 / -03", "30 W / 0 L"),
 ("r2b in tier logits 1/3", "P136D vs P136P", "NPX", "NPX PubChem windows fp-only (expA144)", 0.066, "[+0.046,+0.086]", 0.022, 0.023, DL + " D-2026-12-01-01 / -06", "tier-only probe"),
 ("r2b in tier logits full", "P136R vs P136P", "NPX", "NPX PubChem windows fp-only (expA144)", 0.066, "[+0.046,+0.086]", 0.021, 0.023, DL + " D-2026-12-01-01 / -06", "tier-only probe"),
 # other single-population panels
 ("E1 GLACIER fine-tune on all adducts", "child-002 vs v18 c001", "E1-decoy", "E1 held-out hard-decoy MRR (expA31; decoy leak)", 0.159, "[+0.140,+0.179]", 0.424, 0.433, ES + " expA31 / expA36", "fold0_np pipeline A/B -0.0005 (expA35)"),
 ("GLACIER-E1 in tier re-order w1", "P126GE vs P126A", "E1-decoy", "E1 held-out same-formula MRR (expA31)", 0.159, "[+0.140,+0.179]", 0.025, 0.021, DL + " D-2026-11-28-01 / D-2026-11-29-08", "tier-only probe"),
 ("GLACIER-E1 in tier re-order w2", "P126GE2 vs P126A", "E1-decoy", "E1 held-out (expA31)", 0.159, "[+0.140,+0.179]", 0.019, 0.021, DL + " D-2026-11-30-01", "tier-only probe"),
 ("ICESWAP forward-model rank-1/2 swap", "child-115 vs child-112", "MassBank", "expA218 MassBank replay 226 molecules", 0.013, "net +6 of 213; CI90 net [0,+13]", 0.470, 0.505, DL + " D-2026-11-23-05 / D-2026-11-24-01", ""),
 ("third scorer member (own retrain)", "child-087 vs child-086", "scorer-diag", "expA191 kit holdout diagnostic", 0.018, "[+0.002,+0.034]", 0.467, 0.480, DL + " D-2026-11-03-05 / D-2026-11-08-00", "diagnostic used as guard only"),
 # class-3 / generator labs
 ("r2b class-3 insert at rank 3", "child-064b r3 vs child-060b", "C3-lab", "lab v5 sim1x nplib (np +0.010)", 0.031, "n/a", 0.465, 0.464, DL + " D-2026-10-22-07", ""),
 ("SWAP products in engine 1, all molecules", "child-066 vs child-060b", "C3-lab", "SWAP lab recall nplib 24.3%->43.8% (expA131)", 0.195, "recall points, not MRR", 0.414, 0.464, HO + " (expA131); " + DL + " D-2026-10-24-19", "offline unit = recall"),
 ("SWAP products for class-3-gated molecules", "child-068 vs child-060b", "C3-lab", "SWAP lab recall (expA131)", 0.195, "recall points, not MRR", 0.431, 0.464, DL + " D-2026-10-26-06", "offline unit = recall"),
 ("test-set networking insert at rank 2", "child-070 vs child-060b", "C3-lab", "expA154 relative-hidden lab MRR 0.306->0.360", 0.054, "recall 36->44%", 0.461, 0.464, HO + " (expA154); " + DL + " D-2026-10-25-05", ""),
 ("SWAP on network parents", "child-071 vs child-070", "C3-lab", "lab v3 expA157 MRR 0.3592->0.3692", 0.010, "recall +3.6 pts", 0.461, 0.461, HO + " (expA157)", ""),
 ("lab v12 ranker for the class-3 rank-3 insert", "child-076 R2 vs child-064b r3", "C3-lab", "lab v12 expA174 MRR 0.394->0.434", 0.040, "CI90 [+0.018,+0.064]", 0.462, 0.465, HO + " (expA174); " + DL + " D-2026-11-01-02", ""),
 ("lab v12 ranker (generator-only sublist probe)", "lean-V2 vs lean-V0", "C3-lab", "lab v12 expA174", 0.040, "CI90 [+0.018,+0.064]", 0.027, 0.015, DL + " D-2026-10-28-06", "sublist probe"),
 ("MS2DeepScore parents (generator-only sublist probe)", "lean-ALLRM vs lean-ALLR", "C3-lab", "lab v10 expA172 MRR 0.366->0.398", 0.032, "rank-1 80->85", 0.019, 0.022, HO + " (expA172); " + DL + " D-2026-10-28-01", "sublist probe"),
 ("SWAP ranked by engine 1 (generator-only sublist probe)", "lean-gensub-dswap vs gensub-c036", "C3-lab", "SWAP lab recall nplib +19.5 pts (expA131)", 0.195, "recall points, not MRR", 0.042, 0.018, DL + " D-2026-10-22-09", "sublist probe"),
 ("generator config D (generator-only sublist probe)", "gensub-c036 vs gensub-c027", "C3-lab", "sim1x lab relative gain +57%", 0.57, "relative gain", 0.018, 0.011, DL + " D-2026-10-20-11", "sublist probe"),
 ("MetFrag order of merged generated candidates", "g1tmf vs g1tm", "GEN-lab", "expA227 MRR 0.211->0.247", 0.036, "CI90 [+0.019,+0.051]", 0.007, 0.000, DL + " D-2026-11-22-15 / D-2026-11-23-01", "sublist probe (top-1 only)"),
 ("g2m one MetFrag-ordered merged insert at rank 3", "child-113 vs child-112", "GEN-lab", "expA227 (order) / expA226", 0.036, "CI90 [+0.019,+0.051]", 0.507, 0.505, DL + " D-2026-11-24-01", ""),
 ("g2m on the 0.509 tier notebook", "child-116 vs published 0.509 nb", "GEN-lab", "expA227", 0.036, "CI90 [+0.019,+0.051]", 0.513, 0.509, DL + " D-2026-11-25-01", "parent = published score of another team's notebook, not our run"),
 ("g2m on the 0.512 notebook", "child-138 vs published 0.512 nb", "GEN-lab", "expA227", 0.036, "CI90 [+0.019,+0.051]", 0.512, 0.512, DL + " D-2026-11-30-08", "parent = published score, not our run"),
 ("g2m before fusion on the 0.514 block", "child-146 vs published 0.514 block", "GEN-lab", "expA227", 0.036, "CI90 [+0.019,+0.051]", 0.512, 0.514, "reports/val/read_1202.json", "parent = published score; own control P144B dropped by D-2026-12-01-17"),
 ("MetFrag-lite in tier re-order", "child-122 vs published 0.509 nb", "GEN-lab", "expA227", 0.036, "CI90 [+0.019,+0.051]", 0.506, 0.509, DL + " D-2026-11-27-12", "VNEWM - VNEWO = -0.005 tier-only"),
 # external / oracle
 ("parent-spectrum evidence (PS) in tier order", "child-136 vs child-116", "external", "ishankarnick offline 204 held-out (not own; UNVERIFIED)", 0.031, "n/a", 0.511, 0.513, DL + " D-2026-11-30-07", ""),
 ("parent-spectrum evidence (PS) on own-prior line", "child-137 vs child-119", "external", "ishankarnick offline (not own; UNVERIFIED)", 0.031, "n/a", 0.509, 0.507, DL + " D-2026-11-30-07", ""),
 ("i1 linked-neighbour analogue cell", "child-141 vs child-136", "np-oracle", "np-examples true-parent oracle: 7/250 truths inserted rank 3-4", 0.007, "approx, derived by auditor", 0.511, 0.511, DL + " D-2026-11-30-05 / D-2026-12-01-03", "offline delta approximated"),
 ("i1 linked-neighbour analogue cell", "child-142 vs child-137", "np-oracle", "same", 0.007, "approx", 0.509, 0.509, DL + " D-2026-12-01-03", ""),
 ("i1 linked-neighbour analogue cell", "child-143 vs child-138", "np-oracle", "same", 0.007, "approx", 0.512, 0.512, DL + " D-2026-12-01-03", ""),
]

rows = []
for (lever, ids, grp, panel, off, ci, pc, pp, src, notes) in R:
    d = round(pc - pp, 3)
    mol = round(d / 0.0077, 2)
    so = 1 if off > 0 else (-1 if off < 0 else 0)
    sp = 1 if d > 0 else (-1 if d < 0 else 0)
    agree = "yes" if so == sp else ("public_zero" if sp == 0 else "no")
    noise = "inside noise (<1 rank-1 molecule)" if abs(d) < 0.0077 else ("1-2 molecules" if abs(d) < 0.0154 else ">=2 molecules")
    rows.append(dict(lever=lever, ids=ids, panel_group=grp, offline_panel=panel, offline_delta=off, offline_ci=ci,
                     public_child=pc, public_parent=pp, public_delta=d, public_rank1_molecules=mol,
                     sign_agree=agree, public_noise=noise, offline_source=src, public_source=SUB, notes=notes))

with open("eval_transfer.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)


def rank(v):
    s = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[s[j + 1]] == v[s[i]]:
            j += 1
        for k in range(i, j + 1):
            r[s[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(x, y):
    a, b = rank(x), rank(y); ma, mb = sum(a) / len(a), sum(b) / len(b)
    num = sum((p - ma) * (q - mb) for p, q in zip(a, b))
    den = (sum((p - ma) ** 2 for p in a) * sum((q - mb) ** 2 for q in b)) ** 0.5
    return num / den if den else float("nan")


def isprobe(r):
    return "probe" in r["notes"] or "probe" in r["lever"]

groups = {}
for r in rows:
    groups.setdefault(r["panel_group"], []).append(r)
groups["ALL"] = rows
groups["C3+GEN full-list children"] = [r for r in rows if r["panel_group"] in ("C3-lab", "GEN-lab") and not isprobe(r)]
groups["C3+GEN sublist probes"] = [r for r in rows if r["panel_group"] in ("C3-lab", "GEN-lab") and isprobe(r)]
groups["ALL full-list children (no probes)"] = [r for r in rows if not isprobe(r)]
for g, rs in groups.items():
    n = len(rs)
    y = sum(r["sign_agree"] == "yes" for r in rs)
    z = sum(r["sign_agree"] == "public_zero" for r in rs)
    no = sum(r["sign_agree"] == "no" for r in rs)
    nz = [r for r in rs if r["public_delta"] != 0]
    big = [r for r in rs if abs(r["public_delta"]) >= 0.008]
    bigagree = sum(r["sign_agree"] == "yes" for r in big)
    sp = spearman([r["offline_delta"] for r in rs], [r["public_delta"] for r in rs]) if n >= 5 else None
    mean = sum(r["public_delta"] for r in rs) / n
    pos = sum(r["public_delta"] > 0 for r in rs); neg = sum(r["public_delta"] < 0 for r in rs)
    print(f"{g:36s} n={n:2d} agree={y:2d} zero={z:2d} disagree={no:2d} | public +{pos}/-{neg} | |d|>=0.008 agree {bigagree}/{len(big)} | mean d {mean:+.4f} | rho {'' if sp is None else round(sp, 2)}")
