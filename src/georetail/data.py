"""Loading and cleaning the input files.

Two lessons from the version 1 audit are built in here:
1. Read country codes as text. By default pandas turns the code "NA" (Namibia)
   into a missing value, which silently dropped all Namibian cities.
2. Validate the store file. Notes typed after the coordinates
   ("72.8777  # Mumbai, India") shifted the columns and broke every match.
"""
import numpy as np
import pandas as pd

from . import config


def read_csv_text_safe(path, **kwargs):
    """Read a CSV where only truly empty cells count as missing ("NA" stays text)."""
    return pd.read_csv(path, keep_default_na=False, na_values=[""], **kwargs)


def load_cities(path=config.CITIES_RAW, min_population=config.MIN_POPULATION):
    """World cities from geonamescache: clean, filter small towns, add log population."""
    df = read_csv_text_safe(path)
    df = df.dropna(subset=["name", "countrycode", "latitude", "longitude"])
    df["population"] = pd.to_numeric(df["population"], errors="coerce").fillna(0).astype(int)
    df["latitude"] = df["latitude"].astype(float)
    df["longitude"] = df["longitude"].astype(float)
    df = df[df["population"] >= min_population].reset_index(drop=True)
    df["log_population"] = np.log1p(df["population"])
    return df


def add_iso3(cities):
    """Add the ISO3 country code (the World Bank uses ISO3, geonamescache uses ISO2)."""
    import geonamescache

    countries = pd.DataFrame(geonamescache.GeonamesCache().get_countries()).T
    iso2_to_iso3 = dict(zip(countries["iso"], countries["iso3"]))
    out = cities.copy()
    out["iso3"] = out["countrycode"].map(iso2_to_iso3)
    return out


def add_continent(cities):
    """Add a readable continent name (used by the app's region filter)."""
    import geonamescache

    gc = geonamescache.GeonamesCache()
    countries = pd.DataFrame(gc.get_countries()).T
    code_to_name = {code: info.get("name", "") for code, info in gc.get_continents().items()}
    iso2_to_continent = dict(zip(countries["iso"], countries["continentcode"].map(code_to_name)))
    out = cities.copy()
    out["continent"] = out["countrycode"].map(iso2_to_continent).fillna("Unknown")
    return out


def load_country_indicators(path=config.COUNTRY_INDICATORS, min_year=config.INDICATOR_MIN_YEAR):
    """World Bank indicators per country (written by scripts/fetch_world_bank.py).

    Text is trimmed (the API returns some region names with a trailing space), and
    internet and employment values older than min_year are treated as missing:
    "most recent non-empty" can otherwise return a 0% internet figure from 1990.
    """
    table = read_csv_text_safe(path)
    for col in table.columns:
        if table[col].dtype == object or pd.api.types.is_string_dtype(table[col]):
            table[col] = table[col].str.strip()
    for name in ("internet_users_pct", "employment_ratio_pct"):
        year_col = f"{name}_year"
        if name in table.columns and year_col in table.columns:
            old = table[year_col] < min_year
            table.loc[old, [name, year_col]] = np.nan
    return table


def load_stores(path=config.STORES):
    """Existing store locations. Fails loudly if the file is malformed."""
    stores = read_csv_text_safe(path)
    required = {"store_id", "latitude", "longitude", "city_name", "countrycode"}
    missing = required - set(stores.columns)
    if missing:
        raise ValueError(f"store file is missing columns: {sorted(missing)}")
    for col in ("latitude", "longitude"):
        numeric = pd.to_numeric(stores[col], errors="coerce")
        bad = stores.loc[numeric.isna(), "store_id"].tolist()
        if bad:
            raise ValueError(f"non-numeric {col} for store_id {bad}; check for notes typed into the row")
        stores[col] = numeric
    if not stores["latitude"].between(-90, 90).all() or not stores["longitude"].between(-180, 180).all():
        raise ValueError("store coordinates out of range")
    if stores["store_id"].duplicated().any():
        raise ValueError("duplicate store_id in store file")
    stores["city_name"] = stores["city_name"].str.strip()
    return stores
