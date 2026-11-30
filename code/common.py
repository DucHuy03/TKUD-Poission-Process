"""Shared paths and plot style for the application scripts."""
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
FIG = os.path.join(ROOT, "figures")

# palette matched to the HUST slide template: blue (simulation/data), red (theory), light blue, grey (raw/"bad")
C_SIM, C_TH, C_ALT, C_BAD = "#2F5597", "#C00000", "#9DB4DE", "#7F7F7F"
plt.rcParams.update({"figure.dpi": 110, "axes.grid": True, "grid.alpha": .3, "axes.spines.top": False,
                     "axes.spines.right": False, "font.size": 11})


def save(fig, sub, name):
    d = os.path.join(FIG, sub)
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, name)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print("  saved", os.path.relpath(path, ROOT))
