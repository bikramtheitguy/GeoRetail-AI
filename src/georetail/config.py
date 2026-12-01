"""Settings shared by the pipeline, the notebooks, the tests and the Streamlit app.

Every number that changes the results lives here, so it can be found, explained
and changed in one place.
"""
from pathlib import Path

# Folders (resolved from this file, so scripts work from any working directory)
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
REPORTS = ROOT / "reports"
VISUALS = ROOT / "visuals"

# Input files
CITIES_RAW = DATA / "world_cities_updated.csv"      # from geonamescache (notebook 01)
CITIES_ECON = DATA / "cities_with_econ.csv"         # cities + GDP per capita (notebook 02)
STORES = DATA / "store_locations.csv"               # sample stores of a hypothetical brand
COUNTRY_INDICATORS = DATA / "country_indicators.csv"  # optional: World Bank refresh

# Output files (same names as before, so the app and the Kaggle notebook keep working)
CITIES_FINAL = DATA / "cities_final_ranked.csv"

# Model settings
MIN_POPULATION = 5_000      # cities smaller than this are dropped (as in notebook 01)
CATCHMENT_KM = 50           # a store competes with every city within this distance
STORE_MATCH_MAX_KM = 25     # a store must sit within this distance of a known city
EARTH_RADIUS_KM = 6371.0088  # mean Earth radius used for haversine distances

# Map background. CARTO tiles ("cartodbpositron") need an API key since 2026 and
# otherwise show an "API key required" watermark; OpenStreetMap tiles need no key.
MAP_TILES = "OpenStreetMap"

# World Bank data quality rules
INDICATOR_MIN_YEAR = 2015   # internet and employment values older than this are treated as missing
GDP_STALE_YEARS = 5         # check C09 warns when a country's latest GDP is this many years behind
# Places the World Bank reports together: Jersey and Guernsey are in "Channel Islands" (CHI)
COUNTRY_ALIASES = {"JEY": "CHI", "GGY": "CHI"}
