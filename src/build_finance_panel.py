"""Build tidy municipal finance tables from Samband's annual-accounts workbook.

Input
    data/raw/samband/<date>/arsreikningar_pivot.xlsx (latest download)

    The workbook is an Excel pivot table. The visible sheet only shows one
    year and one part at a time, but the full underlying data (all years,
    municipalities, A-hluti and A+B-hluti, every line item) is stored in the
    pivot cache inside the file. This module reads the cache directly, so no
    manual Excel step is needed.

Outputs (data/processed/)
    finance_long.csv.gz   one row per year x reporting unit x part x line item
    finance_panel.csv     one row per current municipality x year x part with
                          the debt measures used in the analysis

Units: amounts in thousands of ISK at current prices; columns ending in
`_real` are at constant prices of PRICE_BASE_YEAR (see add_real_values).

Definitions (following the Eftirlitsnefnd með fjármálum sveitarfélaga, EFS)
    total_liabilities  = long-term debt + short-term debt + obligations
                         ("heildarskuldir og skuldbindingar")
    debt_ratio         = total_liabilities / revenue ("skuldahlutfall")
    This is NOT the statutory "skuldaviðmið" (art. 64, max 150%), which
    deducts some items (e.g. pension obligations due after 15 years, cash,
    certain leases). The data needed for those deductions is not in the file.

Usage:
    python -m src.build_finance_panel
"""

from __future__ import annotations

import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd

from src.jsonstat import read_jsonstat2_file
from src.municipalities import expected_units

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw" / "samband"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
POPULATION_FILE = PROCESSED_DIR / "population_features.csv"
CPI_RAW_DIR = PROJECT_ROOT / "data" / "raw" / "hagstofa" / "VIS01000"
PRICE_BASE_YEAR = 2025

PIVOT_FILE_NAME = "arsreikningar_pivot.xlsx"
START_YEAR = 2011
PARTS = {"A_hluti": "A", "A_og_B_hluti": "AB"}
BALANCE_TOLERANCE = 0.005  # relative gap between assets and liabilities + equity

_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

_COLUMN_NAMES = {
    "Ar": "year",
    "Svnr": "unit_code",
    "Sveitarfelag": "municipality_label",
    "Hluti": "part",
    "Yfirlit": "statement",
    "Flokkur_2": "group",
    "Flokkur_1": "subgroup",
    "Lykill": "item_key",
    "Tegund": "item",
    "SumOfGildi": "value",
}


def latest_pivot_file(raw_dir: Path = RAW_DIR) -> Path:
    """Return the pivot workbook from the most recent dated download folder."""
    files = sorted(raw_dir.glob(f"*/{PIVOT_FILE_NAME}"))
    if not files:
        raise FileNotFoundError(f"No {PIVOT_FILE_NAME} under {raw_dir}; run python -m src.fetch_finance")
    return files[-1]


def read_pivot_cache(path: Path) -> pd.DataFrame:
    """Read all records of the (single) pivot cache of an .xlsx file.

    Records reference shared items by index (<x v="i"/>) or hold the value
    inline (<s>, <n>, <m> for missing).
    """
    with zipfile.ZipFile(path) as zf:
        definition = ET.fromstring(zf.read("xl/pivotCache/pivotCacheDefinition1.xml"))
        fields: list[tuple[str, list[str | None]]] = []
        for cache_field in definition.iter(_NS + "cacheField"):
            shared = cache_field.find(_NS + "sharedItems")
            items = [item.get("v") for item in shared] if shared is not None else []
            fields.append((cache_field.get("name"), items))

        rows = []
        with zf.open("xl/pivotCache/pivotCacheRecords1.xml") as handle:
            for _, element in ET.iterparse(handle):
                if element.tag != _NS + "r":
                    continue
                values = []
                for i, cell in enumerate(element):
                    kind = cell.tag[len(_NS):]
                    raw = cell.get("v")
                    if kind == "x":
                        values.append(fields[i][1][int(raw)])
                    elif kind == "n":
                        values.append(float(raw))
                    elif kind == "m":
                        values.append(None)
                    else:
                        values.append(raw)
                rows.append(values)
                element.clear()
    return pd.DataFrame(rows, columns=[name for name, _ in fields])


