"""Rebuild every output from the input files.

Run from the project folder:
    python scripts/run_pipeline.py

Writes:
    data/cities_with_econ.csv      cities + World Bank indicators + economic viability
    data/cities_final_ranked.csv   everything above + competition, score, rank, metro region
    data/metro_regions.csv         one row per metro region, scored the same way
    reports/summary.md             settings, data checks, store matching, top 10 tables
    reports/data_checks.csv        the data check results
    reports/top_cities.geojson     top 100 cities for GIS tools
    visuals/expansion_score_bar.png and visuals/top10_map.html
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from georetail import config, pipeline, report, scoring, segments  # noqa: E402


def main():
    started = time.time()
    if not config.COUNTRY_INDICATORS.exists():
        sys.exit("data/country_indicators.csv not found: run  python scripts/fetch_world_bank.py  first")

    cities, store_matches, checks = pipeline.build()
    regions = segments.region_table(cities)

    econ_cols = [c for c in cities.columns if c not in
                 {"store_count", "comp_intensity", "expansion_score", "rank",
                  "region_id", "region_name", "region_size", "km_to_region_centre"}]
    cities[econ_cols].to_csv(config.CITIES_ECON, index=False)
    cities.to_csv(config.CITIES_FINAL, index=False)
    regions.to_csv(config.DATA / "metro_regions.csv", index=False)

    config.REPORTS.mkdir(exist_ok=True)
    checks.to_csv(config.REPORTS / "data_checks.csv", index=False)
    report.write_summary(cities, store_matches, checks, regions)
    report.write_geojson(cities)
    report.write_bar_chart(cities)
    report.write_map(cities, store_matches)

    print(f"Cities scored: {len(cities):,}   metro regions: {cities['region_id'].nunique():,}")
    print(f"Cities with a store within {config.CATCHMENT_KM} km: {(cities['store_count'] > 0).sum():,}")
    print("Data checks:")
    for row in checks.itertuples():
        print(f"  {row.check_id} {'PASS' if row.passed else 'FAIL'} [{row.severity}] {row.detail}")
    print("Top 10 cities:")
    for row in scoring.top_n(cities, 10).itertuples():
        print(f"  {row.rank:2d}. {row.name} ({row.countrycode})  score {row.expansion_score:.4f}")
    print(f"Done in {time.time() - started:.0f} s")


if __name__ == "__main__":
    main()
