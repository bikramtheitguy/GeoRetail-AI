"""Tests for the GeoRetail pipeline. Run from the project folder:  python -m pytest -q

Several tests reproduce the exact bugs found in the version 1 audit, so they
can never come back unnoticed.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from georetail import checks, competition, config, data, scoring, segments, world_bank  # noqa: E402


def _cities(rows):
    df = pd.DataFrame(rows, columns=["name", "countrycode", "latitude", "longitude", "population"])
    df["log_population"] = np.log1p(df["population"])
    return df


# ---- Bugs found in the version 1 audit -------------------------------------

def test_v1_store_file_with_notes_is_rejected(tmp_path):
    bad = tmp_path / "stores.csv"
    bad.write_text("store_id,latitude,longitude,city_name,countrycode\n"
                   "1,19.0760,72.8777       # Mumbai, India,IN\n", encoding="utf-8")
    with pytest.raises(ValueError):
        data.load_stores(bad)


def test_namibia_country_code_is_kept_as_text(tmp_path):
    f = tmp_path / "cities.csv"
    f.write_text("name,countrycode,latitude,longitude,population\n"
                 "Windhoek,NA,-22.56,17.08,268132\n", encoding="utf-8")
    cities = data.load_cities(f)
    assert cities.loc[0, "countrycode"] == "NA"


def test_small_towns_are_filtered(tmp_path):
    f = tmp_path / "cities.csv"
    f.write_text("name,countrycode,latitude,longitude,population\n"
                 "Big,IN,10,10,50000\nTiny,IN,11,11,0\n", encoding="utf-8")
    assert data.load_cities(f)["name"].tolist() == ["Big"]


def test_store_matches_by_distance_not_spelling():
    cities = _cities([["Hyderābād", "IN", 17.38405, 78.45636, 6809970],
                      ["Hyderabad", "PK", 25.39689, 68.37718, 1386330]])
    stores = pd.DataFrame({"store_id": [6], "latitude": [17.3850], "longitude": [78.4867],
                           "city_name": ["Hyderabad"], "countrycode": ["IN"]})
    match = competition.match_stores_to_cities(stores, cities)
    assert match.loc[0, "nearest_city"] == "Hyderābād"
    assert match.loc[0, "matched"] and match.loc[0, "country_agrees"]


# ---- Competition and scoring ------------------------------------------------

def test_catchment_counts_stores_within_radius():
    cities = _cities([["A", "XX", 0.0, 0.0, 100000],     # store 0 km away
                      ["B", "XX", 0.0, 0.40, 100000],    # about 44 km away: inside 50 km
                      ["C", "XX", 0.0, 1.00, 100000]])   # about 111 km away: outside
    stores = pd.DataFrame({"store_id": [1], "latitude": [0.0], "longitude": [0.0]})
    counted = competition.count_stores_in_catchment(cities, stores, radius_km=50)
    assert counted["store_count"].tolist() == [1, 1, 0]


def test_score_formula_matches_version_1():
    cities = _cities([["Rich", "XX", 0, 0, 1000000], ["Poor", "YY", 5, 5, 1000000]])
    cities["gdp_per_capita"] = [50000.0, 5000.0]
    cities["store_count"] = [1, 0]
    scored = scoring.add_expansion_score(scoring.add_econ_viability(cities))
    rich = scored.set_index("name").loc["Rich"]
    poor = scored.set_index("name").loc["Poor"]
    assert rich["econ_viability"] == pytest.approx(1.0)
    assert rich["expansion_score"] == pytest.approx(0.0)          # has a store: full competition
    assert poor["expansion_score"] == pytest.approx(0.1)          # 1.0 * 0.1 * (1 - 0)
    assert scored.loc[0, "name"] == "Poor"                        # ranked first


def test_missing_gdp_is_flagged_not_hidden():
    cities = _cities([["A", "AA", 0, 0, 10000], ["B", "BB", 1, 1, 10000]])
    cities["iso3"] = ["AAA", "BBB"]
    indicators = pd.DataFrame({"iso3": ["AAA", "CCC", "DDD"], "gdp_per_capita": [1000.0, 3000.0, 5000.0]})
    out = scoring.add_country_indicators(cities, indicators)
    assert out["gdp_imputed"].tolist() == [False, True]
    assert out.loc[1, "gdp_per_capita"] == 3000.0                  # median across countries


def test_check_c03_fails_when_no_store_is_counted():
    cities = _cities([["A", "XX", 0, 0, 10000]])
    cities = cities.assign(iso3="XXX", gdp_imputed=False, store_count=0,
                           econ_viability=0.5, expansion_score=0.5)
    matches = pd.DataFrame({"store_id": [1], "matched": [True], "country_agrees": [True]})
    result = checks.run_checks(cities, matches).set_index("check_id")
    assert not result.loc["C03", "passed"]
    assert "C03" in checks.errors(checks.run_checks(cities, matches))["check_id"].tolist()


def test_indicator_file_is_trimmed_and_stale_values_dropped(tmp_path):
    f = tmp_path / "ind.csv"
    f.write_text("iso3,wb_region,gdp_per_capita,gdp_per_capita_year,internet_users_pct,internet_users_pct_year\n"
                 "ASM,East Asia & Pacific ,18017.4,2022,0.0,1990\n"
                 "IND,South Asia,2702.5,2025,70.0,2025\n", encoding="utf-8")
    ind = data.load_country_indicators(f).set_index("iso3")
    assert ind.loc["ASM", "wb_region"] == "East Asia & Pacific"     # trailing space removed
    assert pd.isna(ind.loc["ASM", "internet_users_pct"])            # 0% from 1990 is not a current value
    assert ind.loc["IND", "internet_users_pct"] == 70.0


def test_jersey_uses_channel_islands_figures():
    cities = _cities([["Saint Helier", "JE", 49.18, -2.10, 28000]])
    cities["iso3"] = ["JEY"]
    indicators = pd.DataFrame({"iso3": ["CHI", "IND"], "gdp_per_capita": [74585.5, 2702.5]})
    out = scoring.add_country_indicators(cities, indicators)
    assert out.loc[0, "gdp_per_capita"] == 74585.5 and not out.loc[0, "gdp_imputed"]


# ---- Machine learning: metro regions ----------------------------------------

def test_hdbscan_groups_nearby_cities_and_keeps_isolated_ones_apart():
    rng = np.random.default_rng(0)
    metro_a = [[f"A{i}", "XX", 10 + rng.normal(0, 0.05), 10 + rng.normal(0, 0.05), 50000 + i]
               for i in range(6)]
    metro_b = [[f"B{i}", "ZZ", 30 + rng.normal(0, 0.05), 40 + rng.normal(0, 0.05), 60000 + i]
                for i in range(6)]
    far = [["Far", "YY", -40.0, 120.0, 20000]]
    out = segments.add_segments(_cities(metro_a + metro_b + far))
    assert out.loc[out["name"].str.startswith("A"), "region_id"].nunique() == 1
    assert out.loc[out["name"].str.startswith("B"), "region_id"].nunique() == 1
    assert out.loc[out["name"] == "A0", "region_id"].iloc[0] != out.loc[out["name"] == "B0", "region_id"].iloc[0]
    assert out.loc[out["name"] == "Far", "region_size"].iloc[0] == 1
    assert out.loc[out["name"] == "A0", "region_name"].iloc[0] == "A5 (XX)"   # largest city names the region


# ---- World Bank download (no internet needed: fake responses) ---------------

class _FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self._payload


class _FakeSession:
    def get(self, url, params=None, timeout=None):
        meta = {"page": 1, "pages": 1, "lastupdated": "2026-07-01"}
        if url.endswith("/country"):
            return _FakeResponse([meta, [
                {"id": "IND", "name": "India", "region": {"value": "South Asia"},
                 "incomeLevel": {"value": "Lower middle income"}},
                {"id": "WLD", "name": "World", "region": {"value": "Aggregates"},
                 "incomeLevel": {"value": "Aggregates"}},
            ]])
        return _FakeResponse([meta, [
            {"countryiso3code": "IND", "date": "2024", "value": 2500.5},
            {"countryiso3code": "WLD", "date": "2024", "value": 13000.0},
        ]])


def test_world_bank_parser_drops_aggregates_and_keeps_years():
    table = world_bank.fetch_country_indicators(session=_FakeSession())
    assert table["iso3"].tolist() == ["IND"]
    assert table.loc[0, "gdp_per_capita"] == 2500.5
    assert table.loc[0, "gdp_per_capita_year"] == 2024
    assert table.loc[0, "gdp_per_capita_source_updated"] == "2026-07-01"


# ---- The real project files -------------------------------------------------

def test_project_store_file_is_valid():
    stores = data.load_stores(config.STORES)
    assert len(stores) == 15
    sao_paulo = stores.set_index("city_name").loc["São Paulo"]
    assert sao_paulo["latitude"] < 0 and sao_paulo["longitude"] < 0   # southern and western hemispheres
