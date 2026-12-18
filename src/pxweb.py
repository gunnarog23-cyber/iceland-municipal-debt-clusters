"""Minimal client for Statistics Iceland's PxWeb API (v1).

Design choices:
- Raw responses are written to disk byte-for-byte, together with the query
  that produced them, so every processed number can be traced back.
- Raw files are never overwritten: an existing file raises unless the caller
  explicitly asks to skip it (re-runs are then cheap and safe).
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

BASE_URL = "https://px.hagstofa.is/pxis/api/v1/is"
DEFAULT_TIMEOUT = 60
# PxWeb servers throttle (typically ~30 requests per 10 s); stay well below.
SECONDS_BETWEEN_REQUESTS = 1.0


@dataclass(frozen=True)
class PxTable:
    """A PxWeb table identified by its path below BASE_URL."""

    path: str  # e.g. "Ibuar/mannfjoldi/3_bakgrunnur/Rikisfang/MAN04208.px"

    @property
    def table_id(self) -> str:
        return self.path.rsplit("/", 1)[-1].removesuffix(".px")

    @property
    def url(self) -> str:
        return f"{BASE_URL}/{self.path}"


def _session() -> requests.Session:
    session = requests.Session()
    session.headers.update({"User-Agent": "municipal-debt-clustering (research)"})
    return session


def get_metadata(table: PxTable, session: requests.Session | None = None) -> dict[str, Any]:
    """Return the table's metadata (variables, codes and value labels)."""
    session = session or _session()
    response = session.get(table.url, timeout=DEFAULT_TIMEOUT)
    response.raise_for_status()
    return response.json()


def build_query(selection: dict[str, list[str] | str], response_format: str = "json-stat2") -> dict[str, Any]:
    """Build a PxWeb POST body.

    `selection` maps variable code -> list of value codes, or "*" for all values.
    """
    query = []
    for code, values in selection.items():
        if values == "*":
            query.append({"code": code, "selection": {"filter": "all", "values": ["*"]}})
        else:
            query.append({"code": code, "selection": {"filter": "item", "values": list(values)}})
    return {"query": query, "response": {"format": response_format}}


def post_query(table: PxTable, query: dict[str, Any], session: requests.Session | None = None) -> bytes:
    """POST a query and return the raw response body (bytes, untouched)."""
    session = session or _session()
    response = session.post(table.url, json=query, timeout=DEFAULT_TIMEOUT)
    response.raise_for_status()
    time.sleep(SECONDS_BETWEEN_REQUESTS)
    return response.content


def save_raw(
    content: bytes,
    target: Path,
    *,
    table: PxTable,
    query: dict[str, Any] | None,
    skip_existing: bool = True,
) -> bool:
    """Write a raw response plus a sidecar `.query.json` describing its origin.

    Returns True if a file was written, False if it already existed and was skipped.
    Raw data is never overwritten.
    """
    if target.exists():
        if skip_existing:
            return False
        raise FileExistsError(f"Refusing to overwrite raw file: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)
    sidecar = {
        "url": table.url,
        "query": query,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    target.with_suffix(".query.json").write_text(json.dumps(sidecar, ensure_ascii=False, indent=2), encoding="utf-8")
    return True
