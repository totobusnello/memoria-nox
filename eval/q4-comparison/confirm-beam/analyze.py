"""Analysis of the BEAM confirmation study (PROTOCOL.md v2.1 §5). Pure functions.

  cluster_bootstrap(diffs, clusters, strata)   primary interval: conversations drawn with replacement
                                               within each split (same count as observed), all their
                                               questions; statistic = sum of differences / number of
                                               questions; numpy.random.default_rng(42), 10,000 resamples,
                                               numpy.percentile(..., method="linear").
  wild_cluster_bootstrap(diffs, clusters)      sensitivity: d̄ + Σ_c w_c (d_c − n_c d̄) / N, Rademacher
                                               w_c, 10,000 draws, seed 42, percentile interval.
  question_bootstrap(diffs)                    descriptive only.
  decide(lo, hi, practical=0.03)               "C-k10 better" / "C-k10 worse" / "no difference shown";
                                               practically important only if lo > 0.03.
  power_grid(cluster_sizes)                    §5 planning grid: σ × ρ × δ.
"""
from __future__ import annotations

import math

import numpy as np

SEED = 42
B = 10_000
PRACTICAL = 0.03
Z = 1.96
Z_POWER = 0.842
SIGMAS = (0.10, 0.20, 0.30)
RHOS = (0.0, 0.1, 0.3, 0.5)
DELTAS = (0.03, 0.05, 0.08)
SPLIT_ORDER = {"100K": 0, "500K": 1, "1M": 2}  # strata are visited in split order in every resample


def _group(diffs, clusters):
    d = np.asarray(diffs, dtype=float)
    cl = np.asarray(clusters)
    keys = sorted(set(cl.tolist()))
    sums = np.array([d[cl == k].sum() for k in keys])
    ns = np.array([(cl == k).sum() for k in keys])
    return keys, sums, ns


def cluster_bootstrap(diffs, clusters, strata, n_boot: int = B, seed: int = SEED) -> dict:
    d = np.asarray(diffs, dtype=float)
    keys, sums, ns = _group(d, clusters)
    st_of = {}
    for c, s in zip(clusters, strata):
        if st_of.setdefault(c, s) != s:
            raise ValueError(f"cluster {c} in two strata")
    rng = np.random.default_rng(seed)
    idx_by_stratum = [np.array([i for i, k in enumerate(keys) if st_of[k] == s]) for s in sorted(set(st_of.values()), key=lambda x: (SPLIT_ORDER.get(x, 99), str(x)))]
    stats = np.empty(n_boot)
    for b in range(n_boot):
        tot, n = 0.0, 0
        for idx in idx_by_stratum:
            pick = rng.choice(idx, size=len(idx), replace=True)
            tot += sums[pick].sum()
            n += ns[pick].sum()
        stats[b] = tot / n
    lo, hi = np.percentile(stats, [2.5, 97.5], method="linear")
    return {"estimate": float(d.mean()), "lo": float(lo), "hi": float(hi), "n_questions": int(len(d)), "n_clusters": len(keys)}


def wild_cluster_bootstrap(diffs, clusters, n_boot: int = B, seed: int = SEED) -> dict:
    d = np.asarray(diffs, dtype=float)
    keys, sums, ns = _group(d, clusters)
    N = len(d)
    dbar = d.mean()
    centred = sums - ns * dbar
    rng = np.random.default_rng(seed)
    w = rng.choice(np.array([-1.0, 1.0]), size=(n_boot, len(keys)), replace=True)
    stats = dbar + (w @ centred) / N
    lo, hi = np.percentile(stats, [2.5, 97.5], method="linear")
    return {"estimate": float(dbar), "lo": float(lo), "hi": float(hi)}


def question_bootstrap(diffs, n_boot: int = B, seed: int = SEED) -> dict:
    d = np.asarray(diffs, dtype=float)
    rng = np.random.default_rng(seed)
    stats = np.array([rng.choice(d, size=len(d), replace=True).mean() for _ in range(n_boot)])
    lo, hi = np.percentile(stats, [2.5, 97.5], method="linear")
    return {"estimate": float(d.mean()), "lo": float(lo), "hi": float(hi), "descriptive_only": True}


def decide(lo: float, hi: float, practical: float = PRACTICAL) -> dict:
    if lo > 0:
        call = "C-k10 better"
    elif hi < 0:
        call = "C-k10 worse"
    else:
        call = "no difference shown"
    return {"call": call, "practically_important": bool(lo > practical)}


def _phi(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def se(sigma: float, rho: float, sizes) -> float:
    n = np.asarray(sizes, dtype=float)
    N = n.sum()
    return sigma * math.sqrt(float(np.sum(n + rho * n * (n - 1)))) / N


def power_grid(sizes) -> dict:
    rows = []
    for s in SIGMAS:
        for r in RHOS:
            e = se(s, r, sizes)
            rows.append({"sigma": s, "rho": r, "SE": e, "MDE0": (Z + Z_POWER) * e,
                         "power_L_gt_0.03": {str(dl): _phi((dl - PRACTICAL) / e - Z) for dl in DELTAS}})
    n = np.asarray(sizes)
    return {"N": int(n.sum()), "clusters": int(len(n)), "sizes": [int(x) for x in n], "grid": rows}
