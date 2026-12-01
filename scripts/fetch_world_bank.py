"""Download the latest World Bank country indicators into data/country_indicators.csv.

Run from the project folder (needs internet):
    python scripts/fetch_world_bank.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from georetail import config  # noqa: E402
from georetail.world_bank import INDICATORS, fetch_country_indicators  # noqa: E402


def main():
    table = fetch_country_indicators()
    table.to_csv(config.COUNTRY_INDICATORS, index=False)
    print(f"Saved {len(table)} economies to {config.COUNTRY_INDICATORS.relative_to(config.ROOT)}")
    for name in INDICATORS:
        years = table[f"{name}_year"].dropna().astype(int)
        print(f"  {name:22s} values for {table[name].notna().sum():3d} economies; "
              f"years {years.min()}-{years.max()} (most common {years.mode().iloc[0]})")
    print(f"  source last updated: {table['gdp_per_capita_source_updated'].iloc[0]}")


if __name__ == "__main__":
    main()
