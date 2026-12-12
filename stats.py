#!/usr/bin/env python3
"""Statistika koja se smije objaviti: Wilson CI, egzaktni McNemar, MDE, claim precision.

Sve funkcije su deterministicne i bez zavisnosti; nema LLM-a u racunanju.
"""
import math


def wilson(k, n, z=1.96):
    """Wilson 95% interval za proporciju (bolji od normalne aproksimacije za male n)."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - r) / d, (c + r) / d)


def mcnemar_exact(b, c):
    """Dvostrani egzaktni McNemar: b i c su diskordantni parovi. Vraca p."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def mde_two_proportions(n, p1=0.5, alpha=0.05, power=0.8, z_a=1.96, z_b=0.8416):
    """Grubi MDE za uparene proporcije pri datom n (konzervativno: neupareni pristup)."""
    p2 = p1
    # iterativno: nadji najmanju razliku d takvu da je snaga >= power
    for i in range(1, 500):
        d = i / 1000
        p2 = min(1.0, p1 + d)
        pbar = (p1 + p2) / 2
        se = math.sqrt(2 * pbar * (1 - pbar) / n)
        if se > 0 and (z_a + z_b) * se <= d:
            return d
    return 1.0


def needed_n(b, c, alpha=0.05, cap=200):
    """Koliko bi diskordantnih parova trebalo za p<alpha uz isti odnos b:c (priblizno)."""
    if b + c == 0:
        return None
    for n in range(b + c, cap):
        ratio = b / (b + c)
        bb, cc = round(n * ratio), n - round(n * ratio)
        if mcnemar_exact(bb, cc) < alpha:
            return n
    return None


def fmt_ci(k, n):
    lo, hi = wilson(k, n)
    return "%d/%d = %.1f%% [%.1f-%.1f]" % (k, n, 100 * k / n, 100 * lo, 100 * hi)
