"""Tests for the finance pipeline on a tiny synthetic pivot cache."""

import zipfile

import numpy as np
import pandas as pd
import pytest

from src.build_finance_panel import build_panel, check_units, read_pivot_cache, tidy_records
from src.municipalities import expected_units

FIELDS = ["Ar", "Svnr", "Sveitarfelag", "Hluti", "Yfirlit", "Flokkur_2", "Flokkur_1", "Lykill", "Tegund", "SumOfGildi"]

# (Svnr, Hluti, Yfirlit, Flokkur_2, Flokkur_1, Tegund, value) for 1300 Garðabær
LINES = [
    ("Rekstrarreikningur", "Rekstur", "Tekjur", "Útsvar", 800.0),
    ("Rekstrarreikningur", "Rekstur", "Tekjur", "Fasteignaskattur", 200.0),
    ("Rekstrarreikningur", "Rekstur", "Rekstrarniðurstaða", "Rekstrarniðurstaða", 50.0),
    ("Efnahagsreikningur", "Eignir", "Veltufjármunir", "Handbært fé", 100.0),
    ("Efnahagsreikningur", "Eignir", "Varanlegir rekstrarfjármunir", "Fasteignir, lóðir og fasteignaréttindi", 1900.0),
    ("Efnahagsreikningur", "Skuldir og eigið fé", "Eigið fé", "Eiginfjárreikningur", 1000.0),
    ("Efnahagsreikningur", "Skuldir og eigið fé", "Langtímaskuldir", "Skuldir við lánastofnanir í íslenskum krónum", 600.0),
    ("Efnahagsreikningur", "Skuldir og eigið fé", "Skammtímaskuldir", "Viðskiptaskuldir", 100.0),
    ("Efnahagsreikningur", "Skuldir og eigið fé", "Skuldbindingar", "Lífeyrisskuldbinding", 300.0),
]


def _records() -> pd.DataFrame:
    rows = []
    for year, units in [(2012, ["1300", "1603"]), (2013, ["1300"])]:
        for unit in units:
            share = 0.5 if len(units) == 2 else 1.0
            for part in ["A_hluti", "A_og_B_hluti"]:
                for i, (stmt, g2, g1, item, value) in enumerate(LINES):
                    rows.append([str(year), unit, "1300 Garðabær", part, stmt, g2, g1, f"K{i}", item, value * share])
    return pd.DataFrame(rows, columns=FIELDS)


def _write_pivot_xlsx(path, records: pd.DataFrame) -> None:
    """Write a minimal .xlsx with a pivot cache: one shared-item field, rest inline."""
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    years = sorted(records["Ar"].unique())
    fields = []
    for name in FIELDS:
        if name == "Ar":
            items = "".join(f'<s v="{y}"/>' for y in years)
            fields.append(f'<cacheField name="{name}"><sharedItems>{items}</sharedItems></cacheField>')
        else:
            fields.append(f'<cacheField name="{name}"><sharedItems/></cacheField>')
    definition = f"<pivotCacheDefinition {ns}><cacheFields>{''.join(fields)}</cacheFields></pivotCacheDefinition>"
    body = []
    for row in records.itertuples(index=False):
        cells = [f'<x v="{years.index(row[0])}"/>']
        cells += [f'<s v="{v}"/>' for v in row[1:9]]
        cells.append(f'<n v="{row[9]}"/>')
        body.append(f"<r>{''.join(cells)}</r>")
    body.append("<r>" + '<x v="0"/>' + '<s v="1300"/><s v="1300 Garðabær"/><s v="A_hluti"/>'
                + '<s v="x"/>' * 5 + "<m/></r>")
    records_xml = f"<pivotCacheRecords {ns}>{''.join(body)}</pivotCacheRecords>"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("xl/pivotCache/pivotCacheDefinition1.xml", definition)
        zf.writestr("xl/pivotCache/pivotCacheRecords1.xml", records_xml)


def test_read_pivot_cache_roundtrip(tmp_path):
    records = _records()
    path = tmp_path / "pivot.xlsx"
    _write_pivot_xlsx(path, records)
    read = read_pivot_cache(path)
    assert list(read.columns) == FIELDS
    assert len(read) == len(records) + 1
    assert read["Ar"].iloc[0] == "2012"
    assert read["SumOfGildi"].iloc[-1] is None or np.isnan(read["SumOfGildi"].iloc[-1])
    assert read["SumOfGildi"].iloc[:-1].sum() == pytest.approx(records["SumOfGildi"].sum())


