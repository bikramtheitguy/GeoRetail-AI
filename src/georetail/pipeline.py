"""One function that rebuilds every result from the input files.

    cities  ->  + ISO3 and continent  ->  + World Bank indicators  ->  econ viability
            ->  + stores in catchment  ->  expansion score  ->  market segments
            ->  data checks (an Error stops the run)
"""
from . import checks as checks_mod
from . import competition, config, data, scoring, segments


class PipelineError(RuntimeError):
    """Raised when a data check of severity Error fails."""


def build(cities_path=config.CITIES_RAW, indicators_path=config.COUNTRY_INDICATORS,
          stores_path=config.STORES, with_segments=True):
    cities = data.load_cities(cities_path)
    cities = data.add_iso3(cities)
    cities = data.add_continent(cities)

    indicators = data.load_country_indicators(indicators_path)
    cities = scoring.add_country_indicators(cities, indicators)
    cities = scoring.add_econ_viability(cities)

    stores = data.load_stores(stores_path)
    store_matches = competition.match_stores_to_cities(stores, cities)
    cities = competition.count_stores_in_catchment(cities, stores)
    cities = scoring.add_expansion_score(cities)

    if with_segments:
        cities = segments.add_segments(cities)

    results = checks_mod.run_checks(cities, store_matches)
    failed = checks_mod.errors(results)
    if not failed.empty:
        raise PipelineError("data checks failed:\n" + failed[["check_id", "check", "detail"]].to_string(index=False))
    return cities, store_matches, results
