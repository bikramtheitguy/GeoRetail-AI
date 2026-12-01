"""Machine learning step: group nearby cities into metro regions with HDBSCAN.

Why: city lists split one market into several rows. Monaco and Monte-Carlo, or
Dublin and South Dublin, appear as separate "top cities" although a retailer
would treat each pair as one market. HDBSCAN (density-based clustering) finds
groups of cities that sit close together, without being told how many groups
to make, and leaves isolated towns on their own.

Distances use the haversine metric, so they are true distances on the globe.
A guard rule keeps regions compact: a city more than MAX_REGION_RADIUS_KM from
its region's largest city is split off into a region of its own.
"""
import numpy as np
import pandas as pd
from sklearn.cluster import HDBSCAN

from . import config

MIN_CLUSTER_SIZE = 3        # at least 3 cities to form a metro region
MIN_SAMPLES = 2             # how conservative the density estimate is
MAX_REGION_RADIUS_KM = config.CATCHMENT_KM   # guard rule: a region is no wider than one store catchment


def _haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * config.EARTH_RADIUS_KM * np.arcsin(np.sqrt(a))


def _main_city(cities):
    """Row of the largest city in each region (ties: first in file order)."""
    idx = cities.groupby("region_id")["population"].idxmax()
    return cities.loc[idx.to_numpy()].set_index("region_id")


def add_segments(cities):
    """Add region_id, region_name, region_size and distance to the region's main city."""
    out = cities.copy()
    coords = np.radians(out[["latitude", "longitude"]].to_numpy(dtype=float))
    model = HDBSCAN(min_cluster_size=MIN_CLUSTER_SIZE, min_samples=MIN_SAMPLES,
                    metric="haversine", cluster_selection_method="leaf", copy=True)
    labels = model.fit_predict(coords)

    # Isolated towns (label -1) become one-city regions.
    noise = np.where(labels == -1)[0]
    labels[noise] = np.arange(labels.max() + 1, labels.max() + 1 + len(noise))
    out["region_id"] = labels

    # Guard rule: split off cities too far from their region's largest city.
    main = _main_city(out)
    dist = _haversine_km(out["latitude"].to_numpy(), out["longitude"].to_numpy(),
                         main.loc[out["region_id"], "latitude"].to_numpy(),
                         main.loc[out["region_id"], "longitude"].to_numpy())
    too_far = np.where(dist > MAX_REGION_RADIUS_KM)[0]
    start = out["region_id"].max() + 1
    out.loc[out.index[too_far], "region_id"] = np.arange(start, start + len(too_far))

    # Number regions 1..n by total population (1 = most populous), then name them.
    region_pop = out.groupby("region_id")["population"].sum().sort_values(ascending=False, kind="mergesort")
    out["region_id"] = out["region_id"].map({rid: i + 1 for i, rid in enumerate(region_pop.index)})
    main = _main_city(out)
    out["region_name"] = (main.loc[out["region_id"], "name"] + " (" +
                          main.loc[out["region_id"], "countrycode"] + ")").to_numpy()
    out["region_size"] = out.groupby("region_id")["name"].transform("size")
    out["km_to_region_centre"] = _haversine_km(
        out["latitude"].to_numpy(), out["longitude"].to_numpy(),
        main.loc[out["region_id"], "latitude"].to_numpy(),
        main.loc[out["region_id"], "longitude"].to_numpy()).round(1)
    return out


def region_table(cities):
    """One row per metro region, scored with the same formula as cities."""
    main = _main_city(cities)
    g = cities.assign(gdp_x_pop=cities["gdp_per_capita"] * cities["population"]).groupby("region_id")
    regions = pd.DataFrame({
        "region_name": main["region_name"],
        "countrycode": main["countrycode"],
        "continent": main["continent"] if "continent" in main else "Unknown",
        "income_level": main["income_level"] if "income_level" in main else "Unknown",
        "cities": g.size(),
        "population": g["population"].sum(),
        "gdp_per_capita": g["gdp_x_pop"].sum() / g["population"].sum().clip(lower=1),
        "store_count": g["store_count"].max(),
        "latitude": main["latitude"],
        "longitude": main["longitude"],
        "member_cities": g["name"].apply(lambda s: ", ".join(s.head(8))),
    }).reset_index()
    log_pop = np.log1p(regions["population"])
    regions["econ_viability"] = (log_pop / log_pop.max()) * (regions["gdp_per_capita"] / regions["gdp_per_capita"].max())
    max_count = regions["store_count"].max()
    regions["comp_intensity"] = regions["store_count"] / max_count if max_count > 0 else 0.0
    regions["expansion_score"] = regions["econ_viability"] * (1 - regions["comp_intensity"])
    return regions.sort_values("expansion_score", ascending=False).reset_index(drop=True)