def test_panel_sums_former_units_and_computes_ratio():
    long = tidy_records(_records(), start_year=2012)
    panel = build_panel(long)
    assert set(panel["part"]) == {"A", "AB"}
    for year in [2012, 2013]:
        row = panel[(panel["year"] == year) & (panel["part"] == "A")].iloc[0]
        assert row["revenue"] == pytest.approx(1000.0)
        assert row["total_liabilities"] == pytest.approx(1000.0)
        assert row["debt_ratio"] == pytest.approx(1.0)
        assert row["pension_obligation"] == pytest.approx(300.0)
        assert row["balance_gap_share"] == pytest.approx(0.0)
        assert row["quality_flag"] == ""


def test_missing_former_unit_is_flagged():
    records = _records()
    records = records[~((records["Ar"] == "2012") & (records["Svnr"] == "1603"))]
    long = tidy_records(records, start_year=2012)
    units = check_units(long)
    row = units[(units["year"] == 2012)].iloc[0]
    assert row["missing_units"] == "1603"
    panel = build_panel(long)
    assert panel.loc[panel["year"] == 2012, "quality_flag"].str.contains("missing_units:1603").all()


def test_per_capita_uses_population_next_january():
    long = tidy_records(_records(), start_year=2012)
    population = pd.DataFrame({
        "municipality_code": ["1300", "1300", "1300"],
        "year": [2012, 2013, 2014],
        "population": [10, 20, 40],
    })
    panel = build_panel(long, population)
    row = panel[(panel["year"] == 2012) & (panel["part"] == "A")].iloc[0]
    assert row["population_next_jan1"] == 20
    assert row["total_liabilities_per_capita_isk"] == pytest.approx(1000.0 * 1000 / 20)


def test_expected_units():
    assert expected_units("1300", 2012) == {"1300", "1603"}
    assert expected_units("1300", 2013) == {"1300"}
    assert expected_units("7400", 2019) == {"7000", "7509", "7617", "7620"}
    assert expected_units("7400", 2020) == {"7400"}
    assert expected_units("5613", 2023) == {"5611", "5613"}
    assert expected_units("5613", 2024) == {"5613"}
    assert expected_units("8000", 2015) == {"8000"}


def _cpi_dataset(months: list[str], values: list[float]) -> dict:
    def cat(codes):
        return {"category": {"index": {c: i for i, c in enumerate(codes)}, "label": {c: c for c in codes}}}
    return {
        "version": "2.0", "class": "dataset",
        "id": ["Mánuður", "Vísitala", "Liður"],
        "size": [len(months), 1, 1],
        "dimension": {"Mánuður": cat(months), "Vísitala": cat(["CPI"]), "Liður": cat(["index"])},
        "value": values,
    }


def test_load_cpi_and_real_values(tmp_path):
    import json
    from src.build_finance_panel import add_real_values, load_cpi

    months = [f"{y}M{m:02d}" for y in (2012, 2013) for m in range(1, 13)] + ["2014M01"]
    values = [100.0] * 11 + [110.0] + [200.0] * 11 + [220.0] + [999.0]
    (tmp_path / "VIS01000_cpi_index_2026-01-01.json").write_text(json.dumps(_cpi_dataset(months, values)))
    cpi = load_cpi(tmp_path)
    assert list(cpi["year"]) == [2012, 2013]  # 2014 incomplete -> dropped
    assert cpi.loc[0, "cpi_december"] == 110.0
    assert cpi.loc[0, "cpi_annual_mean"] == pytest.approx((100 * 11 + 110) / 12)

    panel = build_panel(tidy_records(_records(), start_year=2012))
    real = add_real_values(panel, cpi, base_year=2013)
    row = real[(real["year"] == 2012) & (real["part"] == "A")].iloc[0]
    assert row["total_liabilities_real"] == pytest.approx(1000.0 * 220 / 110)
    assert row["revenue_real"] == pytest.approx(1000.0 * cpi.loc[1, "cpi_annual_mean"] / cpi.loc[0, "cpi_annual_mean"])
    assert row["debt_ratio"] == pytest.approx(1.0)
