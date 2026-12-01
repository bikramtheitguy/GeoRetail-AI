"""Download country indicators from the World Bank Indicators API (v2, no key needed).

For each indicator we ask for the most recent non-empty value (mrnev=1), so a
country whose latest year is blank still gets its last known value, and the
year of that value is kept next to it.
"""
import time
from datetime import date

import pandas as pd

API = "https://api.worldbank.org/v2"

INDICATORS = {
    "gdp_per_capita": "NY.GDP.PCAP.CD",        # GDP per capita (current US$)
    "internet_users_pct": "IT.NET.USER.ZS",    # Individuals using the Internet (% of population)
    "employment_ratio_pct": "SL.EMP.TOTL.SP.ZS",  # Employment to population ratio, 15+ (%), modelled ILO estimate
}


def _get(session, url, params, retries=3):
    """GET a World Bank endpoint and return (metadata, rows); retry on network errors."""
    last_error = None
    for attempt in range(1, retries + 1):
        try:
            response = session.get(url, params=params, timeout=60)
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, list) or len(payload) < 2 or payload[1] is None:
                raise ValueError(f"unexpected World Bank response: {str(payload)[:300]}")
            meta, rows = payload[0], payload[1]
            if int(meta.get("pages", 1)) > 1:
                raise ValueError("response has more than one page; raise per_page")
            return meta, rows
        except Exception as error:  # network error, bad JSON or unexpected shape
            last_error = error
            time.sleep(2 * attempt)
    raise RuntimeError(f"World Bank request failed after {retries} tries: {url}") from last_error


def fetch_economies(session):
    """Countries and territories (aggregates such as 'World' or 'South Asia' removed)."""
    _, rows = _get(session, f"{API}/country", {"format": "json", "per_page": 1000})
    return pd.DataFrame(
        [
            {
                "iso3": r["id"],
                "country": r["name"],
                "wb_region": r["region"]["value"].strip(),
                "income_level": r["incomeLevel"]["value"].strip(),
            }
            for r in rows
            if r["region"]["value"] != "Aggregates"
        ]
    )


def fetch_indicator(session, code):
    """Most recent non-empty value of one indicator for every economy."""
    meta, rows = _get(
        session,
        f"{API}/country/all/indicator/{code}",
        {"format": "json", "mrnev": 1, "per_page": 20000},
    )
    values = pd.DataFrame(
        [
            {"iso3": r["countryiso3code"], "value": r["value"], "year": int(r["date"])}
            for r in rows
            if r.get("countryiso3code") and r.get("value") is not None
        ]
    )
    return values, meta.get("lastupdated", "")


def fetch_country_indicators(session=None):
    """One row per economy with each indicator, its year and the source update date."""
    import requests

    session = session or requests.Session()
    table = fetch_economies(session)
    for name, code in INDICATORS.items():
        values, updated = fetch_indicator(session, code)
        values = values.rename(columns={"value": name, "year": f"{name}_year"})
        table = table.merge(values, on="iso3", how="left")
        table[f"{name}_source_updated"] = updated
    table["retrieved_on"] = date.today().isoformat()
    return table
