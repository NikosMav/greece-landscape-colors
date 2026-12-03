"""Audit the distribution of daylight lightness in the published Greek sample."""

import argparse
import json
from pathlib import Path

import colour
import matplotlib.pyplot as plt
import numpy as np
import pyarrow.parquet as pq

from compare_years import common_sites
from plot_distributions import weighted_cdf
from report import RGB


def audit(results):
    benchmark = json.loads((results / "visible-color/soil-transfer.json").read_text())
    matrix = np.array(benchmark["sovdat_white_normalized_band_to_xyz"])
    # The published conversion maps a unit diffuser to the benchmark white.
    white_xy = colour.XYZ_to_xy(matrix.sum(axis=0))
    pairs = common_sites(*(pq.read_table(results / str(year) / "paired_sites.parquet").to_pylist()
                           for year in (2025, 2026)))
    pairs = [pair for pair in pairs if all(site["paired"] for site in pair)]
    if not pairs:
        raise ValueError("No sites are paired in both years.")
    rgb = np.array([[site[f"{season}_{band}"] for band in RGB]
                    for pair in pairs for site in pair for season in ("spring", "summer")])
    weights = np.repeat([pair[0]["weight_km2"] / 4 for pair in pairs], 4)
    if not np.all(np.isfinite(rgb)) or not np.all(np.isfinite(weights) & (weights > 0)):
        raise ValueError("The paired sample must have finite triplets and positive weights.")
    xyz = rgb @ matrix
    lab = colour.XYZ_to_Lab(xyz, white_xy)
    negative_band = (rgb < 0).any(axis=1)
    negative_xyz = (xyz < 0).any(axis=1)
    clean = ~(negative_band | negative_xyz)
    summary = {
        "sites": len(pairs),
        "site_seasons": len(rgb),
        "negative_input_band": int(negative_band.sum()),
        "negative_xyz": int(negative_xyz.sum()),
        "negative_xyz_by_axis": dict(zip("XYZ", (xyz < 0).sum(axis=0).tolist())),
        "flagged_site_seasons": int((~clean).sum()),
        "flagged_sites": int((~clean).reshape(-1, 4).any(axis=1).sum()),
        "flagged_weight_percent": float(100 * weights[~clean].sum() / weights.sum()),
    }
    for name, mask in (("all", np.ones(len(rgb), dtype=bool)), ("nonnegative_only", clean)):
        if not mask.any():
            raise ValueError(f"No observations in {name}.")
        w = weights[mask]
        pooled_xyz = np.average(xyz[mask], weights=w, axis=0)
        x, cumulative = weighted_cdf(lab[mask, 0], w)
        summary[name] = {
            "site_seasons": int(mask.sum()),
            "lab_of_mean_reflectance": colour.XYZ_to_Lab(pooled_xyz, white_xy).tolist(),
            "mean_lightness": float(np.average(lab[mask, 0], weights=w)),
            "lightness_percentiles": {str(q): float(x[np.searchsorted(cumulative, q)])
                                      for q in (10, 25, 50, 75, 90)},
        }
    return summary, weighted_cdf(lab[:, 0], weights)


def plot(summary, cdf, output):
    values, share = cdf
    data = summary["all"]
    fig, ax = plt.subplots(figsize=(8, 3.9), layout="constrained")
    fig.patch.set_facecolor("#faf8f3")
    ax.set_facecolor("#faf8f3")
    ax.step(values, share, where="post", color="#236b62", linewidth=2)
    ax.axvspan(data["lightness_percentiles"]["10"], data["lightness_percentiles"]["90"],
               color="#236b62", alpha=.10, label="Middle 80% of weighted observations")
    ax.axvline(data["lab_of_mean_reflectance"][0], color="#a04d2c", linestyle="--",
               label="Lightness of national mean reflectance")
    ax.set(xlabel="Modeled daylight lightness (CIELAB L*)",
           ylabel="Cumulative sample weight (%)", ylim=(0, 101))
    ax.set_title("How widely does landscape lightness vary?", loc="left", weight="bold", pad=12)
    ax.grid(axis="y", alpha=.22)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="lower right", frameon=False, fontsize=8)
    fig.savefig(output, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path("results"))
    parser.add_argument("--output", type=Path, default=Path("runs/landscape-lightness"))
    args = parser.parse_args()
    summary, cdf = audit(args.results)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "lightness.json").write_text(json.dumps(summary, indent=2) + "\n")
    plot(summary, cdf, args.output / "lightness.png")
