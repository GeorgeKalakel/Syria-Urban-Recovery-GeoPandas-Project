"""
Syria Urban Recovery Mapping
A reproducible GeoPandas / OSMnx project for building a spatial baseline
to support transparent, evidence-led reconstruction planning.

IMPORTANT:
- OpenStreetMap completeness varies across Syria.
- OSM facility counts are NOT verified damage data.
- The default output is a service-inventory baseline, not an authoritative
  reconstruction ranking.
- A priority screening score is only calculated when the user supplies
  both a validated damage table and population table.
"""

from pathlib import Path
import time
import warnings
import requests
import geopandas as gpd
import pandas as pd
import matplotlib.pyplot as plt
import osmnx as ox

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "outputs"
DATA.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)

COUNTRY = "SYR"
ADMIN_LEVEL = "ADM1"
TARGET_CRS = "EPSG:6933"  # equal-area projection for area-based comparisons

# OSM tags are deliberately limited to key public services.
SERVICE_TAGS = {
    "amenity": ["hospital", "clinic", "doctors", "school", "university"],
    "healthcare": ["hospital", "clinic", "doctor"],
    "emergency": ["ambulance_station"],
}


def download_governorates():
    """Load Syria governorate boundaries locally, with an online fallback."""

    import requests
    import io

    print("Loading Syria governorate boundaries...")

    # 1. Try local boundary files first
    local_candidates = [
        DATA / "syria_governorates.geojson",
        DATA / "syria_governorates.gpkg",
        DATA / "syria_governorates.shp",
    ]

    for local_file in local_candidates:
        if local_file.exists():
            print(f"Loading local boundaries: {local_file.name}")
            gdf = gpd.read_file(local_file)

            if gdf.crs is None:
                raise ValueError(
                    "The boundary file has no CRS information. "
                    "Please use a file with a defined coordinate system."
                )

            return gdf.to_crs("EPSG:4326")

    # 2. If no local file exists, try geoBoundaries
    print("No local boundary file found. Trying geoBoundaries...")

    api_url = "https://www.geoboundaries.org/api/current/gbOpen/SYR/ADM1/"

    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
        }

        response = requests.get(
            api_url,
            headers=headers,
            timeout=30
        )
        response.raise_for_status()

        metadata = response.json()
        geojson_url = metadata["gjDownloadURL"]

        file_response = requests.get(
            geojson_url,
            headers=headers,
            timeout=60
        )
        file_response.raise_for_status()

        gdf = gpd.read_file(io.BytesIO(file_response.content))

        if gdf.crs is None:
            gdf = gdf.set_crs("EPSG:4326")

        print("Governorate boundaries downloaded successfully.")
        return gdf.to_crs("EPSG:4326")

    except Exception as e:
        raise RuntimeError(
            "Could not download governorate boundaries.\n"
            "Please download the Syria ADM1 boundaries manually from:\n"
            "https://data.humdata.org/dataset/cod-ab-syr\n"
            "Place the extracted file in the data folder as "
            "'syria_governorates.geojson' or "
            "'syria_governorates.shp'.\n"
            f"Original error: {e}"
        )


def first_non_null(row, candidates):
    for col in candidates:
        if col in row.index and pd.notna(row[col]):
            return str(row[col])
    return "Unknown"


