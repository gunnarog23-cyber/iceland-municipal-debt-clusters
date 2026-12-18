"""Download the consumer price index (CPI) from Statistics Iceland into data/raw/.

Table
    VIS01000 - Vísitala neysluverðs og breytingar, grunnur 1988=100 (monthly).
    Only the headline CPI (`CPI`, including housing) and its index level
    (`index`) are fetched, for every month.

The table gains a month every month, so each download is stored under the
date it was made and older downloads are kept.

Usage:
    python -m src.fetch_cpi
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from src.pxweb import PxTable, _session, build_query, post_query, save_raw

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw" / "hagstofa"

CPI_TABLE = PxTable("Efnahagur/visitolur/1_vnv/1_vnv/VIS01000.px")
CPI_QUERY = {"Mánuður": "*", "Vísitala": ["CPI"], "Liður": ["index"]}


def main() -> None:
    session = _session()
    query = build_query(CPI_QUERY)
    target = RAW_DIR / CPI_TABLE.table_id / f"{CPI_TABLE.table_id}_cpi_index_{date.today().isoformat()}.json"
    if target.exists():
        print(f"[exists] {target}")
        return
    content = post_query(CPI_TABLE, query, session)
    save_raw(content, target, table=CPI_TABLE, query=query)
    print(f"[saved] {target} ({len(content):,} bytes)")


if __name__ == "__main__":
    main()
