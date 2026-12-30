"""
One-off helper: shrink the county's map outlines for the web.

The files from Westchester County GIS are 3 to 6 MB each. This keeps shared
borders matched while dropping detail too small to see on screen, and writes

    data/raw/map/school_districts.geojson   for the dashboard (build.py)
    data/raw/map/original_towns.geojson     for the archived original (archive/2026-01/saved-copy/how-it-was-made)

Needs geopandas and shapely 2.1 or newer. The other scripts do not need either.

    python pipeline/make_map.py
"""
from pathlib import Path

import geopandas as gpd
import shapely

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "archive/2026-01/data_cleanup/data_add_location/School_Districts.geojson"
TARGET = ROOT / "data/raw/map/school_districts.geojson"
TOLERANCE_FEET = 150          # points closer than this to a straight line are dropped

districts = gpd.read_file(SOURCE).to_crs(2260)        # New York East state plane, in feet
before = districts.area
districts["geometry"] = shapely.coverage_simplify(districts.geometry.values, TOLERANCE_FEET)
change = ((districts.area - before).abs() / before * 100).max()
out = districts.to_crs(4326)[["DISTNAME", "geometry"]].rename(columns={"DISTNAME": "map_name"})
TARGET.parent.mkdir(parents=True, exist_ok=True)
out.to_file(TARGET, driver="GeoJSON", COORDINATE_PRECISION=5)
print(f"{len(out)} districts, {TARGET.stat().st_size / 1000:.0f} KB, largest area change {change:.2f}%")

# the town outlines the January 2026 version used
towns = gpd.read_file(ROOT / "archive/2026-01/dash/data/Municipal_Boundaries_.geojson").to_crs(2260)
towns["geometry"] = shapely.coverage_simplify(towns.geometry.values, 60)
town_file = TARGET.parent / "original_towns.geojson"
towns.to_crs(4326)[["OBJECTID", "NAME", "geometry"]].to_file(town_file, driver="GeoJSON", COORDINATE_PRECISION=5)
print(f"{len(towns)} towns, {town_file.stat().st_size / 1000:.0f} KB")
