"""Data checks that run on every build.

Each check returns one row: what was checked, how serious a failure is, whether
it passed, and the evidence. A failed "Error" stops the pipeline, so a silent
bug like version 1's (no store matched any city) can't reach the dashboard again.
"""
import pandas as pd

ERROR, WARNING = "Error", "Warning"


def _row(check_id, description, severity, passed, detail):
    return {"check_id": check_id, "check": description, "severity": severity,
            "passed": bool(passed), "detail": detail}


def run_checks(cities, store_matches):
    rows = []

    unmatched = store_matches.loc[~store_matches["matched"], "store_id"].tolist()
    rows.append(_row("C01", "Every store lies within 25 km of a known city", ERROR,
                     not unmatched, f"unmatched store_id: {unmatched}" if unmatched
                     else f"{len(store_matches)} of {len(store_matches)} stores matched"))

    wrong_country = store_matches.loc[~store_matches["country_agrees"], "store_id"].tolist()
    rows.append(_row("C02", "Each store's nearest city is in the country stated for it", WARNING,
                     not wrong_country, f"store_id: {wrong_country}" if wrong_country
                     else "all stores agree"))

    cities_with_stores = int((cities["store_count"] > 0).sum())
    rows.append(_row("C03", "At least one city has a store nearby (competition is switched on)", ERROR,
                     cities_with_stores > 0, f"{cities_with_stores} cities have at least one store within the catchment"))

    missing_country = int(cities["countrycode"].isna().sum())
    rows.append(_row("C04", "Every city has a country code (Namibia's 'NA' is read as text)", ERROR,
                     missing_country == 0, f"{missing_country} cities without a country code"))

    no_iso3 = int(cities["iso3"].isna().sum())
    rows.append(_row("C05", "Every city maps to an ISO3 country code", WARNING,
                     no_iso3 == 0, f"{no_iso3} cities without ISO3"))

    imputed = cities.loc[cities["gdp_imputed"]]
    imputed_countries = sorted(imputed["countrycode"].unique().tolist())
    rows.append(_row("C06", "GDP per capita comes from the World Bank, not a filled-in median", WARNING,
                     imputed.empty, f"{len(imputed)} cities in {len(imputed_countries)} countries use the median: "
                     f"{', '.join(imputed_countries)}" if not imputed.empty else "no GDP values filled in"))

    if "gdp_per_capita_year" in cities.columns and cities["gdp_per_capita_year"].notna().any():
        from . import config
        latest = int(cities["gdp_per_capita_year"].max())
        stale = (cities.loc[cities["gdp_per_capita_year"] < latest - config.GDP_STALE_YEARS,
                            ["countrycode", "gdp_per_capita_year"]]
                 .drop_duplicates().sort_values("gdp_per_capita_year"))
        listed = ", ".join(f"{r.countrycode} {int(r.gdp_per_capita_year)}" for r in stale.itertuples())
        rows.append(_row("C09", f"Latest GDP value is no more than {config.GDP_STALE_YEARS} years old", WARNING,
                         stale.empty, f"{len(stale)} countries use older GDP: {listed}" if listed
                         else f"all GDP values from {latest - config.GDP_STALE_YEARS} or later"))

    in_range = cities["expansion_score"].between(0, 1).all() and cities["econ_viability"].between(0, 1).all()
    rows.append(_row("C07", "Scores lie between 0 and 1", ERROR, in_range,
                     f"expansion_score {cities['expansion_score'].min():.4f} to {cities['expansion_score'].max():.4f}"))

    dupes = int(cities.duplicated(subset=["name", "countrycode", "latitude", "longitude"]).sum())
    rows.append(_row("C08", "No duplicate city rows", WARNING, dupes == 0, f"{dupes} duplicates"))

    return pd.DataFrame(rows).sort_values("check_id").reset_index(drop=True)


def errors(checks):
    """Checks of severity Error that failed."""
    return checks[(checks["severity"] == ERROR) & (~checks["passed"])]
