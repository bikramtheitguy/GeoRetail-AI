"""Economic viability, competitive intensity and the expansion score.

The formulas are the same as in version 1:
    econ_viability  = (log_population / max) * (gdp_per_capita / max)
    comp_intensity  = store_count / max(store_count)
    expansion_score = econ_viability * (1 - comp_intensity)
What changed is the inputs: competition now actually counts stores, and any
filled-in (imputed) GDP value is flagged instead of hidden.
"""
import pandas as pd

from . import config


def add_country_indicators(cities, indicators):
    """Join World Bank indicators by ISO3 and flag countries with no GDP value."""
    keep = [c for c in indicators.columns if c != "country"]
    out = cities.assign(wb_iso3=cities["iso3"].replace(config.COUNTRY_ALIASES))
    out = out.merge(indicators[keep].rename(columns={"iso3": "wb_iso3"}), on="wb_iso3", how="left")
    # Fill missing GDP with the median across countries (not across cities, which
    # would let large countries dominate), and say so in a flag column.
    country_median = indicators["gdp_per_capita"].median()
    out["gdp_imputed"] = out["gdp_per_capita"].isna()
    out["gdp_per_capita"] = out["gdp_per_capita"].fillna(country_median)
    for col in ("income_level", "wb_region"):
        if col in out.columns:
            out[col] = out[col].fillna("Not in World Bank list")
    return out


def add_econ_viability(cities):
    out = cities.copy()
    lp_norm = out["log_population"] / out["log_population"].max()
    gdp_norm = out["gdp_per_capita"] / out["gdp_per_capita"].max()
    out["econ_viability"] = lp_norm * gdp_norm
    return out


def add_expansion_score(cities):
    out = cities.copy()
    max_count = out["store_count"].max()
    out["comp_intensity"] = out["store_count"] / max_count if max_count > 0 else 0.0
    out["expansion_score"] = out["econ_viability"] * (1 - out["comp_intensity"])
    out["rank"] = out["expansion_score"].rank(ascending=False, method="first").astype(int)
    return out.sort_values("rank").reset_index(drop=True)


def top_n(cities, n=10, min_population=0):
    """Top n cities by expansion score, optionally only cities above a population."""
    pool = cities[cities["population"] >= min_population]
    return pool.nlargest(n, "expansion_score")
