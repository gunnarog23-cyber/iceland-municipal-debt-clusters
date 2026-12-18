"""Parse JSON-stat 2.0 datasets (as returned by PxWeb) into long pandas DataFrames."""

from __future__ import annotations

import itertools
import json
from pathlib import Path
from typing import Any

import pandas as pd


def _ordered_codes(category: dict[str, Any]) -> list[str]:
    """Return category codes in index order (index may be a dict or a list)."""
    index = category["index"]
    if isinstance(index, list):
        return list(index)
    return sorted(index, key=index.get)


def jsonstat2_to_frame(dataset: dict[str, Any], labels: bool = False) -> pd.DataFrame:
    """Convert a JSON-stat 2.0 dataset to a long DataFrame.

    One column per dimension (codes by default, labels if `labels=True`)
    plus a `value` column. Values are laid out in row-major order over `id`.
    """
    dim_ids: list[str] = dataset["id"]
    sizes: list[int] = dataset["size"]
    axes = []
    for dim_id in dim_ids:
        category = dataset["dimension"][dim_id]["category"]
        codes = _ordered_codes(category)
        if labels:
            codes = [category.get("label", {}).get(c, c) for c in codes]
        axes.append(codes)
    if [len(a) for a in axes] != sizes:
        raise ValueError("Dimension sizes do not match category lists")

    values = dataset["value"]
    n_cells = 1
    for s in sizes:
        n_cells *= s
    if isinstance(values, dict):  # sparse representation
        dense = [None] * n_cells
        for k, v in values.items():
            dense[int(k)] = v
        values = dense
    if len(values) != n_cells:
        raise ValueError(f"Expected {n_cells} values, got {len(values)}")

    frame = pd.DataFrame(list(itertools.product(*axes)), columns=dim_ids)
    frame["value"] = pd.to_numeric(pd.Series(values, dtype="object"), errors="coerce")
    return frame


def read_jsonstat2_file(path: Path, labels: bool = False) -> pd.DataFrame:
    """Read a raw JSON-stat 2.0 file from disk."""
    dataset = json.loads(Path(path).read_text(encoding="utf-8"))
    return jsonstat2_to_frame(dataset, labels=labels)
