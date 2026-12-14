"""Plot area-weighted visible-band distributions from a completed seasonal run."""

import argparse
import json
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pyarrow.parquet as pq
from matplotlib.ticker import MultipleLocator, PercentFormatter

from report import RGB


def weighted_cdf(values, weights):
    order = np.argsort(values, kind="stable")
    ordered = np.asarray(values)[order]
    totals = np.cumsum(np.asarray(weights, dtype=float)[order])
    endpoints = np.r_[ordered[1:] != ordered[:-1], True]
    return ordered[endpoints], 100 * (totals[endpoints] / totals[-1])


def plot_distributions(run_dir):
    year = json.loads((run_dir / "summary.json").read_text())["settings"]["year"]
    columns = ["paired", "land_cover", "weight_km2"]
    columns += [f"{season}_{band}" for season in ("spring", "summer") for band in RGB]
    paired = pq.read_table(run_dir / "paired_sites.parquet", columns=columns,
                           filters=[("paired", "=", True)]).to_pylist()
    if not paired:
        raise ValueError("The run contains no paired seasonal observations.")

    counts = Counter(site["land_cover"] for site in paired)
    classes = sorted(counts, key=lambda cover: (-counts[cover], cover))[:4]
    groups = [("Greece", paired)] + [
        (cover, [site for site in paired if site["land_cover"] == cover])
        for cover in classes
    ]
    seasons = {"spring": ("April–May", "#27766d"), "summer": ("July–August", "#ad5a32")}
    per_band = [100 * site[f"{season}_{band}"]
                for site in paired for season in seasons for band in RGB]
    lower = 5 * np.floor(min(0, min(per_band)) / 5)
    upper = 5 * np.ceil(max(30, max(per_band)) / 5)

    fig, axes = plt.subplots(len(groups), 3, figsize=(11, 1.67 * len(groups) + 1.15),
                             sharex=True, sharey=True, squeeze=False)
    fig.set_facecolor("#faf8f3")
    fig.subplots_adjust(left=.16, right=.97, top=.84, bottom=.11, wspace=.19, hspace=.3)
    fig.text(.04, .965, f"Greece in two seasons · {year}", fontsize=20, weight="bold", va="top")
    fig.text(.04, .916, "Area-weighted distributions of Sentinel-2 surface reflectance",
             fontsize=11, color="#4a4943", va="top")

    for row, (label, sites) in enumerate(groups):
        weights = [site["weight_km2"] for site in sites]
        axes[row, 0].set_ylabel(f"{label}\n{len(sites)} sites", rotation=0, ha="right",
                                va="center", fontsize=9, labelpad=12)
        for col, band in enumerate(RGB):
            ax = axes[row, col]
            for season, (period, color) in seasons.items():
                values = [100 * site[f"{season}_{band}"] for site in sites]
                x, y = weighted_cdf(values, weights)
                ax.step(np.r_[lower, x, upper], np.r_[0, y, 100], where="post",
                        color=color, label=period, linewidth=1.5)
            ax.set(facecolor="#faf8f3", xlim=(lower, upper), ylim=(0, 102),
                   yticks=(0, 50, 100))
            ax.yaxis.set_major_formatter(PercentFormatter(xmax=100))
            ax.xaxis.set_major_locator(MultipleLocator(10))
            ax.grid(color="#e3e0d8", linewidth=.7)
            ax.tick_params(axis="both", labelsize=8, length=0, pad=4)
            for spine in ax.spines.values():
                spine.set_visible(False)
            if row == 0:
                ax.set_title(f"{band.title()} band", loc="left", fontsize=10, fontweight="bold")

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper right", bbox_to_anchor=(.98, .94), ncols=2,
               frameon=False, fontsize=9)
    fig.supxlabel("Surface reflectance (%)", y=.065, fontsize=10)
    fig.text(.04, .022, "Vertical axis shows cumulative share of sampled land area · "
             "Sentinel-2 L2A · ESA WorldCover 2021", fontsize=8, color="#4a4943")
    fig.savefig(run_dir / "seasonal_distributions.png", dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path, help="Directory containing paired_sites.parquet and summary.json")
    plot_distributions(parser.parse_args().run_dir)
