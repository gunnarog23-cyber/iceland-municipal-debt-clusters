"""Download population data from Statistics Iceland into data/raw/.

Main table
    MAN04208 - Population by sex, municipality, age and citizenship, 1 January.
    Published on the municipal boundaries in force on 1 January of the latest
    year, so Statistics Iceland has already aggregated merged municipalities
    backwards in time (see docs/municipality_mapping.md).

Supporting table
    MAN90004 - Overestimation of population by municipality and sex 2011-2024
    under the pre-2024 method. Kept for a sensitivity check (see README).

Usage:
    python -m src.fetch_population            # 2011 .. latest available year
    python -m src.fetch_population --start 2011 --end 2026
"""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

from src.pxweb import PxTable, build_query, get_metadata, post_query, save_raw, _session

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw" / "hagstofa"

POPULATION_TABLE = PxTable("Ibuar/mannfjoldi/3_bakgrunnur/Rikisfang/MAN04208.px")
OVERESTIMATION_TABLE = PxTable("Ibuar/mannfjoldi/4_endurskodun/MAN90004.px")

# Start one year before 2012 so that a 2012 growth rate can be computed.
DEFAULT_START_YEAR = 2011
# Kyn: 0 = total, 1 = men, 2 = women. Category 3 (non-binary/other) is tiny,
# only exists in recent years and is included in the total.
SEX_CODES = ["0", "1", "2"]


def _variable_codes(metadata: dict) -> dict[str, list[str]]:
    return {v["code"]: v["values"] for v in metadata["variables"]}


def save_metadata(table: PxTable, session) -> dict:
    """Fetch and store table metadata (one dated snapshot per day, kept as raw)."""
    metadata = get_metadata(table, session)
    content = json.dumps(metadata, ensure_ascii=False, indent=2).encode("utf-8")
    target = RAW_DIR / table.table_id / f"{table.table_id}_metadata_{date.today().isoformat()}.json"
    save_raw(content, target, table=table, query=None)
    return metadata


def fetch_population(start: int, end: int | None) -> None:
    session = _session()
    metadata = save_metadata(POPULATION_TABLE, session)
    codes = _variable_codes(metadata)
    available_years = [int(y) for y in codes["Ár"]]
    end = end or max(available_years)

    for year in range(start, end + 1):
        if year not in available_years:
            print(f"[skip] {year} not in {POPULATION_TABLE.table_id}")
            continue
        query = build_query(
            {
                "Sveitarfélag": "*",
                "Ríkisfang": "*",
                "Aldur": "*",
                "Ár": [str(year)],
                "Kyn": SEX_CODES,
            }
        )
        target = RAW_DIR / POPULATION_TABLE.table_id / f"{POPULATION_TABLE.table_id}_{year}.json"
        if target.exists():
            print(f"[exists] {target.name}")
            continue
        content = post_query(POPULATION_TABLE, query, session)
        save_raw(content, target, table=POPULATION_TABLE, query=query)
        print(f"[saved] {target.name} ({len(content) / 1e6:.1f} MB)")


def fetch_overestimation() -> None:
    session = _session()
    metadata = save_metadata(OVERESTIMATION_TABLE, session)
    query = build_query({v["code"]: "*" for v in metadata["variables"]})
    target = RAW_DIR / OVERESTIMATION_TABLE.table_id / f"{OVERESTIMATION_TABLE.table_id}_all.json"
    if target.exists():
        print(f"[exists] {target.name}")
        return
    content = post_query(OVERESTIMATION_TABLE, query, session)
    save_raw(content, target, table=OVERESTIMATION_TABLE, query=query)
    print(f"[saved] {target.name}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--start", type=int, default=DEFAULT_START_YEAR)
    parser.add_argument("--end", type=int, default=None, help="Default: latest year in the table")
    args = parser.parse_args()
    fetch_population(args.start, args.end)
    fetch_overestimation()


if __name__ == "__main__":
    main()
