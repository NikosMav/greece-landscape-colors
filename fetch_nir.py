"""Read Sentinel-2 near-infrared (B08) at the exact observations already selected for each site."""

import argparse
import json
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import rasterio

from sources import COLLECTION, RGB, STAC, get_json, sample_raster

SEASONS = ("spring", "summer")


def selected_scenes(run_dir):
    """Return one row per paired site-season naming the scene of its selected triplet."""
    pairs = pq.read_table(run_dir / "paired_sites.parquet").to_pylist()
    observations = defaultdict(list)
    for row in pq.read_table(run_dir / "observations.parquet").to_pylist():
        if row["red"] is not None:
            observations[row["site_id"], row["date"]].append(row)
    year = json.loads((run_dir / "summary.json").read_text())["settings"]["year"]
    selected = []
    for site in pairs:
        if not site["paired"]:
            continue
        for season in SEASONS:
            triplet = [site[f"{season}_{band}"] for band in RGB]
            matches = {row["scene_id"] for row in observations[site["site_id"], site[f"{season}_selected_date"]]
                       if [row[band] for band in RGB] == triplet}
            if len(matches) != 1:
                raise ValueError(f"Cannot identify one scene for {site['site_id']} {season} {year}.")
            selected.append({"year": year, "site_id": site["site_id"], "season": season,
                             "scene_id": matches.pop(), "lon": site["lon"], "lat": site["lat"]})
    return selected


def nir_asset(scene_id):
    item = get_json(f"{STAC}/collections/{COLLECTION}/items/{scene_id}")
    asset = item["assets"]["nir"]
    return asset["href"], asset["raster:bands"][0]


def read_scene(scene_id, rows):
    href, band = nir_asset(scene_id)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY=3,
                      GDAL_HTTP_TIMEOUT=30, GDAL_HTTP_CONNECTTIMEOUT=10):
        with rasterio.open(href) as dataset:
            values = sample_raster(dataset, [(row["lon"], row["lat"]) for row in rows])
    return [{**row, "nir": None if value == band["nodata"] else
             round(value * band["scale"] + band["offset"], 6), "nir_href": href}
            for row, value in zip(rows, values, strict=True)]


def run(run_dirs, output, workers):
    by_scene = defaultdict(list)
    for run_dir in run_dirs:
        for row in selected_scenes(run_dir):
            by_scene[row["scene_id"]].append(row)
    print(f"Reading B08 for {sum(map(len, by_scene.values()))} site-seasons in {len(by_scene)} scenes",
          flush=True)
    results, errors = [], []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        pending = {pool.submit(read_scene, scene, rows): scene for scene, rows in by_scene.items()}
        for index, future in enumerate(as_completed(pending), 1):
            try:
                results.extend(future.result())
            except (OSError, KeyError, rasterio.errors.RasterioError) as exc:
                errors.append({"scene_id": pending[future], "error": str(exc)})
            if index % 50 == 0 or index == len(pending):
                print(f"Read {index}/{len(pending)} scenes ({len(errors)} failed)", flush=True)
    results.sort(key=lambda row: (row["year"], row["site_id"], row["season"]))
    output.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(results), output / "nir_observations.parquet")
    (output / "nir_fetch.json").write_text(json.dumps({
        "catalogue": STAC, "collection": COLLECTION, "band": "B08 (nir)",
        "site_seasons": len(results), "scenes": len(by_scene),
        "failed_scenes": sorted(errors, key=lambda e: e["scene_id"])}, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path, nargs="+", help="Completed annual run directories")
    parser.add_argument("--output", type=Path, default=Path("runs/nir"))
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()
    run(args.runs, args.output, args.workers)
