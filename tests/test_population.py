"""Tests on a small synthetic JSON-stat 2.0 dataset shaped like MAN04208."""

import itertools
import json

import numpy as np
import pandas as pd
import pytest

from src.build_population_features import apply_profile_overrides, build_features, load_long
from src.jsonstat import jsonstat2_to_frame

AGES = [str(a) for a in range(0, 101)]


def _dataset(year: int, scale: int) -> dict:
    munis = ["IS", "0000", "8000"]
    cits = ["Tot", "IS", "Erl"]
    ages = ["999"] + AGES
    sexes = ["0", "1", "2"]
    values = []
    for m, c, a, _, s in itertools.product(munis, cits, ages, [str(year)], sexes):
        per_age = {"Tot": 10, "IS": 8, "Erl": 2}[c] * scale
        per_age = per_age if s == "0" else per_age // 2
        values.append(per_age * len(AGES) if a == "999" else per_age)
    def cat(codes):
        return {"category": {"index": {c: i for i, c in enumerate(codes)}, "label": {c: c for c in codes}}}
    return {
        "version": "2.0", "class": "dataset",
        "id": ["Sveitarfélag", "Ríkisfang", "Aldur", "Ár", "Kyn"],
        "size": [3, 3, len(ages), 1, 3],
        "dimension": {
            "Sveitarfélag": cat(munis), "Ríkisfang": cat(cits), "Aldur": cat(ages),
            "Ár": cat([str(year)]), "Kyn": cat(sexes),
        },
        "value": values,
    }


def test_jsonstat_row_major_order():
    ds = _dataset(2020, 1)
    frame = jsonstat2_to_frame(ds)
    assert len(frame) == 3 * 3 * 102 * 3
    row = frame[(frame["Sveitarfélag"] == "0000") & (frame["Ríkisfang"] == "Erl")
                & (frame["Aldur"] == "5") & (frame["Kyn"] == "0")]
    assert row["value"].item() == 2


def test_features(tmp_path):
    for i, year in enumerate(range(2011, 2018)):
        (tmp_path / f"MAN04208_{year}.json").write_text(json.dumps(_dataset(year, i + 1)), encoding="utf-8")
    long = load_long(tmp_path)
    assert set(long["municipality_code"]) == {"0000", "8000"}
    names = pd.Series({"0000": "A", "8000": "B"})
    f = build_features(long, names=names)
    r = f[(f["municipality_code"] == "0000") & (f["year"] == 2012)].iloc[0]
    assert r["population"] == 20 * 101
    assert r["foreign_share"] == pytest.approx(0.2)
    assert r["share_0_5"] == pytest.approx(6 / 101)
    assert r["growth_1y"] == pytest.approx(1.0)
    assert r["median_age"] == pytest.approx(50.5)
    assert r["men_per_100_women"] == pytest.approx(100)
    assert r["region"] == "Capital region"
    r16 = f[(f["municipality_code"] == "8000") & (f["year"] == 2016)].iloc[0]
    assert r16["growth_5y_annualised"] == pytest.approx((6 / 1) ** (1 / 5) - 1)
    assert np.isnan(f[f["year"] == 2011]["growth_1y"]).all()


def test_profile_override(tmp_path):
    for i, year in enumerate(range(2011, 2018)):
        (tmp_path / f"MAN04208_{year}.json").write_text(json.dumps(_dataset(year, i + 1)), encoding="utf-8")
    f = build_features(load_long(tmp_path), names=pd.Series({"0000": "A", "8000": "B"}))
    adj = apply_profile_overrides(f, [("8000", 2014, 2016)])
    ref = f[(f["municipality_code"] == "8000") & (f["year"] == 2014)].iloc[0]
    for year in (2016, 2017):
        row = adj[(adj["municipality_code"] == "8000") & (adj["year"] == year)].iloc[0]
        assert row["population"] == ref["population"]
        for col in ("growth_1y", "growth_5y_annualised", "foreign_share_change_5y_pp"):
            assert np.isnan(row[col])
        assert row["profile_override_year"] == 2014
        assert row["population_observed"] == f[(f["municipality_code"] == "8000") & (f["year"] == year)]["population"].item()
    untouched = adj[(adj["municipality_code"] == "0000")]
    assert untouched["profile_override_year"].isna().all()
    assert len(adj) == len(f)
