# Merger shortlist, 3 Nov 2026 (for Rafi; nothing has been sent)

Source: official CLI leaderboard CSV `reports/lb_20261103/` (08:06 UTC, 4,629 teams).

## Where we stand

- Team CUET_AL_Masaar (rafiurrahman01, rhrhrhrhrh): public **0.480, rank 193**. 265 teams sit at exactly 0.480. We rank high inside that block because child-086 was submitted early (2 Nov 14:04 UTC), and Kaggle breaks ties by the earlier submission.
- Medal lines by rank (Kaggle formula for 1,000+ teams: gold top 10 + 0.2 % ≈ rank 19, silver top 5 % ≈ rank 231, bronze top 10 % ≈ rank 463): **gold 0.485**, silver 0.480, bronze 0.479.
- On private, the 0.480 block is a fork clump. Our expected private rank is inside that clump, so silver or bronze is likely and gold is unlikely without a new own lever.
- Deadlines: **merger 7 Dec 2026**, final 14 Dec 23:59 UTC. Combined submissions must stay within Kaggle's cap for a single team (5 / day since 14 Sep). We have 87, so any team on this list fits.

## Why a merger is the most direct gold route

The top 5 (0.504-0.525) have no public notebooks, so they run independent engines. Since 9 Oct, every own lever of ours has read <= 0 on public, and all our gains came from public forks. A merger with a team that is already in gold lifts all members to its final rank.

What we can offer a partner, honestly:
- An independent, fully reproducible pipeline outside the clump: child-078b-c (0.471), with our own DreamsFP r2b, our GLACIER E1 fine-tune on enveda-180 and the MS2DeepScore parents. An ensemble of two different pipelines is the realistic gain for them.
- An exact reproduction of the 0.480 public stack, plus a third trained scorer (expA191, guard PASS).
- The NPX 3-mask harness on the organizer's 250 NP examples, and a long, logged record of negative results (DECISION_LOG.md). That record saves a partner submissions.

## Shortlist (in order)

Preference: solo teams in or near gold whose submission counts are low. A low count suggests an own engine rather than leaderboard probing.

| # | Team (user) | Public | Rank | Subs | Why |
|---|---|---|---|---|---|
| 1 | heliosli ("Day: chem. Night: Say my name.") | 0.489 | 12 | 48 | Built the learned same-formula reranker and the r3p edit that we replicated. Our work is closest to his. Active on the forum, so easiest to contact. |
| 2 | Paweł Biernat (pawebiernatingenix) | 0.493 | 7 | 75 | Solo, in gold, moderate count, no public fork. |
| 3 | team051 | 0.490 | 8 | 56 | Solo, in gold, low count. |
| 4 | akmr (akimaru) | 0.489 | 10 | 26 | Very low count for a gold position, which suggests an own engine. |
| 5 | deoxy (linshokaku) | 0.484 | 19 | 48 | Exactly on the gold line, so a merger helps them too. |
| 6 | Faaiz Hussain | 0.484 | 24 | 46 | Just below gold, so an ensemble gain matters to them. |
| 7 | MarvinTMB | 0.484 | 25 | 16 | Very low count, just below gold. |
| 8 | Oleksandr Parfionov (parfyon) | 0.519 | 3 | 92 | Long shot: they gain little from us. |
| 9 | democat (w1326627677) | 0.512 | 4 | 78 | Long shot, same reason. |

## Before anything is sent

- Check the team size cap on the Rules page (human only). JJ has 3 members, so the cap is at least 3.
- Kaggle forbids sharing code privately with another team before a merger. Describe results only; share code only after the merger is accepted.
- Pitch only the two team accounts. Do not mention any other Kaggle accounts.
- Message (draft, edit freely):

> Hi, we're team CUET_AL_Masaar (0.480 public). Our own pipeline sits outside the 0.480 fork clump. It has its own DreaMS-based fingerprint model, a GLACIER fine-tune on the enveda timsTOF spectra and an evaluation harness on the organizer's 250 NP examples, plus a logged record of what failed. We think an ensemble of two independent pipelines would help both of us on private. Would you consider a team merger before the 7 Dec deadline? Happy to share our offline numbers first.
