"""Compare seasonal reflectance changes at identical sites in two years."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pyarrow.parquet as pq

from atlas import SITE_COLUMNS
from report import RGB, summarize_changes


def common_sites(earlier, later):
    first = {site["site_id"]: site for site in earlier}
    second = {site["site_id"]: site for site in later}
    if len(first) != len(earlier) or len(second) != len(later):
        raise ValueError("Each site ID must occur exactly once per run.")
    if first.keys() != second.keys() or not first:
        raise ValueError("Both runs must use the same nonempty sample.")
    for site_id, site in first.items():
        if any(site[column] != second[site_id][column] for column in SITE_COLUMNS):
            raise ValueError(f"Sample metadata differ for site {site_id}.")
    return [(first[site_id], second[site_id]) for site_id in sorted(first)]


def seasonal_change(sites):
    return np.array([[site[f"summer_{band}"] - site[f"spring_{band}"] for band in RGB]
                     for site in sites])


def compare_group(pairs, years, minimum_dates, seed):
    shared = [(first, second) for first, second in pairs
              if all(site[f"{season}_count"] >= minimum_dates for site in (first, second)
                     for season in ("spring", "summer"))]
    sampled_area = sum(first["weight_km2"] for first, _ in pairs)
    sites = [first for first, _ in shared]
    result = {"sites": len(pairs), "shared_sites": len(shared),
              "shared_area_fraction": sum(site["weight_km2"] for site in sites) / sampled_area}
    if sites:
        first_change = seasonal_change(sites)
        second_change = seasonal_change([second for _, second in shared])
        result["years"] = {str(years[0]): summarize_changes(sites, first_change, seed),
                           str(years[1]): summarize_changes(sites, second_change, seed)}
        result["difference"] = summarize_changes(sites, second_change - first_change, seed)
    return result


def plot_comparison(results, years, output):
    # Show the national estimate and four most-sampled classes at a common scale.
    groups = [("Greece", results["national"])] + sorted(
        ((label, stats) for label, stats in results["by_land_cover"].items()
         if stats["shared_sites"] >= 10),
        key=lambda item: (-item[1]["shared_sites"], item[0]),
    )[:4]
    fig, (annual_ax, change_ax) = plt.subplots(1, 2, figsize=(10.8, 4.6), sharey=True)
    fig.patch.set_facecolor("#faf8f3")
    fig.subplots_adjust(left=.2, right=.97, top=.72, bottom=.23, wspace=.24)
    fig.text(.04, .95, "Did the seasonal shift recur?", fontsize=19, weight="bold", va="top")
    fig.text(.04, .86, f"Sentinel-2 red-band reflectance at the same sites, {years[0]} and {years[1]}",
             fontsize=10, color="#4a4943")
    for ax, title, xlabel in [(annual_ax, "Seasonal change", "Summer minus spring (pp)"),
                               (change_ax, "Difference between years", f"{years[1]} minus {years[0]} shifts (pp)")]:
        ax.set(facecolor="#faf8f3", title=title, xlabel=xlabel)
        ax.grid(axis="x", color="#e3e0d8", linewidth=.8)
        ax.axvline(0, color="#8f8d84", linewidth=.9)
        ax.tick_params(axis="both", length=0, pad=6, labelsize=9)
        for spine in ax.spines.values():
            spine.set_visible(False)
    annual_ax.set_yticks(range(len(groups)), [f"{label}\n{stats['shared_sites']} sites" for label, stats in groups])
    annual_ax.set_ylim(len(groups) - .5, -.5)

    def point(ax, summary, y, color, label=None):
        estimate = 100 * summary["mean_change"]["red"]
        intervals = summary["block_bootstrap_95"]
        if intervals:
            lo, hi = (100 * value for value in intervals["red"])
            ax.hlines(y, lo, hi, color=color, linewidth=1.5, zorder=3)
        ax.scatter(estimate, y, color=color, s=22, zorder=4, label=label)

    for row, (_, stats) in enumerate(groups):
        for year, offset, color in zip(years, (-.13, .13), ("#27766d", "#ad5a32")):
            point(annual_ax, stats["years"][str(year)], row + offset, color, str(year) if row == 0 else None)
        point(change_ax, stats["difference"], row, "#504069")
    handles, labels = annual_ax.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper right", bbox_to_anchor=(.98, .92), ncols=2,
               frameon=False, fontsize=9)
    fig.text(.04, .06, "Points are area-weighted means. Lines show exploratory 95% spatial block intervals.",
             fontsize=8, color="#4a4943")
    fig.text(.04, .028, "Sites needed at least two usable dates in each window. pp = percentage points.",
             fontsize=8, color="#4a4943")
    fig.savefig(output, dpi=170)
    plt.close(fig)


def compare(earlier, later, output):
    settings = [json.loads((path / "summary.json").read_text())["settings"]
                for path in (earlier, later)]
    if any(setting.get("benchmark_blocks") for setting in settings):
        raise ValueError("Benchmark subsets cover a few grid blocks and cannot support national estimates.")
    years = [setting["year"] for setting in settings]
    if years[0] >= years[1]:
        raise ValueError("Provide the earlier run first and the later run second.")
    pairs = common_sites(*(pq.read_table(path / "paired_sites.parquet").to_pylist()
                           for path in (earlier, later)))
    by_cover = defaultdict(list)
    for first, second in pairs:
        by_cover[first["land_cover"]].append((first, second))
    results = {}
    for minimum_dates in (2, 3):
        results[str(minimum_dates)] = {
            "national": compare_group(pairs, years, minimum_dates, settings[0]["seed"]),
            "by_land_cover": {cover: compare_group(group, years, minimum_dates, settings[0]["seed"])
                              for cover, group in sorted(by_cover.items())},
        }
    if not results["2"]["national"]["shared_sites"]:
        raise ValueError("There are no sites with two usable dates in all four windows.")
    output.mkdir(parents=True, exist_ok=True)
    (output / "summary.json").write_text(json.dumps({"years": years, "by_minimum_dates": results}, indent=2) + "\n")
    plot_comparison(results["2"], years, output / "red_band_comparison.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("earlier", type=Path, help="Directory of the earlier run")
    parser.add_argument("later", type=Path, help="Directory of the later run")
    parser.add_argument("output", type=Path, help="Directory for comparison statistics and figure")
    args = parser.parse_args()
    if args.output.resolve() in {args.earlier.resolve(), args.later.resolve()}:
        parser.error("Choose an output directory separate from both annual runs.")
    compare(args.earlier, args.later, args.output)