def fetch_osm_services(governorates: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """
    Query OSM service features governorate by governorate.
    This may take several minutes and can be interrupted by Overpass limits.
    Re-run after a failure; already downloaded governorate files are reused.
    """
    ox.settings.timeout = 180
    ox.settings.use_cache = True
    pieces = []
    for idx, row in governorates.iterrows():
        name = first_non_null(row, ["shapeName", "name", "NAME_1", "NAME"])
        safe_name = "".join(c if c.isalnum() else "_" for c in name)
        cache_file = DATA / f"osm_services_{safe_name}.gpkg"

        if cache_file.exists():
            try:
                cached = gpd.read_file(cache_file)
                if not cached.empty:
                    pieces.append(cached)
                    print(f"[cached] {name}: {len(cached)} features")
                    continue
            except Exception:
                pass

        polygon = row.geometry
        print(f"[OSM] Querying {name} ...")
        try:
            features = ox.features_from_polygon(polygon, SERVICE_TAGS)
            if features.empty:
                print(f"  No matching OSM features mapped for {name}.")
                time.sleep(2)
                continue
            features = features.reset_index()
            features["governorate"] = name
            features = features.set_geometry("geometry")
            features = features[features.geometry.notna()]
            features.to_file(cache_file, driver="GPKG")
            pieces.append(features)
            print(f"  Retrieved {len(features)} features.")
        except Exception as exc:
            warnings.warn(f"OSM query failed for {name}: {exc}")
        time.sleep(2)

    if not pieces:
        raise RuntimeError(
            "No OSM facilities were downloaded. Check internet/Overpass availability "
            "or use a local OSM extract."
        )
    all_features = gpd.GeoDataFrame(
        pd.concat(pieces, ignore_index=True), geometry="geometry", crs=pieces[0].crs
    )
    all_features = all_features.to_crs("EPSG:4326")
    all_features = all_features.drop_duplicates(
        subset=["osmid"] if "osmid" in all_features.columns else None
    )
    all_features.to_file(DATA / "syria_osm_services.gpkg", driver="GPKG")
    return all_features


def classify_service(row):
    amenity = str(row.get("amenity", "")).lower()
    healthcare = str(row.get("healthcare", "")).lower()
    emergency = str(row.get("emergency", "")).lower()
    if amenity in {"hospital"} or healthcare == "hospital":
        return "Hospital"
    if amenity in {"clinic", "doctors"} or healthcare in {"clinic", "doctor"}:
        return "Clinic / Doctor"
    if amenity in {"school", "university"}:
        return "Education"
    if emergency == "ambulance_station":
        return "Emergency"
    return "Other"


def aggregate_governorates(governorates, services):
    gov = governorates.copy()
    gov["governorate"] = gov.apply(
        lambda r: first_non_null(r, ["shapeName", "name", "NAME_1", "NAME"]), axis=1
    )
    gov_m = gov.to_crs(TARGET_CRS)
    gov_m["area_km2"] = gov_m.geometry.area / 1_000_000

    svc = services.copy()
    svc["service_type"] = svc.apply(classify_service, axis=1)
    svc_m = svc.to_crs(TARGET_CRS)

    counts = (
        svc_m.groupby("governorate")
        .agg(facilities_total=("service_type", "size"))
        .reset_index()
    )
    type_counts = (
        svc_m.pivot_table(
            index="governorate", columns="service_type",
            values=svc_m.index.name or svc_m.columns[0],
            aggfunc="count", fill_value=0
        )
        if False else None
    )
    type_table = pd.crosstab(
        svc_m["governorate"], svc_m["service_type"]).reset_index()
    gov_m = gov_m.merge(counts, on="governorate", how="left")
    gov_m = gov_m.merge(type_table, on="governorate", how="left")
    gov_m["facilities_total"] = gov_m["facilities_total"].fillna(0).astype(int)

    for col in ["Hospital", "Clinic / Doctor", "Education", "Emergency", "Other"]:
        if col not in gov_m:
            gov_m[col] = 0
        gov_m[col] = gov_m[col].fillna(0).astype(int)

    gov_m["facilities_per_1000_km2"] = (
        gov_m["facilities_total"] / gov_m["area_km2"].replace(0, pd.NA) * 1000
    )
    return gov_m.to_crs("EPSG:4326"), svc


def add_optional_priority_score(governorates):
    """
    Optional input files:
      data/population_by_governorate.csv: governorate,population
      data/verified_damage_by_governorate.csv:
          governorate,damaged_buildings,assessed_buildings

    Score = 60% normalized damage ratio + 40% normalized service gap.
    It is a screening index only, not an engineering safety assessment.
    """
    gdf = governorates.copy()
    pop_file = DATA / "population_by_governorate.csv"
    damage_file = DATA / "verified_damage_by_governorate.csv"

    if not (pop_file.exists() and damage_file.exists()):
        print(
            "\nNo priority score calculated: add BOTH optional population and "
            "verified damage tables. Current results remain a service-inventory baseline."
        )
        return gdf

    pop = pd.read_csv(pop_file)
    damage = pd.read_csv(damage_file)
    required_pop = {"governorate", "population"}
    required_damage = {"governorate",
                       "damaged_buildings", "assessed_buildings"}
    if not required_pop.issubset(pop.columns):
        raise ValueError(f"Population CSV must contain {required_pop}")
    if not required_damage.issubset(damage.columns):
        raise ValueError(f"Damage CSV must contain {required_damage}")

    gdf = gdf.merge(pop, on="governorate", how="left")
    gdf = gdf.merge(damage, on="governorate", how="left")
    gdf["facilities_per_100k"] = (
        gdf["facilities_total"] / gdf["population"] * 100000
    )
    gdf["damage_ratio"] = (
        gdf["damaged_buildings"] / gdf["assessed_buildings"].replace(0, pd.NA)
    )
    # Lower service availability means a larger service gap.
    service = gdf["facilities_per_100k"]
    service_norm = (service - service.min()) / (service.max() - service.min())
    damage_norm = (
        (gdf["damage_ratio"] - gdf["damage_ratio"].min())
        / (gdf["damage_ratio"].max() - gdf["damage_ratio"].min())
    )
    gdf["service_gap_norm"] = 1 - service_norm
    gdf["damage_norm"] = damage_norm
    gdf["priority_score"] = (
        0.60 * gdf["damage_norm"] + 0.40 * gdf["service_gap_norm"]
    ) * 100
    gdf["priority_interpretation"] = pd.cut(
        gdf["priority_score"], bins=[-1, 33, 66, 101],
        labels=["Lower screening priority",
                "Medium screening priority", "Higher screening priority"]
    )
    return gdf


def make_maps(governorates, services):
    fig, ax = plt.subplots(figsize=(10, 11))
    governorates.plot(
        column="facilities_per_1000_km2", cmap="YlOrRd",
        linewidth=0.5, edgecolor="white", legend=True,
        legend_kwds={"label": "Mapped OSM facilities per 1,000 km²"},
        ax=ax, missing_kwds={"color": "lightgrey", "label": "No data"}
    )
    ax.set_title(
        "Syria: mapped public-service facilities by governorate\n"
        "OpenStreetMap inventory — coverage is incomplete",
        fontsize=13
    )
    ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(OUT / "governorate_service_density.png",
                dpi=220, bbox_inches="tight")
    plt.close(fig)

    # A point map for presentation; this is an inventory, not a damage map.
    fig, ax = plt.subplots(figsize=(10, 11))
    governorates.boundary.plot(ax=ax, color="#555555", linewidth=0.6)
    services.plot(ax=ax, markersize=2, alpha=0.55, color="#b23a48")
    ax.set_title(
        "Mapped hospitals, clinics, schools and emergency services in Syria")
    ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(OUT / "mapped_services.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def main():
    print("1/5 Downloading governorate boundaries...")
    governorates = download_governorates()
    print("2/5 Downloading OpenStreetMap public-service features...")
    services = fetch_osm_services(governorates)
    print("3/5 Aggregating indicators with GeoPandas...")
    results, services = aggregate_governorates(governorates, services)
    print("4/5 Checking optional verified population/damage inputs...")
    results = add_optional_priority_score(results)
    print("5/5 Exporting maps and GIS layers...")
    results.to_file(OUT / "syria_recovery_indicators.gpkg",
                    layer="governorates", driver="GPKG")
    services.to_file(OUT / "syria_recovery_indicators.gpkg",
                     layer="mapped_services", driver="GPKG")
    results.drop(columns="geometry").to_csv(
        OUT / "governorate_indicators.csv", index=False)
    make_maps(results, services)
    print(f"\nCompleted. Outputs saved to: {OUT}")


if __name__ == "__main__":
    main()
