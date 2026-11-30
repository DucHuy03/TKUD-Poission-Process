"""Simulation of the (homogeneous and non-homogeneous) Poisson process.

A simulated path is returned as the sorted array of arrival times
0 < S_1 < S_2 < ... < S_N <= T.  The counting process is then
N(t) = #{i : S_i <= t}  (see `counting_process`).

Four independent algorithms are implemented so that they can be checked
against each other and against the theory:

  A. interarrival_method      - sum of i.i.d. Exp(lam) gaps        (definition 2)
  B. conditional_uniform      - N(T) ~ Poisson, then sorted U(0,T)  (order-statistic property)
  C. bernoulli_approximation  - tiny Bernoulli(lam*dt) slots         (limit definition)
  D. thinning                 - non-homogeneous rate lam(t)         (Lewis-Shedler 1979)
"""
from __future__ import annotations

from typing import Callable

import numpy as np

from rng import RNG


# ---------------------------------------------------------------------- #
# A. Inter-arrival times
# ---------------------------------------------------------------------- #
def interarrival_method(lam: float, T: float, rng: RNG) -> np.ndarray:
    """S_n = T_1 + ... + T_n with T_i ~ Exp(lam); stop when S_n > T.

    Gaps are drawn in blocks (vectorised) instead of one by one; the result is
    identical in distribution to the textbook loop.
    """
    if lam <= 0 or T <= 0:
        return np.empty(0)
    times = []
    t = 0.0
    block = max(16, int(lam * T * 1.2) + 10)
    while True:
        s = t + np.cumsum(rng.exponential(lam, block))
        inside = s[s <= T]
        times.append(inside)
        if len(inside) < block:          # crossed T inside this block
            break
        t = s[-1]
    return np.concatenate(times)


def interarrival_method_loop(lam: float, T: float, rng: RNG) -> np.ndarray:
    """Plain one-gap-at-a-time version (for teaching / slides)."""
    times, t = [], 0.0
    while True:
        t += float(rng.exponential(lam))
        if t > T:
            return np.array(times)
        times.append(t)


# ---------------------------------------------------------------------- #
# B. Conditional uniform (order statistics)
# ---------------------------------------------------------------------- #
def conditional_uniform(lam: float, T: float, rng: RNG) -> np.ndarray:
    """Draw n = N(T) ~ Poisson(lam*T); given n, arrival times are the order
    statistics of n i.i.d. Uniform(0, T) variables."""
    n = rng.poisson(lam * T)
    return np.sort(T * rng.uniform(n))


# ---------------------------------------------------------------------- #
# C. Bernoulli approximation
# ---------------------------------------------------------------------- #
def bernoulli_approximation(lam: float, T: float, rng: RNG, dt: float = 1e-3) -> np.ndarray:
    """Split [0, T] into slots of width dt; each slot has an event with
    probability p = lam*dt (at most one).  As dt -> 0, Binomial -> Poisson.
    The event is placed at the right end of its slot."""
    n_slots = int(np.ceil(T / dt))
    p = lam * dt
    if p > 1:
        raise ValueError("lam*dt must be <= 1; decrease dt")
    hits = np.nonzero(rng.uniform(n_slots) <= p)[0]
    return np.minimum((hits + 1) * dt, T)


# ---------------------------------------------------------------------- #
# D. Thinning for non-homogeneous lam(t)
# ---------------------------------------------------------------------- #
def thinning(rate: Callable[[np.ndarray], np.ndarray], lam_max: float, T: float, rng: RNG) -> np.ndarray:
    """Lewis-Shedler: simulate a homogeneous process with rate lam_max >= lam(t),
    keep each candidate time s with probability lam(s)/lam_max."""
    cand = interarrival_method(lam_max, T, rng)
    if len(cand) == 0:
        return cand
    r = np.asarray(rate(cand), dtype=float)
    if np.any(r > lam_max * (1 + 1e-12)) or np.any(r < 0):
        raise ValueError("rate(t) must satisfy 0 <= rate(t) <= lam_max")
    keep = rng.uniform(len(cand)) <= r / lam_max
    return cand[keep]


# ---------------------------------------------------------------------- #
# Helpers
# ---------------------------------------------------------------------- #
def counting_process(arrivals: np.ndarray, t_grid: np.ndarray) -> np.ndarray:
    """N(t) on a grid of times: number of arrivals <= t."""
    return np.searchsorted(np.sort(arrivals), t_grid, side="right")


def counts_in_bins(arrivals: np.ndarray, T: float, width: float) -> np.ndarray:
    """Number of events in consecutive windows [0,w), [w,2w), ... inside [0, T]."""
    n_bins = int(np.floor(T / width + 1e-9))
    idx = np.floor(np.asarray(arrivals) / width).astype(int)
    idx = idx[idx < n_bins]
    return np.bincount(idx, minlength=n_bins)


def superpose(*processes: np.ndarray) -> np.ndarray:
    """Merge independent processes (result is Poisson with summed rate)."""
    return np.sort(np.concatenate(processes))


def split(arrivals: np.ndarray, p: float, rng: RNG) -> tuple[np.ndarray, np.ndarray]:
    """Mark each event type-1 with prob p: two INDEPENDENT Poisson processes
    with rates p*lam and (1-p)*lam."""
    mask = rng.uniform(len(arrivals)) <= p
    return arrivals[mask], arrivals[~mask]


ALGORITHMS = {
    "A. Inter-arrival": interarrival_method,
    "B. Conditional uniform": conditional_uniform,
    "C. Bernoulli approx.": bernoulli_approximation,
}
