"""Download municipal financial data (annual accounts) into data/raw/samband/.

Source
    Samband íslenskra sveitarfélaga (Icelandic Association of Local Authorities),
    page https://www.samband.is/arsreikningar . The association compiles the
    annual accounts of every municipality and publishes them as Excel files.

    Net_Ársreikningar_Pivot.xlsx       - annual accounts, long/pivot format
    Net_Sundurliðun_aðalsjóðs.xlsx     - breakdown of the general fund
    Net_Sundurliðun_aðalsjóðs_kr_á_íbúa.xlsx - same, ISK per inhabitant

Statistics Iceland's municipal finance tables (THJ053xx) are national
aggregates only (no municipality dimension), so they are not used for the
per-municipality panel.

The files are overwritten in place by the publisher when new years are added,
so every download is stored under a dated folder and never overwritten.
A sidecar JSON records the URL, retrieval time, size and SHA-256.

Usage:
    python -m src.fetch_finance
"""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timezone
from pathlib import Path

import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw" / "samband"

SOURCE_PAGE = "https://www.samband.is/arsreikningar"
_CDN = "https://samband-islenskra-sveitarfelaga.cdn.prismic.io/samband-islenskra-sveitarfelaga/"
FILES = {
    "arsreikningar_pivot.xlsx": _CDN + "8Z7TVIcrq9Kw-4gI_Net_%C3%81rsreikningar_Pivot.xlsx",
    "sundurlidun_adalsjods.xlsx": _CDN + "oap9pNAmnhrxcpOR_Net_Sundurli%C3%B0un_a%C3%B0alsj%C3%B3%C3%B0s.xlsx",
    "sundurlidun_adalsjods_kr_a_ibua.xlsx": _CDN
    + "GgVy2OxEfmXvLEPU_Net_Sundurli%C3%B0un_a%C3%B0alsj%C3%B3%C3%B0s_kr_%C3%A1_%C3%ADb%C3%BAa.xlsx",
}
TIMEOUT = 120


def download(name: str, url: str, target_dir: Path, session: requests.Session) -> Path | None:
    """Download one file into target_dir. Returns None if it already exists."""
    target = target_dir / name
    if target.exists():
        print(f"skip (exists): {target}")
        return None
    response = session.get(url, timeout=TIMEOUT)
    response.raise_for_status()
    content = response.content
    target_dir.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)
    sidecar = {
        "url": url,
        "source_page": SOURCE_PAGE,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "bytes": len(content),
        "sha256": hashlib.sha256(content).hexdigest(),
        "last_modified_header": response.headers.get("Last-Modified"),
    }
    target.with_name(target.name + ".source.json").write_text(
        json.dumps(sidecar, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"saved: {target} ({len(content):,} bytes)")
    return target


def main() -> None:
    target_dir = RAW_DIR / date.today().isoformat()
    session = requests.Session()
    session.headers.update({"User-Agent": "municipal-debt-clustering (research)"})
    for name, url in FILES.items():
        download(name, url, target_dir, session)


if __name__ == "__main__":
    main()
