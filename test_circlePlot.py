"""
Quick test script for circlePlot layout/styling.
Run this instead of the full pipeline to preview changes.
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

# --- Import circlePlot directly ---
from plotPerformanceNWSSPCProducts import circlePlot

# --- Build colormap (same as main code) ---
baseColors = ["#8ACCFF", "#A2F3A2", "#F9FB91", "#FBBC6B", "#F59189", "#DC68CD"]
EFcmap = LinearSegmentedColormap.from_list("efscale_cmap", baseColors)

def make_fake_counts(hourormonth, years=range(1990, 2025), seed=42):
    """Generate realistic-looking fake counts for testing."""
    rng = np.random.default_rng(seed)
    ran = range(24) if "Hour" in hourormonth else range(1, 13)
    rows = []
    for y in years:
        for b in ran:
            # Skew counts toward certain hours/months to look realistic
            base = max(0, int(rng.poisson(5 + 3 * np.sin(2 * np.pi * b / len(ran)))))
            if base > 0:
                rows.append({"beginYear": y, hourormonth: b, "count": base})
    return pd.DataFrame(rows)

# --- Test both hour and month layouts ---
keys      = ["Sig Tornado", "Non-Sig Tornado", "Sig Hail", "Non-Sig Hail", "Sig Wind", "Non-Sig Wind"]
seeds     = [1, 2, 3, 4, 5, 6]

for hourormonth in ["beginHour", "beginMonth"]:
    fig, axes = plt.subplots(3, 2, figsize=(10, 20), subplot_kw={"projection": "polar"})
    for i, (label, seed) in enumerate(zip(keys, seeds)):
        ax = axes[i // 2, i % 2]
        counts = make_fake_counts(hourormonth, seed=seed)
        circlePlot(counts, EFcmap, label, hourormonth, ax=ax)

    fig.tight_layout(pad=4.0, h_pad=6.0, w_pad=4.0)
    timestr = "Hourly" if "Hour" in hourormonth else "Monthly"
    fig.suptitle("TEST — Normalized {} Distribution per Year".format(timestr), fontsize=16, y=1.02)
    fig.savefig("test_circlePlot_{}.pdf".format(timestr), bbox_inches="tight")
    print("Saved test_circlePlot_{}.pdf".format(timestr))
    plt.show()
