"""How often does an individual Greek landscape observation match a woodland fabric shade?

The national comparison asks whether one pooled color lies inside the fabric's
range. This analysis scores every modeled site-season color against the three
prescribed shades. It also searches for the three observed landscape colors
that best summarize the sample, which bounds how well any three-color palette
could do under the same measurement model.
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

import colour
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pyarrow.parquet as pq

from compare_years import common_sites
from report import RGB

SEASONS = ("spring", "summer")
YEARS = (2025, 2026)
# ΠΕΔ-Α-00474 edition 3, addition LXIX, Table I (PDF p. 154). Table II
# (p. 155) accepts production lots within CMC(2:1) ΔE 1 of these targets.
FABRIC = {
    "Light green": (45.36, -2.06, 19.01),
    "Deep green": (24.99, -9.09, 6.72),
    "Earthy brown": (28.83, 4.24, 12.77),
}
FABRIC_TOLERANCE_CMC = 1.0
THRESHOLDS = (3, 5, 10)
BOOTSTRAP = 1999
SEED = 47
NATURAL = {10, 20, 30, 60, 90}


def load_observations(results):
    """Return Lab coordinates, weights and metadata for every paired site-season."""
    benchmark = json.loads((results / "visible-color/soil-transfer.json").read_text())
    matrix = np.array(benchmark["sovdat_white_normalized_band_to_xyz"])
    white_xy = colour.XYZ_to_xy(matrix.sum(axis=0))
    pairs = common_sites(*(pq.read_table(results / str(year) / "paired_sites.parquet").to_pylist()
                           for year in YEARS))
    pairs = [pair for pair in pairs if all(site["paired"] for site in pair)]
    rows = []
    for pair in pairs:
        for year, site in zip(YEARS, pair, strict=True):
            for season in SEASONS:
                rows.append({"site_id": site["site_id"], "block": site["block"], "year": year,
                             "season": season, "lon": site["lon"], "lat": site["lat"],
                             "land_cover": site["land_cover"], "worldcover_code": site["worldcover_code"],
                             "weight": site["weight_km2"] / 4,
                             "rgb": [site[f"{season}_{band}"] for band in RGB]})
    rgb = np.array([row["rgb"] for row in rows])
    xyz = rgb @ matrix
    lab = colour.XYZ_to_Lab(xyz, white_xy)
    physical = ~((rgb < 0).any(axis=1) | (xyz < 0).any(axis=1))
    return rows, lab, xyz, physical, white_xy


def delta_e(lab, targets, method="CIE 2000"):
    """Pairwise color differences with shape (observations, targets)."""
    targets = np.asarray(targets, dtype=float)
    return np.stack([colour.delta_E(lab, target, method=method) for target in targets], axis=1)


def delta_e_cmc(lab, targets):
    # CMC(l:c) weights lightness, chroma and hue by the reference color, which
    # colour-science takes as its first argument. The fabric target is the reference.
    targets = np.asarray(targets, dtype=float)
    return np.stack([colour.delta_E(np.broadcast_to(target, lab.shape), lab, method="CMC", l=2, c=1)
                     for target in targets], axis=1)


def weighted_k_medoids(lab, weights, k, seed=SEED, restarts=8, max_iterations=50):
    """Choose k observed colors minimizing weighted mean ΔE00 to the nearest one."""
    distances = np.stack([colour.delta_E(lab, point, method="CIE 2000") for point in lab], axis=1)
    weights = np.asarray(weights, dtype=float)

    def cost(medoids):
        return float(np.average(distances[:, medoids].min(axis=1), weights=weights))

    # Deterministic greedy start, then randomized restarts; keep the best swap optimum.
    starts = []
    greedy = [int(np.argmin(weights @ distances))]
    while len(greedy) < k:
        current = distances[:, greedy].min(axis=1)
        gains = weights @ np.maximum(current[:, None] - distances, 0)
        gains[greedy] = -1
        greedy.append(int(np.argmax(gains)))
    starts.append(greedy)
    rng = np.random.default_rng(seed)
    starts += [list(rng.choice(len(lab), k, replace=False, p=weights / weights.sum()))
               for _ in range(restarts)]

    best, best_cost = None, np.inf
    for medoids in starts:
        medoids, current = list(medoids), cost(medoids)
        for _ in range(max_iterations):
            improved = False
            for slot in range(k):
                trial = np.array(medoids)
                candidates = np.empty(len(lab))
                for candidate in range(len(lab)):
                    trial[slot] = candidate
                    candidates[candidate] = cost(trial)
                candidate = int(np.argmin(candidates))
                if candidates[candidate] < current - 1e-9:
                    medoids[slot], current, improved = candidate, candidates[candidate], True
            if not improved:
                break
        if current < best_cost:
            best, best_cost = sorted(medoids, key=lambda i: lab[i, 0], reverse=True), current
    return best, best_cost


def block_bootstrap(rows, values, seed=SEED, block_width=2):
    """95% interval for a weighted mean by resampling adjacent 2 × 2 groups of grid blocks."""
    totals = defaultdict(lambda: np.zeros(2))
    for row, value in zip(rows, values, strict=True):
        col, line = map(int, row["block"].split("_"))
        totals[col // block_width, line // block_width] += row["weight"] * np.array([1, value])
    totals = np.array([totals[key] for key in sorted(totals)])
    estimate = totals[:, 1].sum() / totals[:, 0].sum()
    rng = np.random.default_rng(seed)
    draws = totals[rng.integers(len(totals), size=(BOOTSTRAP, len(totals)))].sum(axis=1)
    low, high = np.quantile(draws[:, 1] / draws[:, 0], [.025, .975])
    return {"estimate": float(estimate), "ci95": [float(low), float(high)], "groups": len(totals)}


def scorecard(rows, nearest, mask=None):
    """Weighted mean nearest ΔE00 and share of weight within each threshold."""
    mask = np.ones(len(rows), dtype=bool) if mask is None else mask
    subset = [row for row, keep in zip(rows, mask, strict=True) if keep]
    values = nearest[mask]
    result = {"site_seasons": int(mask.sum()), "mean_nearest_delta_e00": block_bootstrap(subset, values)}
    for threshold in THRESHOLDS:
        result[f"share_within_{threshold}"] = block_bootstrap(subset, (values <= threshold).astype(float))
    return result


def lab_to_hex(lab, white_xy):
    rgb = colour.XYZ_to_sRGB(colour.Lab_to_XYZ(np.asarray(lab, dtype=float), white_xy), white_xy)
    rgb = np.clip(rgb, 0, 1)
    return "#" + "".join(f"{round(255 * value):02x}" for value in rgb)


def analyse(results):
    rows, lab, _, physical, white_xy = load_observations(results)
    weights = np.array([row["weight"] for row in rows])
    fabric = np.array(list(FABRIC.values()))
    de00 = delta_e(lab, fabric)
    cmc = delta_e_cmc(lab, fabric)
    nearest = de00.min(axis=1)
    nearest_shade = de00.argmin(axis=1)
    names = list(FABRIC)

    medoids, optimal_cost = weighted_k_medoids(lab, weights, 3)
    optimal = lab[medoids]
    optimal_nearest = delta_e(lab, optimal).min(axis=1)
    pooled_lab = colour.XYZ_to_Lab(np.average(colour.Lab_to_XYZ(lab, white_xy), weights=weights, axis=0),
                                   white_xy)
    single_nearest = delta_e(lab, [pooled_lab])[:, 0]

    covers = sorted({row["land_cover"] for row in rows})
    summary = {
        "observations": len(rows), "sites": len({row["site_id"] for row in rows}),
        "years": list(YEARS), "seasons": list(SEASONS),
        "fabric_targets_lab": FABRIC, "fabric_tolerance_cmc_2_1": FABRIC_TOLERANCE_CMC,
        "within_fabric_tolerance_cmc": {
            "site_seasons": int((cmc.min(axis=1) <= FABRIC_TOLERANCE_CMC).sum()),
            "weight_share": float(weights[cmc.min(axis=1) <= FABRIC_TOLERANCE_CMC].sum() / weights.sum()),
        },
        "nearest_shade_weight_share": {
            name: float(weights[nearest_shade == i].sum() / weights.sum()) for i, name in enumerate(names)},
        "palettes": {
            "fabric": {"lab": fabric.tolist(), "hex": [lab_to_hex(c, white_xy) for c in fabric],
                       "score": scorecard(rows, nearest)},
            "optimal_observed_three": {
                "lab": optimal.round(2).tolist(), "hex": [lab_to_hex(c, white_xy) for c in optimal],
                "sites": [{key: rows[i][key] for key in ("site_id", "year", "season", "land_cover", "lon", "lat")}
                          for i in medoids],
                "score": scorecard(rows, optimal_nearest)},
            "single_pooled_mean": {"lab": [pooled_lab.round(2).tolist()], "hex": [lab_to_hex(pooled_lab, white_xy)],
                                   "score": scorecard(rows, single_nearest)},
        },
        "fabric_by_season": {season: scorecard(rows, nearest, np.array([r["season"] == season for r in rows]))
                             for season in SEASONS},
        "fabric_by_land_cover": {
            cover: scorecard(rows, nearest, np.array([r["land_cover"] == cover for r in rows]))
            for cover in covers if sum(r["land_cover"] == cover for r in rows) >= 40},
        "fabric_natural_cover_only": scorecard(
            rows, nearest, np.array([r["worldcover_code"] in NATURAL for r in rows])),
        "fabric_physical_triplets_only": scorecard(rows, nearest, physical),
        "conversion_error_reference": "results/visible-color/soil-transfer.md: median 0.76, p90 2.32 ΔE00",
    }
    for season in SEASONS:
        mask = np.array([row["season"] == season for row in rows])
        chosen, _ = weighted_k_medoids(lab[mask], weights[mask], 3)
        season_lab = lab[mask][chosen]
        summary.setdefault("optimal_by_season", {})[season] = {
            "lab": season_lab.round(2).tolist(), "hex": [lab_to_hex(c, white_xy) for c in season_lab],
            "score": scorecard([r for r, keep in zip(rows, mask) if keep],
                               delta_e(lab[mask], season_lab).min(axis=1))}
    observations = [{"site_id": row["site_id"], "year": row["year"], "season": row["season"],
                     "lon": round(row["lon"], 5), "lat": round(row["lat"], 5),
                     "land_cover": row["land_cover"], "weight_km2": round(4 * row["weight"], 2),
                     "lab": lab[i].round(2).tolist(), "hex": lab_to_hex(lab[i], white_xy),
                     "nearest_shade": names[nearest_shade[i]],
                     "delta_e00": [round(float(v), 2) for v in de00[i]],
                     "physical": bool(physical[i])}
                    for i, row in enumerate(rows)]
    return summary, observations, (lab, weights, nearest, optimal_nearest, rows, white_xy)


def plot(summary, state, output):
    lab, weights, nearest, optimal_nearest, rows, white_xy = state
    fig = plt.figure(figsize=(12, 6.6), facecolor="#faf8f3")
    grid = fig.add_gridspec(2, 3, height_ratios=(.7, 1.4), hspace=.3, wspace=.3,
                            left=.065, right=.975, top=.84, bottom=.1)
    fig.text(.065, .945, "Does any Greek landscape wear the Greek Lizard palette?", fontsize=18, weight="bold")
    fig.text(.065, .895, "1,340 modeled Sentinel-2 site-season colors, 2025–2026, compared with the "
             "ΠΕΔ-Α-00474 Table I fabric targets", fontsize=10, color="#4a4943")

    palettes = [("Fabric specification", summary["palettes"]["fabric"]),
                ("Best three observed landscape colors", summary["palettes"]["optimal_observed_three"]),
                ("Pooled national mean", summary["palettes"]["single_pooled_mean"])]
    for column, (title, palette) in enumerate(palettes):
        ax = fig.add_subplot(grid[0, column])
        ax.set_axis_off()
        score = palette["score"]["mean_nearest_delta_e00"]
        ax.text(0, 1.5, title, fontsize=10, weight="bold", va="bottom")
        ax.text(0, 1.18, f"Mean ΔE00 to nearest: {score['estimate']:.1f} "
                f"({score['ci95'][0]:.1f}–{score['ci95'][1]:.1f})", fontsize=8.5, color="#4a4943", va="bottom")
        for i, (color, coords) in enumerate(zip(palette["hex"], palette["lab"])):
            ax.add_patch(plt.Rectangle((i * 1.05, 0), 1, 1, color=color))
            ax.text(i * 1.05 + .5, -.1, "L* {:.0f}\na* {:+.0f}  b* {:+.0f}".format(*coords),
                    ha="center", va="top", fontsize=7.5, color="#403d36", linespacing=1.3)
        ax.set(xlim=(-.02, 3.15), ylim=(-.75, 1.9))

    ax = fig.add_subplot(grid[1, :2])
    for values, label, color in [(nearest, "Nearest fabric shade", "#ad5a32"),
                                 (optimal_nearest, "Nearest of the best three observed colors", "#27766d")]:
        order = np.argsort(values)
        share = 100 * np.cumsum(weights[order]) / weights.sum()
        ax.step(np.r_[0, values[order]], np.r_[0, share], where="post", color=color, linewidth=2, label=label)
    for threshold in THRESHOLDS:
        ax.axvline(threshold, color="#c9c5ba", linewidth=.8, zorder=0)
        ax.text(threshold + .25, 2, f"ΔE {threshold}", fontsize=7.5, color="#6b6960")
    ax.axvspan(0, 2.32, color="#8f8d84", alpha=.12)
    ax.text(.2, 97, "conversion\nerror p90", fontsize=7, color="#6b6960", va="top")
    ax.set(xlim=(0, 25), ylim=(0, 101), xlabel="Color difference to the nearest palette color (CIEDE2000)",
           ylabel="Cumulative land-area weight (%)", facecolor="#faf8f3")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=.25)
    ax.legend(frameon=False, loc="center right", fontsize=8.5)

    ax = fig.add_subplot(grid[1, 2])
    ax.set_facecolor("#faf8f3")
    colors = np.clip(colour.XYZ_to_sRGB(colour.Lab_to_XYZ(lab, white_xy), white_xy), 0, 1)
    ax.scatter(lab[:, 1], lab[:, 2], c=colors, s=4 + 40 * weights / weights.max(), linewidths=0, alpha=.9)
    for name, coords in FABRIC.items():
        ax.scatter(coords[1], coords[2], marker="s", s=90, color="none", edgecolors="#1f1e1b", linewidths=1.4)
        ax.annotate(name, (coords[1], coords[2]), xytext=(7, -10), textcoords="offset points", fontsize=7.5,
                    weight="bold")
    shown = (lab[:, 1] >= -16) & (lab[:, 1] <= 10) & (lab[:, 2] >= -8) & (lab[:, 2] <= 50)
    ax.set(xlabel="a* (green → red)", ylabel="b* (blue → yellow)", xlim=(-16, 10), ylim=(-8, 50))
    ax.text(.98, .98, f"{(~shown).sum()} points beyond the axes", transform=ax.transAxes, ha="right", va="top",
            fontsize=7, color="#6b6960")
    ax.set_title("Landscape colors and fabric targets", loc="left", fontsize=10, weight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(.065, .022, "Modeled with the white-normalized Sovdat conversion. Intervals: 95% spatial block bootstrap. "
             "Shaded band: 90th-percentile conversion error on Greek soils.", fontsize=7.5, color="#4a4943")
    fig.savefig(output, dpi=170)
    plt.close(fig)


def plot_map(observations, white_xy, output, outline=None):
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.9), facecolor="#faf8f3")
    fig.subplots_adjust(left=.02, right=.98, top=.84, bottom=.06, wspace=.03)
    fig.text(.03, .95, "The colors of Greece, site by site", fontsize=18, weight="bold")
    fig.text(.03, .9, "Modeled daylight color of each Sentinel-2 site, CIELAB mean of 2025 and 2026",
             fontsize=10, color="#4a4943")
    rings = []
    if outline is not None and outline.exists():
        for feature in json.loads(outline.read_text(encoding="utf-8"))["features"]:
            geometry = feature["geometry"]
            polygons = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
            rings += [np.array(polygon[0]) for polygon in polygons]
    for ax, (season, title) in zip(axes, [("spring", "April–May"), ("summer", "July–August")]):
        for ring in rings:
            ax.fill(ring[:, 0], ring[:, 1], color="#2b2d30", linewidth=.4, edgecolor="#45484c")
        chosen = defaultdict(list)
        for row in observations:
            if row["season"] == season:
                chosen[row["site_id"]].append(row)
        lon = [rows[0]["lon"] for rows in chosen.values()]
        lat = [rows[0]["lat"] for rows in chosen.values()]
        mean_lab = np.array([np.mean([r["lab"] for r in rows], axis=0) for rows in chosen.values()])
        colors = np.clip(colour.XYZ_to_sRGB(colour.Lab_to_XYZ(mean_lab, white_xy), white_xy), 0, 1)
        ax.scatter(lon, lat, c=colors, s=52, linewidths=.4, edgecolors="#ffffff66", zorder=3)
        ax.set(aspect=1 / np.cos(np.radians(38.5)), facecolor="#17191b", xlim=(19.2, 29.9), ylim=(34.7, 41.9))
        ax.set_xticks([]), ax.set_yticks([])
        ax.text(.03, .95, title, transform=ax.transAxes, color="white", fontsize=12, weight="bold", va="top")
        for spine in ax.spines.values():
            spine.set_visible(False)
    fig.text(.03, .02, "Sentinel-2 L2A 2025–2026 · © EuroGeographics for the administrative boundaries",
             fontsize=7.5, color="#4a4943")
    fig.savefig(output, dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--results", type=Path, default=Path("results"))
    parser.add_argument("--output", type=Path, default=Path("runs/palette-match"))
    parser.add_argument("--outline", type=Path, default=Path("site/data/greece.geojson"),
                        help="Optional GISCO country outline for the map figure")
    args = parser.parse_args()
    summary, observations, state = analyse(args.results)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
                                             encoding="utf-8")
    (args.output / "observations.json").write_text(json.dumps(observations, separators=(",", ":")) + "\n")
    plot(summary, state, args.output / "palette_match.png")
    plot_map(observations, state[-1], args.output / "colors_of_greece.png", args.outline)
    fabric = summary["palettes"]["fabric"]["score"]
    print(json.dumps({key: fabric[key] for key in fabric}, indent=1))
