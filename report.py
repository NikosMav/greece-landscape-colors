"""Create the coverage map and paired seasonal reflectance summary."""

from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from matplotlib.collections import PolyCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
from pyproj import Transformer

RGB = ("red", "green", "blue")
GROUPS = ("Tree cover", "Shrubland", "Grassland", "Cropland", "Built-up", "Bare or sparse")


def weighted_fraction(rows):
    total = sum(row["weight_km2"] for row in rows)
    return sum(row["weight_km2"] for row in rows if row["paired"]) / total if total else None


def group_summary(rows, seed):
    eligible = [row for row in rows if row["paired"]]
    blocks = {row["block"] for row in eligible}
    summary = {"sites": len(rows), "paired_sites": len(eligible), "paired_blocks": len(blocks),
               "paired_area_fraction": weighted_fraction(rows), "mean_change": None,
               "block_bootstrap_95": None}
    if not eligible:
        return summary

    changes = [[site[f"summer_{band}"] - site[f"spring_{band}"] for band in RGB]
               for site in eligible]
    return {**summary, **summarize_changes(eligible, changes, seed)}


def summarize_changes(sites, changes, seed, block_width=2):
    """Estimate weighted band changes and resample adjacent spatial blocks."""
    block_totals = defaultdict(lambda: np.zeros(4))
    for row, change in zip(sites, changes, strict=True):
        col, line = map(int, row["block"].split("_"))
        weight = row["weight_km2"]
        block_totals[col // block_width, line // block_width] += weight * np.array([1, *change])
    totals = np.array([block_totals[key] for key in sorted(block_totals)])
    combined = totals.sum(axis=0)
    summary = {"mean_change": dict(zip(RGB, (combined[1:] / combined[0]).tolist())),
               "paired_bootstrap_blocks": len(totals), "block_bootstrap_95": None}
    if len(totals) >= 10:
        rng = np.random.default_rng(seed)
        draw = rng.integers(len(totals), size=(1999, len(totals)))
        replicates = totals[draw].sum(axis=1)
        intervals = np.quantile(replicates[:, 1:] / replicates[:, :1], [.025, .975], axis=0)
        summary["block_bootstrap_95"] = dict(zip(RGB, intervals.T.tolist()))
    return summary


def report(country, pairs, args, output):
    by_cover, by_block = defaultdict(list), defaultdict(list)
    for row in pairs:
        by_cover[row["land_cover"]].append(row)
        by_block[row["block"]].append(row)
    groups = {name: group_summary(rows, args.seed) for name, rows in sorted(by_cover.items())}
    area = sum(row["weight_km2"] for row in pairs)
    coverage = {n: sum(row["weight_km2"] for row in pairs
                       if min(row["spring_count"], row["summer_count"]) >= n) / area
                for n in range(1, 5)}
    stats = {"sites": len(pairs), "blocks": len(by_block),
             "sample_frame_km2": round(area, 1),
             "paired_sites": sum(row["paired"] for row in pairs),
             "paired_area_fraction": coverage[2], "coverage_by_min_dates": coverage,
             "by_land_cover": groups}

    fig, (map_ax, plot_ax) = plt.subplots(1, 2, figsize=(11.5, 5.2), layout="constrained")
    fig.set_facecolor("#faf8f3")
    for ax in (map_ax, plot_ax):
        ax.set_facecolor("#faf8f3")
    fig.suptitle(f"Greece in two seasons · {args.year}", fontsize=19, fontweight="bold")
    project = Transformer.from_crs(4326, 3035, always_xy=True)
    land = shapely.transform(country, project.transform, interleaved=False)
    pieces = land.geoms if land.geom_type == "MultiPolygon" else [land]
    map_ax.add_collection(PolyCollection([list(p.exterior.coords) for p in pieces if p.area > 0],
                                         facecolors="#e8e5dc", edgecolors="#d0cdc2",
                                         linewidths=0.3))
    locations = []
    for block, rows in sorted(by_block.items()):
        col, row = map(int, block.split("_"))
        size = args.block_km * 1000
        locations.append(((col + .5) * size, (row + .5) * size, weighted_fraction(rows)))
    x, y, fraction = zip(*locations)
    coverage_colors = LinearSegmentedColormap.from_list("coverage", ["#ab4b47", "#316666"])
    colors = map_ax.scatter(x, y, c=fraction, s=15, cmap=coverage_colors, norm=Normalize(0, 1),
                            linewidths=0, zorder=3)
    map_ax.set(aspect="equal", title="Paired seasonal coverage by sampling block")
    map_ax.autoscale()
    map_ax.set_axis_off()
    fig.colorbar(colors, ax=map_ax, shrink=.62, label="Fraction of sampled sites paired",
                 ticks=(0, .5, 1), location="bottom", pad=.02)

    shown = [name for name in GROUPS if name in groups and groups[name]["paired_blocks"] >= 5]
    plot_ax.axvline(0, color="#8f8d84", linewidth=0.9, zorder=1)
    if shown:
        indices = np.arange(len(shown))
        for i, (band, color) in enumerate(zip(RGB, ("#c25045", "#40805b", "#4678a3"))):
            values = [100 * groups[name]["mean_change"][band] for name in shown]
            levels = indices + (i - 1) * .21
            plot_ax.barh(levels, values, height=.19, color=color, label=band.title(), zorder=2)
            for name, level in zip(shown, levels):
                intervals = groups[name]["block_bootstrap_95"]
                if intervals:
                    lower, upper = [100 * value for value in intervals[band]]
                    plot_ax.hlines(level, lower, upper, color="#302f2b", linewidth=.8, zorder=3)
        plot_ax.set_yticks(indices, [f"{name} ({groups[name]['paired_blocks']})" for name in shown])
        plot_ax.invert_yaxis()
        plot_ax.legend(loc="upper right", frameon=False, ncols=3)
    else:
        plot_ax.text(.5, .5, "Fewer than five paired blocks per class", ha="center",
                     transform=plot_ax.transAxes)
        plot_ax.set_yticks([])
    for spine in plot_ax.spines.values():
        spine.set_visible(False)
    plot_ax.set(title="Mean paired change by land cover (blocks)",
                xlabel="July–August minus April–May · reflectance percentage points")
    fig.text(.5, -.015, "Sentinel-2 L2A · ESA WorldCover 2021 · © EuroGeographics for the administrative boundaries",
             fontsize=8, ha="center", color="#57564e")
    fig.text(.75, -.05, "Lines show 95% spatial block bootstrap intervals where available",
             fontsize=8, ha="center", color="#57564e")
    fig.savefig(output / "greece_seasonal_colors.png", dpi=170, bbox_inches="tight", pad_inches=.2)
    plt.close(fig)
    return stats
