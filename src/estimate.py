"""The main estimate: are offers packed just above a wage cutoff they did not have to reach?

near share = among offers that reach a level above the one the job requires, the share that sits
within 2% above that level's cutoff.  It is computed inside each (required level, reached level)
pair and averaged with fixed weights.  A lottery that favors whole levels multiplies the top and
bottom of each pair by the same number, so weighted selection alone cannot move it.
"""
import numpy as np
import pandas as pd

BASE = (2022, 2023, 2024, 2025)
PAIRS = [(1, 2), (1, 3), (1, 4), (2, 3), (2, 4), (3, 4)]
WINDOW = 0.02


def flag_change(d, flag, target, base=BASE, pairs=PAIRS, weight=None, reps=2000, seed=1):
    """Change in the share of offers with `flag`, fixed pair weights, employer-cluster bootstrap."""
    w = np.ones(len(d)) if weight is None else np.asarray(weight, float)
    base = [b for b in base if b != target]
    period = np.where(d.yr.isin(base), 0, np.where(d.yr == target, 1, -1))
    pair = pd.Categorical(d.required_level * 10 + d.level, categories=[r * 10 + l for r, l in pairs]).codes
    keep = (period >= 0) & (pair >= 0)
    emp, code = np.unique(d.employer.astype(str).values[keep], return_inverse=True)
    near, n = np.zeros((2, 2, len(emp), len(pairs)))
    np.add.at(near, (period[keep], code, pair[keep]), (w * np.asarray(flag, float))[keep])
    np.add.at(n, (period[keep], code, pair[keep]), w[keep])

    def stat(k, m):
        fixed = m[..., 0, :] / m[..., 0, :].sum(-1, keepdims=True)
        s = (k / np.maximum(m, 1e-9) * fixed[..., None, :]).sum(-1)
        return s[..., 0], s[..., 1]

    s0, s1 = stat(near.sum(1), n.sum(1))
    draws, rng = [], np.random.default_rng(seed)
    for start in range(0, reps, 250):
        z = rng.poisson(1.0, (min(250, reps - start), len(emp))).astype(float)
        b0, b1 = stat(np.einsum("re,tek->rtk", z, near), np.einsum("re,tek->rtk", z, n))
        draws.append(b1 - b0)
    x = np.concatenate(draws) if draws else np.array([np.nan])
    # extra offers beyond what the rest of the same pair predicts from the base years
    k0, n0, k1, n1 = near[0].sum(0), n[0].sum(0), near[1].sum(0), n[1].sum(0)
    p0 = k0 / np.maximum(n0, 1e-9)
    extra = k1 - (n1 - k1) * p0 / (1 - p0)
    return dict(base=float(s0), target=float(s1), change=float(s1 - s0), se=float(x.std()),
                lo=float(np.quantile(x, .025)), hi=float(np.quantile(x, .975)),
                n_base=int(round(n0.sum())), n_target=int(round(n1.sum())), extra=float(extra.sum()),
                extra_by_level={l: float(sum(e for e, (_, m) in zip(extra, pairs) if m == l)) for l in (2, 3, 4)},
                draws=x)


def near_change(df, target, window=WINDOW, cutoff="cutoff", **kw):
    """THE MAIN NUMBER: change in the share of reaching offers that sit just above the cutoff."""
    d = df[df.reached]
    return flag_change(d, (d.offer < d[cutoff] * (1 + window)).values, target, **kw)


def selection_rates(mix, rate):
    """Chance of selection by level (1-4 entries) when a share `rate` of people is drawn without replacement.

    Drawing until the cap is full gives p = 1 - exp(-entries * t), with t set so the overall rate matches.
    """
    mix = np.asarray(mix, float) / np.sum(mix)
    lo, hi = 0.0, 50.0
    for _ in range(80):
        t = (lo + hi) / 2
        lo, hi = (t, hi) if (mix * (1 - np.exp(-np.arange(1, 5) * t))).sum() < rate else (lo, t)
    return 1 - np.exp(-np.arange(1, 5) * t)
