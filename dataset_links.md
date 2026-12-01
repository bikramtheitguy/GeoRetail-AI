# Dataset Links

| Data | Source | How it is used |
|---|---|---|
| World cities (name, country, coordinates, population) | [GeoNames](https://www.geonames.org/) via the [`geonamescache`](https://pypi.org/project/geonamescache/) Python package; snapshot saved as `data/world_cities_updated.csv` | Cities of 5,000+ people are scored |
| GDP per capita, current US$ (`NY.GDP.PCAP.CD`) | [World Bank Indicators API v2](https://datahelpdesk.worldbank.org/knowledgebase/articles/898581) | Economic viability |
| Individuals using the Internet, % of population (`IT.NET.USER.ZS`) | World Bank Indicators API v2 | Shown in outputs; candidate model feature |
| Employment to population ratio, 15+, modelled ILO estimate (`SL.EMP.TOTL.SP.ZS`) | World Bank Indicators API v2 | Shown in outputs; candidate model feature |
| World Bank income group and region | World Bank Indicators API v2 (`/country`) | Dashboard filter |
| Existing store locations | **Sample of 15 locations for a hypothetical brand** (`data/store_locations.csv`), not real store data | Competition within 50 km |

The World Bank values are the most recent non-empty value per country (`mrnev=1`); the year of each value is saved next to it in `data/country_indicators.csv`.

Not used yet (future work): population density grids and night-time satellite imagery.
