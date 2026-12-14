"""Generate a spatially balanced two-season sample of Greek land colors."""

import argparse
import hashlib
import json
import platform
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import rasterio
import shapely
from pyproj import Transformer
from shapely.geometry import box, shape
from shapely.strtree import STRtree

from report import report
from sources import (
    BOUNDARY_URL,
    COLLECTION,
    RGB,
    STAC,
    get_json,
    observe,
    representative,
    season_catalog,
    worldcover_labels,
)

SITE_COLUMNS = ("site_id", "block", "lon", "lat", "weight_km2", "worldcover_code", "land_cover")


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def national_frame(boundary):
    return shapely.union_all([shapely.make_valid(shape(f["geometry"]))
                              for f in boundary["features"]])


def boundary_digest(boundary):
    return hashlib.sha256(json.dumps(boundary, sort_keys=True).encode()).hexdigest()


def load_saved_sites(directory, digest):
    manifest = json.loads((directory / "scene_manifest.json").read_text())
    if manifest["boundary_sha256"] != digest:
        raise ValueError("The saved sites use a different boundary version.")
    settings = json.loads((directory / "summary.json").read_text())["settings"]
    sample_file = directory / "paired_sites.parquet"
    sites = pq.read_table(sample_file, columns=list(SITE_COLUMNS)).to_pylist()
    if not sites or len(sites) != len({site["site_id"] for site in sites}):
        raise ValueError("The saved sample must contain unique site IDs and at least one site.")
    with sample_file.open("rb") as sample_data:
        checksum = hashlib.file_digest(sample_data, "sha256").hexdigest()
    provenance = {"year": settings["year"], "paired_sites_sha256": checksum}
    return sites, manifest["worldcover_tiles"], settings, provenance


