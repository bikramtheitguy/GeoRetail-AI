"""GeoRetail AI dashboard (Streamlit).

Run locally from the project folder:  streamlit run app.py
It reads the files written by scripts/run_pipeline.py, so it starts fast and
shows exactly the numbers in reports/summary.md.
"""
from pathlib import Path

import folium
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
CATCHMENT_KM = 50
MAP_TILES = "OpenStreetMap"   # CARTO tiles now need an API key; OpenStreetMap does not
CONTINENT_ORDER = ["Asia", "Africa", "Europe", "North America", "South America", "Oceania",
                   "Australia", "Antarctica", "Unknown"]

st.set_page_config(page_title="GeoRetail AI Dashboard", layout="wide", initial_sidebar_state="expanded")


# ── 1. Cached data loaders ─────────────────────────────────────────────────────
def _read(path):
    # "NA" is Namibia's country code, not a missing value
    return pd.read_csv(path, keep_default_na=False, na_values=[""])


@st.cache_data
def load_cities():
    df = _read(DATA / "cities_final_ranked.csv")
    if "continent" not in df.columns:          # files from version 1 have no continent column
        import geonamescache
        gc = geonamescache.GeonamesCache()
        countries = pd.DataFrame(gc.get_countries()).T
        names = {code: info.get("name", "") for code, info in gc.get_continents().items()}
        df["continent"] = df["countrycode"].map(dict(zip(countries["iso"], countries["continentcode"].map(names))))
        df["continent"] = df["continent"].fillna("Unknown")
    return df


@st.cache_data
def load_regions():
    path = DATA / "metro_regions.csv"
    return _read(path) if path.exists() else None


@st.cache_data
def load_stores():
    return _read(DATA / "store_locations.csv")


@st.cache_data
def load_checks():
    path = ROOT / "reports" / "data_checks.csv"
    return pd.read_csv(path) if path.exists() else None


cities = load_cities()
regions = load_regions()
stores = load_stores()
checks = load_checks()

# ── 2. Sidebar filters ─────────────────────────────────────────────────────────
st.sidebar.header("🔍 Filter Markets")

views = ["Cities"] + (["Metro regions (HDBSCAN)"] if regions is not None else [])
view = st.sidebar.radio("Rank", views, help="Metro regions merge nearby cities, e.g. Dublin + South Dublin.")
df = cities if view == "Cities" else regions
label_col = "name" if view == "Cities" else "region_name"

available = [c for c in CONTINENT_ORDER if c in set(df["continent"])]
sel_regions = st.sidebar.multiselect("Region (Continent)", options=available, default=available)

if "income_level" in df.columns:
    incomes = sorted(df["income_level"].dropna().unique().tolist())
    sel_income = st.sidebar.multiselect("World Bank income group", options=incomes, default=incomes)
else:
    sel_income = None

gdp_min, gdp_max = float(df["gdp_per_capita"].min()), float(df["gdp_per_capita"].max())
gdp_lo, gdp_hi = st.sidebar.slider("GDP per capita (US$)", min_value=gdp_min, max_value=gdp_max,
                                   value=(gdp_min, gdp_max), step=max((gdp_max - gdp_min) / 100, 1.0))

store_max = int(df["store_count"].max())
if store_max > 0:
    store_lo, store_hi = st.sidebar.slider(f"Existing stores within {CATCHMENT_KM} km", min_value=0,
                                           max_value=store_max, value=(0, store_max), step=1)
else:  # a slider needs min < max; version 1 crashed here when every count was 0
    store_lo, store_hi = 0, 0
    st.sidebar.caption("No existing stores near any city.")

min_pop = st.sidebar.select_slider("Minimum population", options=[5_000, 50_000, 100_000, 500_000, 1_000_000],
                                   value=5_000, format_func=lambda v: f"{v:,}",
                                   help="Raise this to look past small, rich places such as Monaco or Vaduz.")
show_stores = st.sidebar.checkbox("Show existing stores on the map", value=True)

# ── 3. Apply filters & pick top 10 ─────────────────────────────────────────────
mask = (df["continent"].isin(sel_regions)
        & df["gdp_per_capita"].between(gdp_lo, gdp_hi)
        & df["store_count"].between(store_lo, store_hi)
        & (df["population"] >= min_pop))
if sel_income is not None:
    mask &= df["income_level"].isin(sel_income)
filtered = df[mask]
top10 = filtered.nlargest(10, "expansion_score")

