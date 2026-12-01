"""Write the outputs a reviewer reads: summary report, check results, map and chart."""
from datetime import datetime, timezone

import pandas as pd

from . import config, scoring

TOP_COLS = ["rank", "name", "countrycode", "population", "gdp_per_capita",
            "store_count", "econ_viability", "comp_intensity", "expansion_score"]


def _md_table(df, floats=4):
    """Small Markdown table without extra dependencies."""
    shown = df.copy()
    for col in shown.columns:
        if pd.api.types.is_float_dtype(shown[col]):
            places = 1 if col.endswith("_km") else floats
            shown[col] = shown[col].map(lambda v, p=places: f"{v:,.{p}f}" if abs(v) < 1000 else f"{v:,.0f}")
        elif pd.api.types.is_integer_dtype(shown[col]):
            shown[col] = shown[col].map(lambda v: f"{v:,}")
    header = "| " + " | ".join(shown.columns) + " |"
    rule = "|" + "|".join("---" for _ in shown.columns) + "|"
    rows = ["| " + " | ".join(str(v) for v in row) + " |" for row in shown.to_numpy()]
    return "\n".join([header, rule, *rows])


def write_summary(cities, store_matches, checks, regions, path=None):
    path = path or config.REPORTS / "summary.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    gdp_years = cities.get("gdp_per_capita_year")
    year_note = ""
    if gdp_years is not None and gdp_years.notna().any():
        year_note = f" GDP years used: {int(gdp_years.min())}–{int(gdp_years.max())}."
    lines = [
        "# GeoRetail AI: run summary",
        "",
        f"Generated {stamp} by `scripts/run_pipeline.py`. Do not edit by hand.",
        "",
        "## Settings",
        "",
        f"- Cities with population of at least {config.MIN_POPULATION:,}: {len(cities):,}",
        f"- Store catchment radius: {config.CATCHMENT_KM} km; stores must sit within "
        f"{config.STORE_MATCH_MAX_KM} km of a known city",
        f"- Stores in file: {len(store_matches)} (sample locations for a hypothetical brand)",
        f"- Metro regions found: {cities['region_id'].nunique():,}"
        f" ({int((regions['cities'] > 1).sum()):,} with more than one city).{year_note}",
        "",
        "## Data checks",
        "",
        _md_table(checks.assign(passed=checks["passed"].map({True: "Pass", False: "FAIL"}))),
        "",
        "## Store matching",
        "",
        _md_table(store_matches[["store_id", "city_name", "countrycode", "nearest_city",
                                 "nearest_countrycode", "distance_km", "matched"]]),
        "",
        "## Top 10 cities",
        "",
        _md_table(scoring.top_n(cities, 10)[TOP_COLS]),
        "",
        "## Top 10 cities with at least 1 million people",
        "",
        _md_table(scoring.top_n(cities, 10, min_population=1_000_000)[TOP_COLS]),
        "",
        "## Top 10 metro regions",
        "",
        _md_table(regions.head(10)[["region_name", "cities", "population", "store_count",
                                    "expansion_score", "member_cities"]]),
        "",
        "## Known limits",
        "",
        "- GDP per capita is a country figure, so every city in a rich small country scores high.",
        "- The 15 stores are a sample; with one store per catchment, competition is either 0 or 1.",
        "- Cities marked `gdp_imputed` use the median GDP of all countries.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def write_geojson(cities, path=None, n=100):
    """Top cities as GeoJSON, for GIS tools such as QGIS."""
    import geopandas as gpd

    path = path or config.REPORTS / "top_cities.geojson"
    top = scoring.top_n(cities, n)[TOP_COLS + ["region_name", "latitude", "longitude"]]
    gdf = gpd.GeoDataFrame(top, geometry=gpd.points_from_xy(top["longitude"], top["latitude"]), crs="EPSG:4326")
    gdf.to_file(path, driver="GeoJSON")
    return path


def write_bar_chart(cities, path=None):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    path = path or config.VISUALS / "expansion_score_bar.png"
    top10 = scoring.top_n(cities, 10)
    labels = top10["name"] + " (" + top10["countrycode"] + ")"
    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.bar(labels, top10["expansion_score"] * 100, color="#2b6cb0")
    ax.set_ylabel("Expansion score (%)")
    ax.set_title("Top 10 cities by expansion score")
    ax.bar_label(bars, fmt="%.1f", fontsize=8)
    plt.xticks(rotation=45, ha="right")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def write_map(cities, stores, path=None):
    import folium

    path = path or config.VISUALS / "top10_map.html"
    top10 = scoring.top_n(cities, 10)
    m = folium.Map(location=[20, 0], zoom_start=2, tiles=config.MAP_TILES)
    for _, city in top10.iterrows():
        folium.CircleMarker(
            location=[city["latitude"], city["longitude"]],
            radius=6 + city["expansion_score"] * 30,
            popup=folium.Popup(
                f"<b>#{city['rank']} {city['name']} ({city['countrycode']})</b><br>"
                f"Population: {city['population']:,}<br>"
                f"Economic viability: {city['econ_viability']:.3f}<br>"
                f"Stores within {config.CATCHMENT_KM} km: {city['store_count']}<br>"
                f"Expansion score: {city['expansion_score']:.3f}", max_width=260),
            color="crimson", fill=True, fill_opacity=0.75,
        ).add_to(m)
    for _, store in stores.iterrows():
        folium.Marker(
            location=[store["latitude"], store["longitude"]],
            tooltip=f"Existing store {store['store_id']}: {store['city_name']}",
            icon=folium.Icon(color="gray", icon="shopping-cart", prefix="fa"),
        ).add_to(m)
    m.save(str(path))
    return path
