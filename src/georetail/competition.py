"""Competition from existing stores, measured by distance instead of by city name.

Version 1 matched stores to cities by name. That fails for spelling
("Hyderābād"), for duplicate names (London is in both GB and CA) and, in our
case, for a malformed file. Distance on the globe has none of these problems.
"""
import numpy as np
from sklearn.neighbors import BallTree

from . import config


def _radians(df):
    return np.radians(df[["latitude", "longitude"]].to_numpy(dtype=float))


def match_stores_to_cities(stores, cities, max_km=config.STORE_MATCH_MAX_KM):
    """For each store: the nearest city, the distance to it, and whether it matched."""
    tree = BallTree(_radians(cities), metric="haversine")
    dist, idx = tree.query(_radians(stores), k=1)
    out = stores.copy()
    nearest = cities.iloc[idx[:, 0]].reset_index(drop=True)
    out["nearest_city"] = nearest["name"].to_numpy()
    out["nearest_countrycode"] = nearest["countrycode"].to_numpy()
    out["distance_km"] = (dist[:, 0] * config.EARTH_RADIUS_KM).round(1)
    out["matched"] = out["distance_km"] <= max_km
    out["country_agrees"] = out["nearest_countrycode"] == out["countrycode"]
    return out


def count_stores_in_catchment(cities, stores, radius_km=config.CATCHMENT_KM):
    """Number of existing stores within radius_km of each city."""
    tree = BallTree(_radians(stores), metric="haversine")
    counts = tree.query_radius(_radians(cities), r=radius_km / config.EARTH_RADIUS_KM, count_only=True)
    out = cities.copy()
    out["store_count"] = counts.astype(int)
    return out
