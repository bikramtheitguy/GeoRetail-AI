![GeoRetail AI Banner](visuals/geo-retail-ai-banner.png)

# GeoRetail AI: Predicting Top Cities for Retail Expansion Using Geospatial and Economic Data

**Live dashboard:** [geo-retail-ai.streamlit.app](https://geo-retail-ai.streamlit.app/) ·
**Kaggle notebook:** [GeoRetail AI](https://www.kaggle.com/code/bikramkesharisamal/geo-retail-ai) ·
**Kaggle dataset:** [GeoRetail AI Processed Data](https://www.kaggle.com/datasets/bikramkesharisamal/georetail-ai-processed-data)

## 1. Project Overview
Retail chains often fail in new cities because of poor site selection. This project ranks
26,000+ world cities for opening a new store, using city size, World Bank economic indicators and
the distance to existing stores, and uses machine learning (HDBSCAN clustering) to group nearby
cities into metro regions so one market is not counted twice.

## 2. Version 2: what an audit of version 1 found and fixed
| # | Problem in version 1 | Effect | Fix in version 2 |
|---|---|---|---|
| 1 | Store file had notes after the coordinates (`72.8777  # Mumbai, India`); the comma in each note shifted the columns | No store matched any city, so competition was 0 everywhere and the score silently equalled economic viability | Clean, validated store file; stores matched by **distance**, not by name |
| 2 | Stores matched to cities by name | Spelling (`Hyderābād`) and duplicate names (London in GB and CA) give wrong matches | Haversine distance with a `BallTree`; competition = stores within 50 km |
| 3 | São Paulo entered as 23.55, 46.63 | Store placed in Saudi Arabia | Corrected to −23.55, −46.63 |
| 4 | pandas reads the country code `NA` as missing | All 14 Namibian cities dropped | Country codes read as text |
| 5 | Small-town filter in notebook 01 never saved | 21 towns under 5,000 people (13 with population 0) scored | Filter applied in the pipeline |
| 6 | Missing GDP filled with the median of all cities, without a flag | About 10 countries got another country's GDP silently | Latest World Bank value per country (`mrnev`), year kept; gaps flagged in `gdp_imputed` |
| 7 | Dashboard popups used `row.name` | Popups showed row numbers instead of city names | Fixed |
| 8 | A web edit replaced `app.py` (149 → 55 lines) | Sidebar filters lost | Filters restored and extended |

Every build now runs **data checks** (`reports/data_checks.csv`); a failed check of severity Error stops the
pipeline, so a silent failure like #1 cannot reach the dashboard again. Tests in `tests/` reproduce bugs 1, 2, 4, 5 and 6.

## 3. Datasets
See [dataset_links.md](dataset_links.md).
- **World cities:** GeoNames via `geonamescache` (name, country, coordinates, population)
- **World Bank indicators:** GDP per capita, internet users (% of population), employment-to-population ratio, income group
- **Existing stores:** a **sample of 15 locations for a hypothetical brand**, not real store data
- Not used yet: population density grids and night-time satellite imagery (future work)

## 4. Method
1. **Clean** cities: drop incomplete rows, keep population ≥ 5,000, add `log_population`.
2. **Economic viability** = (log population ÷ max) × (GDP per capita ÷ max).
3. **Competitive intensity** = existing stores within 50 km ÷ the highest count.
4. **Expansion score** = economic viability × (1 − competitive intensity).
5. **Metro regions (machine learning):** HDBSCAN, a density-based clustering algorithm, groups cities
   that sit close together (haversine distance, at least 3 cities); a guard rule splits off any city more than
   50 km (one store catchment) from its region's largest city. Regions are scored with the same formula.

All settings are in [`src/georetail/config.py`](src/georetail/config.py).

## 5. Results
The latest run is in [`reports/summary.md`](reports/summary.md): data checks, store matching, top 10 cities,
top 10 cities of 1 million or more, and top 10 metro regions.

GDP per capita is a country figure, so small rich places (Monaco, Vaduz) lead the overall list. Use the
dashboard's **Minimum population** filter, or the 1-million table in the report, to compare large markets.

## 6. Visualizations

### Top 10 Expansion Map
*Top 10 cities (red) and existing sample stores (grey). The live dashboard shows this map interactively. To open
`visuals/top10_map.html` on your own computer, serve the folder with `python -m http.server` and browse to
`http://localhost:8000/visuals/top10_map.html`: OpenStreetMap blocks map tiles on pages opened straight from disk,
because they send no Referer header.*

![Top 10 Expansion Map](visuals/top10_expansion_map.png)

### Expansion Score Bar Chart
*Expansion score = econ_viability × (1 – comp_intensity) for the top 10 cities.*

![Expansion Score Bar Chart](visuals/expansion_score_bar.png)

## 7. Dashboard
`app.py` (Streamlit): rank **cities** or **metro regions**; filter by continent, World Bank income group,
GDP per capita, existing stores and minimum population; map with existing stores; top 10 chart and table;
CSV download; data checks from the last run.

## 8. Tech Stack
- Python: pandas, NumPy
- scikit-learn: `BallTree` (haversine distances) and `HDBSCAN` (clustering)
- GeoPandas (GeoJSON export), Folium (maps), Matplotlib (charts)
- Streamlit + streamlit-folium (dashboard)
- World Bank Indicators API, geonamescache
- pytest (tests)

## 9. Repo Structure
```
GeoRetail-AI/
├── data/                              # inputs and outputs (CSV)
│   ├── world_cities_updated.csv       # city snapshot (geonamescache)
│   ├── country_indicators.csv         # World Bank indicators, with years
│   ├── store_locations.csv            # 15 sample stores
│   ├── cities_with_econ.csv           # cities + indicators + economic viability
│   ├── cities_final_ranked.csv        # + competition, score, rank, metro region
│   └── metro_regions.csv              # one row per metro region
├── src/georetail/                     # the pipeline as a Python package
├── scripts/
│   ├── fetch_world_bank.py            # download indicators (needs internet)
│   └── run_pipeline.py                # rebuild every output
├── tests/test_pipeline.py             # pytest
├── notebooks/                         # 01–05: the analysis step by step
├── reports/                           # summary.md, data_checks.csv, top_cities.geojson
├── visuals/                           # map, chart, banner
├── app.py                             # Streamlit dashboard
├── geo-retail-ai.ipynb                # Kaggle notebook
├── exercise-proximity-analysis.ipynb  # proximity analysis exercise
├── dataset_links.md
├── requirements.txt
├── LICENSE
└── README.md
```

## 10. How to Run
```
pip install -r requirements.txt pytest
python scripts/fetch_world_bank.py     # optional: refresh World Bank data
python scripts/run_pipeline.py         # rebuild data/, reports/ and visuals/
python -m pytest -q                    # run the tests
streamlit run app.py                   # open the dashboard
```

## 11. Limits and Future Work
- GDP per capita is per country, not per city.
- HDBSCAN can split one metro into two regions (for example Phoenix and Mesa, about 25 km apart), and region
  names come from GeoNames (for example "New South Memphis" for the Memphis area).
- With 15 sample stores, competition is either 0 or 1 per city; a real store list would give graded values.
- There are no real store outcomes (sales, closures), so the project **ranks** markets rather than training a
  classifier to predict store success. A classifier is future work once outcome data exists.
- Future data: population density grids, night-time lights, real competitor locations (for example OpenStreetMap).
