# GeoRetail AI: run summary

Generated 2026-12-01 08:56 UTC by `scripts/run_pipeline.py`. Do not edit by hand.

## Settings

- Cities with population of at least 5,000: 26,426
- Store catchment radius: 50 km; stores must sit within 25 km of a known city
- Stores in file: 15 (sample locations for a hypothetical brand)
- Metro regions found: 13,720 (3,955 with more than one city). GDP years used: 2011–2025.

## Data checks

| check_id | check | severity | passed | detail |
|---|---|---|---|---|
| C01 | Every store lies within 25 km of a known city | Error | Pass | 15 of 15 stores matched |
| C02 | Each store's nearest city is in the country stated for it | Warning | Pass | all stores agree |
| C03 | At least one city has a store nearby (competition is switched on) | Error | Pass | 1134 cities have at least one store within the catchment |
| C04 | Every city has a country code (Namibia's 'NA' is read as text) | Error | Pass | 0 cities without a country code |
| C05 | Every city maps to an ISO3 country code | Warning | Pass | 0 cities without ISO3 |
| C06 | GDP per capita comes from the World Bank, not a filled-in median | Warning | FAIL | 139 cities in 14 countries use the median: AX, BL, CK, EH, GF, GI, GP, KP, MQ, PM, RE, TW, VG, YT |
| C07 | Scores lie between 0 and 1 | Error | Pass | expansion_score 0.0000 to 0.6148 |
| C08 | No duplicate city rows | Warning | Pass | 0 duplicates |
| C09 | Latest GDP value is no more than 5 years old | Warning | FAIL | 3 countries use older GDP: ER 2011, SS 2015, YE 2018 |

## Store matching

| store_id | city_name | countrycode | nearest_city | nearest_countrycode | distance_km | matched |
|---|---|---|---|---|---|---|
| 1 | Mumbai | IN | Mumbai | IN | 0.6 | True |
| 2 | Delhi | IN | Nāngloi Jāt | IN | 4.3 | True |
| 3 | Bengaluru | IN | Bengaluru | IN | 0.1 | True |
| 4 | Chennai | IN | Chennai | IN | 1.0 | True |
| 5 | Kolkata | IN | Kolkata | IN | 1.1 | True |
| 6 | Hyderabad | IN | Hyderābād | IN | 3.2 | True |
| 7 | New York City | US | New York City | US | 0.2 | True |
| 8 | Los Angeles | US | Los Angeles | US | 0.0 | True |
| 9 | London | GB | London | GB | 0.2 | True |
| 10 | Tokyo | JP | Tokyo | JP | 0.0 | True |
| 11 | Sydney | AU | Sydney | AU | 0.2 | True |
| 12 | Paris | FR | Paris | FR | 0.4 | True |
| 13 | Dubai | AE | Dubai | AE | 14.7 | True |
| 14 | Singapore | SG | Queenstown Estate | SG | 6.7 | True |
| 15 | São Paulo | BR | São Paulo | BR | 0.4 | True |

## Top 10 cities

| rank | name | countrycode | population | gdp_per_capita | store_count | econ_viability | comp_intensity | expansion_score |
|---|---|---|---|---|---|---|---|---|
| 1 | Monaco | MC | 32,965 | 288,002 | 0 | 0.6148 | 0.0000 | 0.6148 |
| 2 | Monte-Carlo | MC | 16,012 | 288,002 | 0 | 0.5721 | 0.0000 | 0.5721 |
| 3 | Vaduz | LI | 5,197 | 220,167 | 0 | 0.3866 | 0.0000 | 0.3866 |
| 4 | Dublin | IE | 1,024,027 | 131,592 | 0 | 0.3737 | 0.0000 | 0.3737 |
| 5 | Luxembourg | LU | 76,684 | 147,252 | 0 | 0.3399 | 0.0000 | 0.3399 |
| 6 | South Dublin | IE | 278,749 | 131,592 | 0 | 0.3386 | 0.0000 | 0.3386 |
| 7 | Cork | IE | 190,384 | 131,592 | 0 | 0.3283 | 0.0000 | 0.3283 |
| 8 | Esch-sur-Alzette | LU | 28,228 | 147,252 | 0 | 0.3097 | 0.0000 | 0.3097 |
| 9 | Limerick | IE | 94,192 | 131,592 | 0 | 0.3093 | 0.0000 | 0.3093 |
| 10 | Galway | IE | 83,456 | 131,592 | 0 | 0.3060 | 0.0000 | 0.3060 |

## Top 10 cities with at least 1 million people

| rank | name | countrycode | population | gdp_per_capita | store_count | econ_viability | comp_intensity | expansion_score |
|---|---|---|---|---|---|---|---|---|
| 4 | Dublin | IE | 1,024,027 | 131,592 | 0 | 0.3737 | 0.0000 | 0.3737 |
| 26 | Chicago | US | 2,696,555 | 90,027 | 0 | 0.2735 | 0.0000 | 0.2735 |
| 31 | Houston | US | 2,304,580 | 90,027 | 0 | 0.2706 | 0.0000 | 0.2706 |
| 46 | Phoenix | US | 1,608,139 | 90,027 | 0 | 0.2640 | 0.0000 | 0.2640 |
| 47 | Philadelphia | US | 1,576,251 | 90,027 | 0 | 0.2636 | 0.0000 | 0.2636 |
| 54 | San Antonio | US | 1,434,625 | 90,027 | 0 | 0.2619 | 0.0000 | 0.2619 |
| 55 | San Diego | US | 1,394,928 | 90,027 | 0 | 0.2614 | 0.0000 | 0.2614 |
| 61 | Dallas | US | 1,300,092 | 90,027 | 0 | 0.2601 | 0.0000 | 0.2601 |
| 64 | San Jose | US | 1,026,908 | 90,027 | 0 | 0.2557 | 0.0000 | 0.2557 |
| 309 | Copenhagen | DK | 1,153,615 | 76,970 | 0 | 0.2205 | 0.0000 | 0.2205 |

## Top 10 metro regions

| region_name | cities | population | store_count | expansion_score | member_cities |
|---|---|---|---|---|---|
| Vaduz (LI) | 1 | 5,197 | 0 | 0.5012 | Vaduz |
| Dublin (IE) | 6 | 1,449,261 | 0 | 0.4967 | Dublin, South Dublin, Tallaght, Dún Laoghaire, Sandyford, Rathfarnham |
| Monaco (MC) | 4 | 102,746 | 0 | 0.4961 | Monaco, Monte-Carlo, Menton, Ventimiglia |
| Cork (IE) | 4 | 251,658 | 0 | 0.4354 | Cork, Douglas, Ballincollig, Carrigaline |
| Limerick (IE) | 2 | 119,468 | 0 | 0.4093 | Limerick, Ennis |
| Celbridge (IE) | 5 | 87,340 | 0 | 0.3983 | Celbridge, Finglas, Blanchardstown, Leixlip, Lucan |
| Galway (IE) | 1 | 83,456 | 0 | 0.3968 | Galway |
| Zürich (CH) | 3 | 391,069 | 0 | 0.3932 | Zürich, Zürich (Kreis 7), Zürich (Kreis 8) |
| Swords (IE) | 3 | 74,587 | 0 | 0.3928 | Swords, Malahide, Donaghmede |
| Bern (CH) | 7 | 302,221 | 0 | 0.3853 | Bern, Biel/Bienne, Thun, Köniz, Burgdorf, Grenchen, Steffisburg |

## Known limits

- GDP per capita is a country figure, so every city in a rich small country scores high.
- The 15 stores are a sample; with one store per catchment, competition is either 0 or 1.
- Cities marked `gdp_imputed` use the median GDP of all countries.