def sample_sites(country, km, count, seed):
    equal_area = Transformer.from_crs(4326, 3035, always_xy=True)
    geographic = Transformer.from_crs(3035, 4326, always_xy=True)
    land = shapely.transform(country, equal_area.transform, interleaved=False)
    x0, y0, x1, y1 = land.bounds
    size = km * 1000
    rng = np.random.default_rng(seed)
    sites = []
    for col in range(int(x0 // size), int(x1 // size) + 1):
        for row in range(int(y0 // size), int(y1 // size) + 1):
            cell = box(col * size, row * size, (col + 1) * size, (row + 1) * size)
            clip = cell.intersection(land)
            if clip.area <= 0:
                continue
            # Sample individual components by area so narrow islands do not
            # force repeated draws from the entire block's bounding box.
            if clip.geom_type == "Polygon":
                parts = [clip]
            else:
                parts = [p for p in shapely.get_parts(clip) if p.area > 0]
            areas = np.array([p.area for p in parts])
            for i, component in enumerate(rng.choice(len(parts), count, p=areas / areas.sum())):
                polygon = parts[component]
                a, b, c, d = polygon.bounds
                while True:
                    x, y = rng.uniform(a, c), rng.uniform(b, d)
                    if shapely.contains_xy(polygon, x, y):
                        break
                lon, lat = geographic.transform(x, y)
                block = f"{col}_{row}"
                sites.append({"site_id": f"{block}_{i}", "block": block, "lon": lon,
                              "lat": lat, "weight_km2": clip.area / count / 1e6})
    return sites


def choose_candidates(catalog, sites):
    points = shapely.points([s["lon"] for s in sites], [s["lat"] for s in sites])
    tasks = defaultdict(list)
    manifest = {}
    for period in catalog:
        items = sorted(period["items"], key=lambda s: (s["cloud_pct"], s["datetime"], s["id"]))
        if not items:
            continue
        tree = STRtree([shape(s["geometry"]) for s in items])
        queries, matches = tree.query(points, predicate="covered_by")
        chosen = {}
        for site_index, scene_index in zip(queries, matches):
            chosen[site_index] = min(chosen.get(site_index, scene_index), scene_index)
        for site_index, scene_index in sorted(chosen.items()):
            item = items[scene_index]
            scene_id = item["id"]
            tasks[scene_id].append(sites[site_index])
            manifest[scene_id] = {**item, "season": period["season"], "bin": period["bin"]}
    return tasks, manifest


def fetch_observations(tasks, manifest, workers):
    observations, errors = [], []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        pending = {pool.submit(observe, manifest[key], sites): key
                   for key, sites in tasks.items()}
        for index, future in enumerate(as_completed(pending), 1):
            scene = pending[future]
            try:
                observations.extend(future.result())
            except (OSError, rasterio.errors.RasterioError) as exc:
                errors.append({"scene_id": scene, "error": str(exc)})
            if index % 40 == 0 or index == len(pending):
                print(f"Read {index}/{len(pending)} scenes ({len(errors)} failed)", flush=True)
    observations.sort(key=lambda row: (row["site_id"], row["scene_id"]))
    return observations, sorted(errors, key=lambda row: row["scene_id"])


def join_seasons(sites, observations, manifest, attempts=None):
    good = defaultdict(list)
    for row in observations:
        scene = manifest[row["scene_id"]]
        row["date"] = scene["datetime"][:10]
        row["season"] = scene["season"]
        if row["red"] is not None:
            good[row["site_id"], row["season"]].append(row)
    pairs = []
    for site in sites:
        result = dict(site)
        for season in ("spring", "summer"):
            candidates = sorted(good[site["site_id"], season],
                                key=lambda row: (row["date"], row["scene_id"]))
            unique = {}
            for candidate in candidates:
                unique.setdefault(candidate["date"], candidate)
            selected = representative(list(unique.values()))
            result[f"{season}_count"] = len(unique)
            result[f"{season}_attempted"] = 0 if attempts is None else attempts[site["site_id"], season]
            result[f"{season}_selected_date"] = selected["date"] if selected else None
            for band in RGB:
                result[f"{season}_{band}"] = selected[band] if selected else None
        result["paired"] = all(result[f"{season}_count"] >= 2 for season in ("spring", "summer"))
        pairs.append(result)
    return pairs


def run(args):
    start = time.monotonic()
    output = args.output
    output.mkdir(parents=True, exist_ok=True)
    boundary = get_json(BOUNDARY_URL)
    country = national_frame(boundary)
    digest = boundary_digest(boundary)
    provenance = None
    if args.sites_from:
        sites, world_tiles, settings, provenance = load_saved_sites(args.sites_from, digest)
        args.block_km = settings["block_km"]
        args.sites_per_block = settings["sites_per_block"]
        args.seed = settings["seed"]
        args.benchmark_blocks = settings["benchmark_blocks"]
        print(f"Reused {len(sites)} locations and reference labels from {provenance['year']}", flush=True)
    else:
        sites = sample_sites(country, args.block_km, args.sites_per_block, args.seed)
        if args.benchmark_blocks:
            blocks = sorted({site["block"] for site in sites})
            indices = np.linspace(0, len(blocks) - 1, args.benchmark_blocks, dtype=int)
            keep = {blocks[i] for i in indices}
            sites = [site for site in sites if site["block"] in keep]
        print(f"Sampled {len(sites)} sites across {len({s['block'] for s in sites})} land blocks",
              flush=True)
        world_tiles = worldcover_labels(sites, args.workers)
        print(f'Labelled from {len(world_tiles)} WorldCover tiles', flush=True)
    query = json.dumps({"stac": STAC, "collection": COLLECTION, "year": args.year,
                        "bounds": [round(value, 6) for value in country.bounds]}, sort_keys=True)
    fingerprint = hashlib.sha256(query.encode()).hexdigest()[:12]
    catalog_file = output / f".catalog-{args.year}-{fingerprint}.json"
    if catalog_file.exists():
        catalog = json.loads(catalog_file.read_text())
    else:
        catalog = season_catalog(country.bounds, args.year, args.workers)
        save_json(catalog_file, catalog)
    print(f"Searched {sum(len(p['items']) for p in catalog)} catalog items", flush=True)
    tasks, manifest = choose_candidates(catalog, sites)
    save_json(output / "scene_manifest.json", {
        "catalogue": STAC, "collection": COLLECTION, "boundary_url": BOUNDARY_URL,
        "boundary_sha256": digest,
        "worldcover_tiles": world_tiles,
        **({"site_source": provenance} if provenance else {}),
        "scenes": [{**manifest[key], "sites_requested": len(tasks[key])} for key in sorted(tasks)],
    })
    observations, errors = fetch_observations(tasks, manifest, args.workers)
    attempts = Counter((site["site_id"], manifest[key]["season"])
                       for key, members in tasks.items() for site in members)
    pairs = join_seasons(sites, observations, manifest, attempts)
    pq.write_table(pa.Table.from_pylist(pairs), output / "paired_sites.parquet")
    pq.write_table(pa.Table.from_pylist(observations), output / "observations.parquet")
    statistics = report(country, pairs, args, output)
    statistics.update({"settings": {"year": args.year, "block_km": args.block_km,
                                    "sites_per_block": args.sites_per_block, "seed": args.seed,
                                    "workers": args.workers, "benchmark_blocks": args.benchmark_blocks},
                       "catalog_items": sum(len(p["items"]) for p in catalog),
                       "scenes_requested": len(tasks), "observations_with_scl": len(observations),
                       "failed_scenes": errors, "elapsed_seconds": round(time.monotonic() - start, 1),
                       "software": {"python": platform.python_version(),
                                    "rasterio": rasterio.__version__, "gdal": rasterio.__gdal_version__}})
    save_json(output / "summary.json", statistics)
    print(f"Paired area fraction {statistics['paired_area_fraction']:.1%}", flush=True)
    print(f"Elapsed {statistics['elapsed_seconds']:.1f} seconds", flush=True)


def redraw(output):
    summary_file = output / "summary.json"
    summary = json.loads(summary_file.read_text())
    boundary = get_json(BOUNDARY_URL)
    digest = boundary_digest(boundary)
    manifest = json.loads((output / "scene_manifest.json").read_text())
    if digest != manifest["boundary_sha256"]:
        raise ValueError("The current boundary differs from the one used for this sample.")
    pairs = pq.read_table(output / "paired_sites.parquet").to_pylist()
    stats = report(national_frame(boundary), pairs, SimpleNamespace(**summary["settings"]), output)
    save_json(summary_file, {**summary, **stats})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Output directory, defaults to runs/<year>")
    parser.add_argument("--year", type=int, default=2025)
    parser.add_argument("--block-km", type=int, default=30)
    parser.add_argument("--sites-per-block", type=int, default=3)
    parser.add_argument("--seed", type=int, default=47)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--benchmark-blocks", type=int, default=0,
                        help="Use only this many grid blocks for a transport check")
    parser.add_argument("--sites-from", type=Path,
                        help="Reuse the exact sample and reference labels from an earlier run")
    parser.add_argument("--report-only", action="store_true",
                        help="Regenerate the figure and statistics from a completed sample")
    args = parser.parse_args()
    if args.output is None:
        args.output = Path("runs") / str(args.year)
    if min(args.block_km, args.sites_per_block, args.workers) < 1 or args.benchmark_blocks < 0:
        parser.error("Block size, sites per block, and workers must be positive.")
    if args.sites_from and (args.report_only or args.output.resolve() == args.sites_from.resolve()):
        parser.error("--sites-from requires a sampling run with a separate output directory.")
    if args.report_only:
        redraw(args.output)
    else:
        run(args)