def tidy_records(records: pd.DataFrame, start_year: int = START_YEAR) -> pd.DataFrame:
    """Rename to English column names, split the municipality label, filter years."""
    df = records.rename(columns=_COLUMN_NAMES)
    df["year"] = df["year"].astype(int)
    df = df[df["year"] >= start_year].copy()
    split = df["municipality_label"].str.split(" ", n=1, expand=True)
    df["municipality_code"], df["municipality"] = split[0], split[1]
    df["part"] = df["part"].map(PARTS)
    if df["part"].isna().any():
        raise ValueError("Unknown value in Hluti (part)")
    columns = ["year", "municipality_code", "municipality", "unit_code", "part",
               "statement", "group", "subgroup", "item_key", "item", "value"]
    return df[columns].sort_values(columns[:5] + ["item_key"]).reset_index(drop=True)


def check_units(long: pd.DataFrame) -> pd.DataFrame:
    """Compare reporting units present with those expected (src/municipalities.py).

    Returns one row per municipality x year with the missing and unexpected units.
    Municipality-years with no data at all are included with all units missing.
    """
    codes = long[["municipality_code", "municipality"]].drop_duplicates()
    years = range(long["year"].min(), long["year"].max() + 1)
    present = long.groupby(["municipality_code", "year"])["unit_code"].agg(lambda s: set(s.dropna()))
    rows = []
    for code in codes["municipality_code"]:
        for year in years:
            expected = expected_units(code, year)
            got = present.get((code, year), set())
            rows.append({
                "municipality_code": code,
                "year": year,
                "missing_units": ",".join(sorted(expected - got)),
                "unexpected_units": ",".join(sorted(got - expected)),
                "has_data": bool(got),
            })
    return pd.DataFrame(rows)


def _sum(long: pd.DataFrame, mask: pd.Series) -> pd.Series:
    return long[mask].groupby(["municipality_code", "year", "part"])["value"].sum(min_count=1)


def build_panel(long: pd.DataFrame, population: pd.DataFrame | None = None) -> pd.DataFrame:
    """Aggregate line items to one row per municipality x year x part."""
    balance = long["statement"] == "Efnahagsreikningur"
    income = long["statement"] == "Rekstrarreikningur"
    sub = long["subgroup"]
    item = long["item"]

    panel = pd.DataFrame({
        "revenue": _sum(long, income & (sub == "Tekjur")),
        "operating_result": _sum(long, income & (sub == "Rekstrarniðurstaða")),
        "assets": _sum(long, balance & (long["group"] == "Eignir")),
        "equity": _sum(long, balance & (sub == "Eigið fé")),
        "long_term_debt": _sum(long, balance & (sub == "Langtímaskuldir")),
        "short_term_debt": _sum(long, balance & (sub == "Skammtímaskuldir")),
        "obligations": _sum(long, balance & (sub == "Skuldbindingar")),
        "pension_obligation": _sum(long, balance & (item == "Lífeyrisskuldbinding")),
        # Cash is reported as its own line only from 2012 (NaN for 2011).
        "cash": _sum(long, balance & (item == "Handbært fé")),
    })
    debt_columns = ["long_term_debt", "short_term_debt", "obligations"]
    panel[debt_columns] = panel[debt_columns].fillna(0.0)
    panel["total_liabilities"] = panel[debt_columns].sum(axis=1)
    panel["debt_ratio"] = panel["total_liabilities"] / panel["revenue"]
    panel["operating_margin"] = panel["operating_result"] / panel["revenue"]
    gap = panel["assets"] - panel["total_liabilities"] - panel["equity"]
    panel["balance_gap_share"] = gap / panel["assets"]
    panel = panel.reset_index()

    names = long[["municipality_code", "municipality"]].drop_duplicates()
    panel = panel.merge(names, on="municipality_code", how="left")

    units = check_units(long)
    panel = panel.merge(units.drop(columns="has_data"), on=["municipality_code", "year"], how="left")
    panel["quality_flag"] = _quality_flags(panel)

    if population is not None:
        panel = add_per_capita(panel, population)

    first = ["municipality_code", "municipality", "year", "part"]
    return panel[first + [c for c in panel.columns if c not in first]].sort_values(first).reset_index(drop=True)


def _quality_flags(panel: pd.DataFrame) -> pd.Series:
    flags = []
    for _, row in panel.iterrows():
        notes = []
        if row["missing_units"]:
            notes.append(f"missing_units:{row['missing_units']}")
        if row["unexpected_units"]:
            notes.append(f"unexpected_units:{row['unexpected_units']}")
        if abs(row["balance_gap_share"]) > BALANCE_TOLERANCE:
            notes.append("balance_sheet_does_not_balance")
        flags.append(";".join(notes))
    return pd.Series(flags, index=panel.index)


