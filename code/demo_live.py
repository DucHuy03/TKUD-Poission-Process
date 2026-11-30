"""LIVE DEMO (interactive window, no Jupyter needed).

    python code/demo_live.py

Sliders: rate lambda, horizon T.   Radio: simulation algorithm A/B/C.
Buttons: "New sample" (redraw), "Attack!" (inject a burst with thinning and
run the Poisson detector), "Bus paradox".
Left panel  : one sample path N(t) + arrival marks + E[N(t)] = lambda t
Right panel : histogram of N(T) over 2000 simulated paths vs Poisson(lambda T) pmf
"""
import os
import sys

import matplotlib

if os.environ.get("DEMO_TEST"):          # headless self-test
    matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.widgets import Button, RadioButtons, Slider  # noqa: E402

sys.path.insert(0, os.path.dirname(__file__))
import poisson_process as pp  # noqa: E402
import validation as v  # noqa: E402
from rng import RNG  # noqa: E402

rng = RNG()
C_SIM, C_TH = "#1f6f8b", "#e4572e"

fig = plt.figure(figsize=(14, 7.5))
fig.canvas.manager.set_window_title("Poisson process - live demo") if fig.canvas.manager else None
ax_path = fig.add_axes([0.06, 0.38, 0.52, 0.55])
ax_hist = fig.add_axes([0.65, 0.38, 0.32, 0.55])
s_lam = Slider(fig.add_axes([0.12, 0.22, 0.40, 0.03]), "λ (rate)", 0.1, 10.0, valinit=1.0)
s_T = Slider(fig.add_axes([0.12, 0.16, 0.40, 0.03]), "T (horizon)", 1.0, 50.0, valinit=20.0)
radio = RadioButtons(fig.add_axes([0.60, 0.08, 0.17, 0.17]), list(pp.ALGORITHMS), active=0)
b_new = Button(fig.add_axes([0.80, 0.19, 0.16, 0.06]), "New sample")
b_att = Button(fig.add_axes([0.80, 0.115, 0.16, 0.06]), "Attack! (detector)")
b_bus = Button(fig.add_axes([0.80, 0.04, 0.16, 0.06]), "Bus paradox")
info = fig.text(0.06, 0.05, "", fontsize=11, family="monospace")


def simulate(lam, T):
    algo = pp.ALGORITHMS[radio.value_selected]
    return algo(lam, T, rng) if "C." not in radio.value_selected else algo(lam, T, rng, dt=min(1e-3, 0.5 / lam))


def draw(_=None):
    lam, T = s_lam.val, s_T.val
    s = simulate(lam, T)
    ax_path.cla()
    ax_path.step(np.r_[0, s, T], np.r_[0, np.arange(1, len(s) + 1), len(s)], where="post", color=C_SIM, lw=2,
                 label="N(t)")
    ax_path.plot(s, np.full(len(s), -0.03 * max(lam * T, 5)), "|", color=C_SIM, ms=12)
    ax_path.plot([0, T], [0, lam * T], "--", color=C_TH, label="E[N(t)] = λt")
    ax_path.set(title=f"{radio.value_selected}: one sample path (λ={lam:.2f}, T={T:.1f})", xlabel="t", ylabel="N(t)")
    ax_path.legend(loc="upper left"); ax_path.grid(alpha=.3)

    n = np.array([len(simulate(lam, T)) for _ in range(2000)])
    mu = lam * T
    k = np.arange(max(0, int(mu - 4 * mu ** .5) - 2), int(mu + 4 * mu ** .5) + 3)
    ax_hist.cla()
    ax_hist.bar(k, np.bincount(n, minlength=k.max() + 1)[k] / len(n), color=C_SIM, alpha=.7, label="2000 simulations")
    ax_hist.plot(k, v.poisson_pmf(k, mu), "o-", color=C_TH, ms=3, label=f"Poisson({mu:.1f})")
    ax_hist.set(title="Distribution of N(T)", xlabel="k"); ax_hist.legend(); ax_hist.grid(alpha=.3)
    chi = v.chi_square_gof(n, mu=mu)
    gaps = np.diff(np.r_[0, s])
    info.set_text(f"N(T) over 2000 paths:  mean = {n.mean():7.2f}   var = {n.var(ddof=1):7.2f}   theory λT = {mu:7.2f}\n"
                  f"chi-square GOF p = {chi.p_value:.3f}   |   this path: {len(s)} events, mean gap = "
                  f"{gaps.mean() if len(gaps) else float('nan'):.3f} (theory 1/λ = {1/lam:.3f})")
    fig.canvas.draw_idle()


def attack(_=None):
    """Normal traffic 4.6/h for 72 h, attack x3 for 6 h, hourly Poisson detector."""
    lam0, T, a0, a1, mult = 4.6, 72.0, 40.0, 46.0, 3.0
    s = pp.thinning(lambda t: lam0 * (1 + (mult - 1) * ((t >= a0) & (t < a1))), lam0 * mult, T, rng)
    c = pp.counts_in_bins(s, T, 1.0)
    k = 15                                          # P(N >= 15 | 4.6) ~ 1e-4
    hit = c >= k
    ax_path.cla()
    ax_path.bar(np.arange(len(c)) + .5, c, color=np.where(hit, C_TH, C_SIM), width=.9)
    ax_path.axhline(k, color=C_TH, ls="--", label=f"alarm if N ≥ {k}  (P = {v.poisson_sf(k-1, lam0):.0e})")
    ax_path.axvspan(a0, a1, color=C_TH, alpha=.12, label="true attack window")
    ax_path.set(title="Attack simulation: normal Poisson(4.6/h), attack ×3 for 6 h", xlabel="hour",
                ylabel="new IPs / hour"); ax_path.legend(loc="upper left"); ax_path.grid(alpha=.3)
    tp, fp = hit[int(a0):int(a1)].sum(), hit.sum() - hit[int(a0):int(a1)].sum()
    info.set_text(f"detected {tp}/6 attack hours, {fp} false alarms in {len(c)-6} normal hours")
    fig.canvas.draw_idle()


def bus(_=None):
    lam = 1 / 10
    buses = pp.interarrival_method(lam, 100_000, rng)
    you = 50 + rng.uniform(20000) * (buses[-1] - 100)
    i = np.searchsorted(buses, you)
    wait, cover = buses[i] - you, buses[i] - buses[i - 1]
    ax_hist.cla()
    ax_hist.hist(np.diff(buses), bins=60, range=(0, 60), density=True, alpha=.6, color="#99b898",
                 label=f"all gaps, mean {np.diff(buses).mean():.1f}")
    ax_hist.hist(cover, bins=60, range=(0, 60), density=True, alpha=.6, color=C_TH,
                 label=f"gap you land in, mean {cover.mean():.1f}")
    ax_hist.set(title="Bus paradox (bus every 10 min on average)", xlabel="minutes"); ax_hist.legend()
    info.set_text(f"average wait = {wait.mean():.2f} min  (intuition says 5, memorylessness says 10)")
    fig.canvas.draw_idle()


s_lam.on_changed(draw)
s_T.on_changed(draw)
radio.on_clicked(draw)
b_new.on_clicked(draw)
b_att.on_clicked(attack)
b_bus.on_clicked(bus)
draw()

if os.environ.get("DEMO_TEST"):
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "figures", "demo_live_preview.png")
    fig.savefig(out, dpi=90)
    attack(); bus()
    print("demo self-test OK ->", out, "|", info.get_text())
else:
    plt.show()
