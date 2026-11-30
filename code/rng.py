"""Random variate generators built only from Uniform(0,1) draws.

Rule of the assignment: no ready-made Poisson / Exponential generators
(np.random.poisson, np.random.exponential, scipy.stats.poisson/expon,
random.expovariate, ...). The ONLY source of randomness here is
`Generator.random()`, which returns U ~ Uniform[0, 1). Every other
distribution is derived from it by hand.
"""
from __future__ import annotations

import math

import numpy as np


class RNG:
    """Thin wrapper: a seeded Uniform(0,1) source plus hand-made transforms."""

    def __init__(self, seed: int | None = None):
        self._gen = np.random.default_rng(seed)

    # ------------------------------------------------------------------ #
    # Uniform(0,1): the only primitive we take from the library
    # ------------------------------------------------------------------ #
    def uniform(self, size=None):
        """U ~ Uniform(0, 1].  We return 1 - U so that log(U) is never log(0)."""
        return 1.0 - self._gen.random(size)

    # ------------------------------------------------------------------ #
    # Exponential(lam) by inverse transform
    # ------------------------------------------------------------------ #
    def exponential(self, lam: float, size=None):
        """X = -ln(U) / lam.

        Proof: F(x) = 1 - e^{-lam x}  =>  F^{-1}(u) = -ln(1-u)/lam, and 1-U ~ U.
        """
        if lam <= 0:
            raise ValueError("lam must be > 0")
        return -np.log(self.uniform(size)) / lam

    # ------------------------------------------------------------------ #
    # Poisson(mu): two classic algorithms
    # ------------------------------------------------------------------ #
    def poisson_knuth(self, mu: float) -> int:
        """Knuth's multiplication method.

        Multiply uniforms until the product drops below e^{-mu}; the number of
        factors minus one is Poisson(mu). Equivalent to counting how many
        Exp(1) inter-arrival times fit in [0, mu]  (a Poisson process view!).
        Cost O(mu) uniforms -> use for small mu.
        """
        if mu < 0:
            raise ValueError("mu must be >= 0")
        if mu > 500:  # e^{-mu} underflows -> split using additivity
            return self.poisson(mu)
        limit = math.exp(-mu)
        k, prod = 0, self.uniform()
        while prod > limit:
            k += 1
            prod *= self.uniform()
        return k

    def poisson_inversion(self, mu: float) -> int:
        """Inverse-transform (sequential search) using p_{k+1} = p_k * mu/(k+1).

        One uniform per draw. Valid while e^{-mu} does not underflow.
        """
        if mu < 0:
            raise ValueError("mu must be >= 0")
        if mu > 500:
            return self.poisson(mu)
        u = self.uniform()
        k, p = 0, math.exp(-mu)
        cdf = p
        while u > cdf and p > 0:
            k += 1
            p *= mu / k
            cdf += p
        return k

    def poisson(self, mu: float) -> int:
        """Poisson(mu) for any mu: split mu into chunks <= 200 and add.

        Uses the additivity property Poisson(a) + Poisson(b) = Poisson(a+b)
        (superposition of independent Poisson processes).
        """
        if mu < 0:
            raise ValueError("mu must be >= 0")
        chunks = max(1, math.ceil(mu / 200))
        part = mu / chunks
        return sum(self.poisson_inversion(part) for _ in range(chunks))

    # ------------------------------------------------------------------ #
    # Other helpers (used only for comparison with other processes)
    # ------------------------------------------------------------------ #
    def bernoulli(self, p: float, size=None):
        """1{U < p}."""
        return (self.uniform(size) <= p).astype(int)

    def normal(self, size: int):
        """Box-Muller: Z = sqrt(-2 ln U1) cos(2 pi U2) ~ N(0, 1)."""
        n = int(size)
        m = (n + 1) // 2
        u1, u2 = self.uniform(m), self.uniform(m)
        r = np.sqrt(-2.0 * np.log(u1))
        z = np.concatenate([r * np.cos(2 * np.pi * u2), r * np.sin(2 * np.pi * u2)])
        return z[:n]
