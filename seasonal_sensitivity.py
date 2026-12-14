"""Recompute the national two-year comparison under alternate sampling choices."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from compare_years import common_sites, seasonal_change
from report import RGB, summarize_changes


def usable_bins(directory):
    manifest = json.loads((directory / "scene_manifest.json").read_text())
    scenes = {scene["id"]: scene for scene in manifest["scenes"]}
    data = defaultdict(dict)
    for row in pq.read_table(directory / "observations.parquet").to_pylist():
        if any(row[band] is None for band in RGB):
            continue
        scene = scenes[row["scene_id"]]
        group = data[row["site_id"], scene["season"]]
        if scene["bin"] in group:
            raise ValueError("Expected at most one observation per site and time bin.")
        group[scene["bin"]] = [row[band] for band in RGB]
    return data


def median_changes(site_id, observations, common_bins):
    seasons = []
    for season in ("spring", "summer"):
        bins = [year[site_id, season] for year in observations]
        keys = [set(group) for group in bins]
        if common_bins:
            shared = keys[0] & keys[1]
            keys = [shared, shared]
        if min(map(len, keys)) < 2:
            return None
        seasons.append(np.array([np.median([group[k] for k in sorted(used)], axis=0)
                                 for group, used in zip(bins, keys, strict=True)]))
    return seasons[1] - seasons[0]


def tie_rule_change(pair, observations, rule):
    """Seasonal change after resolving two-date seasons by a fixed rule.

    With exactly two usable dates, both observations are equidistant from their
    median, so the published nearest-to-median choice is a tie. Replace those
    seasons by the earlier or later observation, or their mean, and keep every
    other published triplet.
    """
    changes = []
    for site, year in zip(pair, observations, strict=True):
        triplets = {}
        for season in ("spring", "summer"):
            group = year[site["site_id"], season]
            if len(group) == 2:
                first, second = (np.array(group[key]) for key in sorted(group))
                triplets[season] = {"earliest": first, "latest": second,
                                    "mean": (first + second) / 2}[rule]
            else:
                triplets[season] = np.array([site[f"{season}_{band}"] for band in RGB])
        changes.append(triplets["summer"] - triplets["spring"])
    return np.array(changes)


def run(earlier, later):
    dirs = (earlier, later)
    settings = [json.loads((d / "summary.json").read_text())["settings"] for d in dirs]
    if settings[0]["year"] >= settings[1]["year"] or settings[0]["block_km"] != settings[1]["block_km"]:
        raise ValueError("Provide two runs in chronological order with the same grid spacing.")
    pairs = common_sites(*(pq.read_table(d / "paired_sites.parquet").to_pylist() for d in dirs))
    observations = [usable_bins(d) for d in dirs]
    sites = []
    changes = []
    medians = []
    shared_medians = []
    tie_rules = {rule: [] for rule in ("earliest", "latest", "mean")}
    for pair in pairs:
        if not all(row["paired"] for row in pair):
            continue
        site = pair[0]
        sites.append(site)
        changes.append(seasonal_change(pair))
        median = median_changes(site["site_id"], observations, False)
        if median is None:
            raise ValueError(f"Paired site {site['site_id']} lacks two usable bins per window.")
        medians.append(median)
        shared_medians.append(median_changes(site["site_id"], observations, True))
        for rule, values in tie_rules.items():
            values.append(tie_rule_change(pair, observations, rule))
    total_weight = sum(a["weight_km2"] for a, _ in pairs)
    seed = settings[0]["seed"]

    def estimate(mask, values):
        selected = [s for s, keep in zip(sites, mask, strict=True) if keep]
        weights = [s["weight_km2"] for s in selected]
        if not weights:
            return {"sites": 0, "frame_weight_fraction": 0}
        data = np.array([v for v, keep in zip(values, mask, strict=True) if keep])
        return {"sites": len(weights), "frame_weight_fraction": sum(weights) / total_weight,
                "annual_change_pp": (100 * np.average(data, axis=0, weights=weights)).tolist(),
                "contrast_by_block_width": {
                    str(width * settings[0]["block_km"]): summarize_changes(
                        selected, data[:, 1] - data[:, 0], seed, block_width=width)
                    for width in (1, 2, 3)}}

    all_sites = [True] * len(sites)
    matched = [x is not None for x in shared_medians]
    return {
        "years": [s["year"] for s in settings], "bands": RGB,
        "published": estimate(all_sites, changes),
        "exclude_worldcover_water": estimate([s["worldcover_code"] != 80 for s in sites], changes),
        "component_median": estimate(all_sites, medians),
        "component_median_on_matched_sites": estimate(matched, medians),
        "matched_bin_median": estimate(matched, shared_medians),
        "two_date_seasons": {str(s["year"]): sum(len(year[key]) == 2 for key in year
                                                 if key[0] in {site["site_id"] for site in sites})
                             for s, year in zip(settings, observations, strict=True)},
        **{f"two_date_{rule}": estimate(all_sites, values) for rule, values in tie_rules.items()},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("earlier", "later", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    result = run(args.earlier, args.later)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