# ── 4. Main page ───────────────────────────────────────────────────────────────
st.title("GeoRetail AI: Retail Expansion Hotspots")
k1, k2, k3 = st.columns(3)
k1.metric(f"{view} matching filters", f"{len(filtered):,}")
k2.metric("Best expansion score", f"{top10['expansion_score'].max():.3f}" if not top10.empty else "–")
k3.metric("Existing stores (sample)", f"{len(stores)}")

col_map, col_chart = st.columns((2, 1))

with col_map:
    st.header(f"Top 10 {view} Map")
    if top10.empty:
        st.info("No markets match the selected filters.")
    else:
        m = folium.Map(location=[top10["latitude"].mean(), top10["longitude"].mean()],
                       zoom_start=2, tiles=MAP_TILES)
        for i, (_, row) in enumerate(top10.iterrows(), start=1):
            extra = (f"Cities in region: {row['cities']}<br>Members: {row['member_cities']}<br>"
                     if view != "Cities" else f"Metro region: {row.get('region_name', '–')}<br>")
            folium.CircleMarker(
                [row["latitude"], row["longitude"]],
                radius=6 + row["expansion_score"] * 30,
                popup=folium.Popup(
                    f"<b>#{i} {row[label_col]}</b><br>"
                    f"Population: {int(row['population']):,}<br>"
                    f"GDP per capita: US${row['gdp_per_capita']:,.0f}<br>"
                    f"Economic viability: {row['econ_viability']:.3f}<br>"
                    f"Stores within {CATCHMENT_KM} km: {int(row['store_count'])}<br>"
                    f"{extra}Expansion score: {row['expansion_score']:.3f}", max_width=280),
                color="crimson", fill=True, fill_opacity=0.75,
            ).add_to(m)
        if show_stores:
            for _, s in stores.iterrows():
                folium.Marker([s["latitude"], s["longitude"]],
                              tooltip=f"Existing store {s['store_id']}: {s['city_name']}",
                              icon=folium.Icon(color="gray", icon="shopping-cart", prefix="fa")).add_to(m)
        st_folium(m, width="100%", height=450, returned_objects=[])

with col_chart:
    st.header("Expansion Score Comparison")
    if top10.empty:
        st.info("No data to display.")
    else:
        fig, ax = plt.subplots(figsize=(5, 4))
        scores = top10.set_index(label_col)["expansion_score"] * 100
        bars = ax.bar(scores.index, scores.values, width=0.6)
        ax.set_ylabel("Expansion Score (%)")
        ax.set_ylim(0, scores.max() * 1.15)
        plt.xticks(rotation=45, ha="right")
        ax.bar_label(bars, fmt="%.1f%%", fontsize=8)
        st.pyplot(fig)

st.subheader(f"Top 10 {view}")
table_cols = ([label_col, "countrycode", "population", "gdp_per_capita", "store_count",
               "econ_viability", "comp_intensity", "expansion_score"]
              + (["region_name"] if view == "Cities" else ["cities", "member_cities"]))
number_formats = {
    "population": st.column_config.NumberColumn("population", format="localized"),
    "gdp_per_capita": st.column_config.NumberColumn("GDP per capita", format="dollar"),
    "store_count": st.column_config.NumberColumn("stores ≤50 km", format="%d"),
    "econ_viability": st.column_config.NumberColumn("econ viability", format="%.3f"),
    "comp_intensity": st.column_config.NumberColumn("competition", format="%.2f"),
    "expansion_score": st.column_config.NumberColumn("expansion score", format="%.3f"),
}
st.dataframe(top10[[c for c in table_cols if c in top10.columns]], hide_index=True, width="stretch",
             column_config=number_formats)
st.download_button("Download all filtered rows (CSV)", filtered.to_csv(index=False).encode("utf-8"),
                   file_name="georetail_filtered.csv", mime="text/csv")

with st.expander("How the score works"):
    st.markdown(
        f"""
- **Economic viability** = (log population ÷ max) × (GDP per capita ÷ max). GDP is the latest
  World Bank value for the city's country.
- **Competitive intensity** = existing stores within {CATCHMENT_KM} km ÷ the highest count.
- **Expansion score** = economic viability × (1 − competitive intensity).
- **Metro regions**: HDBSCAN (density-based clustering, haversine distance) groups cities that sit
  close together, so one market is not counted twice.
- Stores are a 15-location sample for a hypothetical brand. GDP is a country figure, so small rich
  countries score high: raise the minimum population to compare large markets.
"""
    )

if checks is not None:
    with st.expander("Data checks from the last pipeline run"):
        st.dataframe(checks, hide_index=True, width="stretch")