def add_per_capita(panel: pd.DataFrame, population: pd.DataFrame) -> pd.DataFrame:
    """Add population and per-capita amounts.

    Accounts are at 31 December of year t; population is at 1 January, so
    accounts for year t are matched with population on 1 January t+1.
    The observed population is used (for Grindavík the registered count, not
    the frozen 2023 profile), because per-capita debt must divide by the
    people actually registered.
    """
    column = "population_observed" if "population_observed" in population else "population"
    pop = population[["municipality_code", "year", column]].rename(columns={column: "population_next_jan1"})
    pop = pop.assign(year=pop["year"] - 1)
    out = panel.merge(pop, on=["municipality_code", "year"], how="left")
    thousands_to_isk = 1000.0
    for name in ["total_liabilities", "revenue", "long_term_debt"]:
        out[f"{name}_per_capita_isk"] = out[name] * thousands_to_isk / out["population_next_jan1"]
    return out


def load_cpi(raw_dir: Path = CPI_RAW_DIR) -> pd.DataFrame:
    """Annual CPI from the latest VIS01000 download.

    Returns one row per complete year with
    `cpi_annual_mean` (mean of the 12 monthly values) and `cpi_december`.
    Incomplete years are dropped.
    """
    files = sorted(raw_dir.glob("VIS01000_cpi_index_*.json"))
    files = [f for f in files if not f.name.endswith(".query.json")]
    if not files:
        raise FileNotFoundError(f"No CPI file under {raw_dir}; run python -m src.fetch_cpi")
    monthly = read_jsonstat2_file(files[-1])
    month_column = "Mánuður"  # codes like "2025M12"
    monthly = monthly.assign(
        year=monthly[month_column].str[:4].astype(int),
        month=monthly[month_column].str[5:].astype(int),
    ).dropna(subset=["value"])
    grouped = monthly.groupby("year")
    annual = pd.DataFrame({
        "n_months": grouped["month"].nunique(),
        "cpi_annual_mean": grouped["value"].mean(),
        "cpi_december": monthly[monthly["month"] == 12].set_index("year")["value"],
    })
    return annual[annual["n_months"] == 12].drop(columns="n_months").reset_index()


# Balance-sheet amounts are stocks at 31 December -> December CPI.
# Income-statement amounts are flows over the year -> annual mean CPI.
STOCK_COLUMNS = ["total_liabilities", "long_term_debt", "total_liabilities_per_capita_isk",
                 "long_term_debt_per_capita_isk"]
FLOW_COLUMNS = ["revenue", "operating_result", "revenue_per_capita_isk"]


def add_real_values(panel: pd.DataFrame, cpi: pd.DataFrame, base_year: int = PRICE_BASE_YEAR) -> pd.DataFrame:
    """Add `<column>_real` at constant prices of `base_year`.

    Stocks are deflated with December CPI (value of year t-December in
    base-year-December prices); flows with the annual mean CPI. Ratios such
    as debt_ratio need no deflation.
    """
    base = cpi.set_index("year").loc[base_year]
    out = panel.merge(cpi, on="year", how="left")
    stock_factor = base["cpi_december"] / out["cpi_december"]
    flow_factor = base["cpi_annual_mean"] / out["cpi_annual_mean"]
    for column in STOCK_COLUMNS:
        if column in out:
            out[f"{column}_real"] = out[column] * stock_factor
    for column in FLOW_COLUMNS:
        if column in out:
            out[f"{column}_real"] = out[column] * flow_factor
    return out.drop(columns=["cpi_annual_mean", "cpi_december"])


def main() -> None:
    path = latest_pivot_file()
    print(f"reading {path}")
    long = tidy_records(read_pivot_cache(path))
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    long.to_csv(PROCESSED_DIR / "finance_long.csv.gz", index=False)

    population = pd.read_csv(POPULATION_FILE, dtype={"municipality_code": str}) if POPULATION_FILE.exists() else None
    panel = build_panel(long, population)
    panel = add_real_values(panel, load_cpi())
    panel.to_csv(PROCESSED_DIR / "finance_panel.csv", index=False)

    flagged = panel[panel["quality_flag"] != ""]
    print(f"finance_long: {len(long):,} rows; finance_panel: {len(panel):,} rows "
          f"({panel['municipality_code'].nunique()} municipalities, {panel['year'].min()}-{panel['year'].max()})")
    missing = check_units(long)
    print("municipality-years with no data:")
    print(missing.loc[~missing["has_data"], ["municipality_code", "year"]].to_string(index=False))
    print("flagged rows:")
    print(flagged[["municipality_code", "municipality", "year", "part", "quality_flag"]].to_string(index=False))


if __name__ == "__main__":
    main()
