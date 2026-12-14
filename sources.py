"""Public data access for the first landscape-color run."""

import json
import math
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from urllib.parse import urlencode
from urllib.request import urlopen

import numpy as np
import rasterio
from pyproj import Transformer

BOUNDARY_URL = (
    "https://gisco-services.ec.europa.eu/distribution/v2/countries/"
    "distribution/EL-region-01m-4326-2024.geojson"
)
STAC = "https://earth-search.aws.element84.com/v1"
COLLECTION = "sentinel-2-c1-l2a"
RGB = ("red", "green", "blue")
WORLD_COVER = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map"
LAND_COVER = {
    10: "Tree cover", 20: "Shrubland", 30: "Grassland", 40: "Cropland",
    50: "Built-up", 60: "Bare or sparse", 70: "Snow and ice",
    80: "Permanent water", 90: "Herbaceous wetland", 95: "Mangroves",
    100: "Moss and lichen",
}


def get_json(url):
    with urlopen(url, timeout=60) as response:
        return json.load(response)


def bins(start, end, count):
    days = (end - start).days + 1
    return [(start + timedelta(days=days * i // count),
             start + timedelta(days=days * (i + 1) // count - 1))
            for i in range(count)]


def search_catalog(bounds, start, end):
    query = urlencode({
        "collections": COLLECTION,
        "bbox": ",".join(f"{n:.6f}" for n in bounds),
        "datetime": f"{start}T00:00:00Z/{end}T23:59:59Z",
        "limit": 200,
        "query": json.dumps({"eo:cloud_cover": {"lt": 70}}),
    })
    next_url = f"{STAC}/search?{query}"
    while next_url:
        page = get_json(next_url)
        for item in page["features"]:
            props = item["properties"]
            assets = {key: item["assets"][key] for key in (*RGB, "scl")}
            yield {
                "id": item["id"],
                "geometry": item["geometry"],
                "datetime": props["datetime"],
                "tile": props["grid:code"],
                "cloud_pct": props["eo:cloud_cover"],
                "baseline": props["s2:processing_baseline"],
                "assets": assets,
            }
        next_url = next(
            (link["href"] for link in page["links"] if link["rel"] == "next"), None
        )


def season_catalog(bounds, year, workers):
    seasons = {
        "spring": (date(year, 4, 1), date(year, 5, 31)),
        "summer": (date(year, 7, 1), date(year, 8, 31)),
    }
    jobs = [(season, i, start, end)
            for season, (first, last) in seasons.items()
            for i, (start, end) in enumerate(bins(first, last, 4))]

    def fetch(job):
        season, i, start, end = job
        return {"season": season, "bin": i, "start": str(start), "end": str(end),
                "items": list(search_catalog(bounds, start, end))}

    with ThreadPoolExecutor(max_workers=min(workers, len(jobs))) as pool:
        return list(pool.map(fetch, jobs))


def sample_raster(dataset, coordinates):
    if dataset.crs.to_epsg() != 4326:
        transformer = Transformer.from_crs(4326, dataset.crs, always_xy=True)
        lon, lat = zip(*coordinates)
        x, y = transformer.transform(lon, lat)
        coordinates = list(zip(x, y))
    return [int(value[0]) for value in dataset.sample(coordinates)]


def worldcover_tile(lon, lat):
    x, y = math.floor(lon / 3) * 3, math.floor(lat / 3) * 3
    return f"N{y:02d}E{x:03d}"  # The study frame is north/east of the prime meridian.


def worldcover_labels(sites, workers):
    by_tile = defaultdict(list)
    for site in sites:
        by_tile[worldcover_tile(site["lon"], site["lat"])].append(site)
    def label_tile(job):
        tile, members = job
        url = f"{WORLD_COVER}/ESA_WorldCover_10m_2021_v200_{tile}_Map.tif"
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY=2,
                          GDAL_HTTP_TIMEOUT=25, GDAL_HTTP_CONNECTTIMEOUT=10):
            with rasterio.open(url) as dataset:
                codes = sample_raster(dataset, [(s["lon"], s["lat"]) for s in members])
        for site, code in zip(members, codes):
            site["worldcover_code"] = code
            site["land_cover"] = LAND_COVER.get(code, "Unclassified")
        return tile

    with ThreadPoolExecutor(max_workers=min(workers, len(by_tile))) as pool:
        return list(pool.map(label_tile, sorted(by_tile.items())))


def decode_rgb(values, metadata):
    triplet = []
    for value, band in zip(values, metadata):
        if value == band["nodata"]:
            return None
        triplet.append(round(value * band["scale"] + band["offset"], 6))
    return triplet


def observe(item, sites):
    coordinates = [(site["lon"], site["lat"]) for site in sites]
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY=2,
                      GDAL_HTTP_TIMEOUT=25, GDAL_HTTP_CONNECTTIMEOUT=10):
        with rasterio.open(item["assets"]["scl"]["href"]) as dataset:
            classes = sample_raster(dataset, coordinates)
        valid = [i for i, code in enumerate(classes) if code in (4, 5)]
        output = [{"site_id": site["site_id"], "scene_id": item["id"], "scl": scl,
                   "red": None, "green": None, "blue": None}
                  for site, scl in zip(sites, classes)]
        if valid:
            channels, metadata = [], []
            for band in RGB:
                asset = item["assets"][band]
                with rasterio.open(asset["href"]) as dataset:
                    channels.append(sample_raster(dataset, [coordinates[i] for i in valid]))
                metadata.append(asset["raster:bands"][0])
            for i, values in zip(valid, zip(*channels)):
                decoded = decode_rgb(values, metadata)
                if decoded is not None:
                    output[i].update(zip(RGB, decoded))
    return output


def representative(observations):
    """Return a real observation nearest the component-wise seasonal center.

    Observations must be in chronological order. Distances within floating-point
    rounding count as ties and resolve to the earliest observation. Two dates are
    always tied because both lie equally far from their midpoint.
    """
    if not observations:
        return None
    array = np.array([[row[band] for band in RGB] for row in observations])
    center = np.median(array, axis=0)
    distance = np.sum((array - center) ** 2, axis=1)
    tied = np.isclose(distance, distance.min(), rtol=1e-9, atol=1e-15)
    return observations[int(np.flatnonzero(tied)[0])]
