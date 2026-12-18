"""Build tidy population tables and per-municipality-year features.

Input : data/raw/hagstofa/MAN04208/MAN04208_<year>.json  (JSON-stat 2.0)
Output: data/processed/population_long.csv.gz              tidy counts (one row per cell)
        data/processed/population_features.csv             one row per municipality-year, as observed
        data/processed/population_features_adjusted.csv    same, with profile overrides (see below)

Population is measured on 1 January of `year` (Statistics Iceland convention).
All municipalities are on current boundaries (see docs/municipality_mapping.md).

Usage:
    python -m src.build_population_features
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.jsonstat import read_jsonstat2_file

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw" / "hagstofa" / "MAN04208"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

TOTAL_AGE = "999"
TOTAL_SEX = "0"
TOTAL_CITIZENSHIP = "Tot"
FOREIGN_CITIZENSHIP = "Erl"

# Age bands chosen to match municipal service responsibilities in Iceland:
# 0-5 preschool, 6-15 compulsory school, 16-19 upper secondary (state-run),
# 20-66 working age, 67+ pension age (67 is the general pension age).
AGE_BANDS: dict[str, tuple[int, int]] = {
    "0_5": (0, 5),
    "6_15": (6, 15),
    "16_19": (16, 19),
    "20_66": (20, 66),
    "67_plus": (67, 200),
    "80_plus": (80, 200),  # overlaps 67_plus on purpose: proxy for care needs
}

# First digit of the municipality code gives the region (Statistics Iceland convention).
REGION_BY_PREFIX = {
    "0": "Capital region",
    "1": "Capital region",
    "2": "Southern Peninsula",
    "3": "West",
    "4": "Westfjords",
    "5": "Northwest",
    "6": "Northeast",
    "7": "East",
    "8": "South",
}


def load_long(raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    """Read every yearly raw file into one tidy long table of counts."""
    files = sorted(p for p in raw_dir.glob("MAN04208_*.json") if p.stem.split("_")[-1].isdigit())
    if not files:
        raise FileNotFoundError(f"No raw files in {raw_dir}. Run `python -m src.fetch_population` first.")
    frames = [read_jsonstat2_file(p) for p in files]
    long = pd.concat(frames, ignore_index=True)
    long = long.rename(
        columns={
            "Sveitarfélag": "municipality_code",
            "Ríkisfang": "citizenship",
            "Aldur": "age",
            "Ár": "year",
            "Kyn": "sex",
            "value": "population",
        }
    )
    long["year"] = long["year"].astype(int)
    # Keep municipalities only (drop the national total, coded non-numerically).
    long = long[long["municipality_code"].str.fullmatch(r"\d{4}")].copy()
    long["population"] = long["population"].fillna(0).astype(int)
    return long


# Profile overrides: (municipality_code, reference_year, first_affected_year).
# Grindavík (2300) was evacuated in November 2023 because of volcanic activity.
# From 2024 its registered population no longer describes the community the
# municipality serves, so its 2023 profile is carried forward in the adjusted
# table. It remains an outlier either way and is flagged.
PROFILE_OVERRIDES: list[tuple[str, int, int]] = [("2300", 2023, 2024)]

# Columns that are not overridden: identifiers and the observed population.
_ID_COLUMNS = ["municipality_code", "municipality", "region", "year"]

# A profile held fixed has no meaningful growth, so these are set to NaN where overridden.
_GROWTH_COLUMNS = ["growth_1y", "growth_5y_annualised", "foreign_share_change_5y_pp"]


def apply_profile_overrides(
    features: pd.DataFrame, overrides: list[tuple[str, int, int]] = PROFILE_OVERRIDES
) -> pd.DataFrame:
    """Return a copy where every feature of an overridden municipality-year is
    replaced by its value in the reference year, except the growth columns,
    which are set to NaN.

    `population_observed` keeps the real count; `profile_override_year` records
    which reference year was used (NaN where nothing was changed).
    """
    adjusted = features.copy()
    adjusted["population_observed"] = adjusted["population"]
    adjusted["profile_override_year"] = np.nan
    feature_cols = [c for c in features.columns if c not in _ID_COLUMNS]
    for code, ref_year, first_year in overrides:
        ref = features[(features["municipality_code"] == code) & (features["year"] == ref_year)]
        if len(ref) != 1:
            raise ValueError(f"No unique reference row for {code} in {ref_year}")
        mask = (adjusted["municipality_code"] == code) & (adjusted["year"] >= first_year)
        adjusted.loc[mask, feature_cols] = ref[feature_cols].to_numpy().repeat(mask.sum(), axis=0)
        adjusted.loc[mask, _GROWTH_COLUMNS] = np.nan
        adjusted.loc[mask, "profile_override_year"] = ref_year
    return adjusted


def municipality_names(raw_dir: Path = RAW_DIR) -> pd.Series:
    """Map municipality code -> name, from the newest metadata snapshot."""
    # Exclude the `.query.json` sidecars, which also match the glob and sort last.
    snapshots = [p for p in raw_dir.glob("MAN04208_metadata_*.json") if not p.name.endswith(".query.json")]
    snapshot = sorted(snapshots)[-1]
    metadata = json.loads(snapshot.read_text(encoding="utf-8"))
    var = next(v for v in metadata["variables"] if v["code"] == "Sveitarfélag")
    return pd.Series(dict(zip(var["values"], var["valueTexts"])), name="municipality")


def _median_from_single_ages(ages: np.ndarray, counts: np.ndarray) -> float:
    """Median age, linearly interpolated within the median single-year age group."""
    total = counts.sum()
    if total == 0:
        return np.nan
    order = np.argsort(ages)
    ages, counts = ages[order], counts[order]
    cumulative = np.cumsum(counts)
    i = int(np.searchsorted(cumulative, total / 2))
    before = cumulative[i - 1] if i > 0 else 0
    return float(ages[i] + (total / 2 - before) / counts[i])


def check_consistency(long: pd.DataFrame) -> None:
    """Sanity checks: totals equal sums of their parts."""
    base = long[(long["sex"] == TOTAL_SEX) & (long["citizenship"] == TOTAL_CITIZENSHIP)]
    by_age = base[base["age"] != TOTAL_AGE].groupby(["municipality_code", "year"])["population"].sum()
    total = base[base["age"] == TOTAL_AGE].set_index(["municipality_code", "year"])["population"]
    diff = (by_age - total).abs()
    if diff.max() > 0:
        print(f"[warn] age groups do not sum to total for {int((diff > 0).sum())} municipality-years")

    tot = long[(long["age"] == TOTAL_AGE) & (long["sex"] == TOTAL_SEX)]
    wide = tot.pivot_table(index=["municipality_code", "year"], columns="citizenship", values="population")
    cdiff = (wide["IS"] + wide["Erl"] - wide["Tot"]).abs()
    if cdiff.max() > 0:
        print(f"[warn] citizenship groups do not sum to total for {int((cdiff > 0).sum())} municipality-years")


def build_features(long: pd.DataFrame, names: pd.Series | None = None) -> pd.DataFrame:
    keys = ["municipality_code", "year"]
    totals = long[long["age"] == TOTAL_AGE]

    pop = totals[(totals["sex"] == TOTAL_SEX) & (totals["citizenship"] == TOTAL_CITIZENSHIP)]
    features = pop.set_index(keys)[["population"]]

    foreign = totals[(totals["sex"] == TOTAL_SEX) & (totals["citizenship"] == FOREIGN_CITIZENSHIP)]
    features["foreign_citizens"] = foreign.set_index(keys)["population"]
    features["foreign_share"] = features["foreign_citizens"] / features["population"]

    by_sex = totals[totals["citizenship"] == TOTAL_CITIZENSHIP].pivot_table(index=keys, columns="sex", values="population")
    features["men_per_100_women"] = 100 * by_sex["1"] / by_sex["2"]

    ages = long[
        (long["age"] != TOTAL_AGE) & (long["sex"] == TOTAL_SEX) & (long["citizenship"] == TOTAL_CITIZENSHIP)
    ].copy()
    ages["age"] = ages["age"].astype(int)
    for band, (lo, hi) in AGE_BANDS.items():
        in_band = ages[ages["age"].between(lo, hi)].groupby(keys)["population"].sum()
        features[f"share_{band}"] = in_band / features["population"]

    young = features["share_0_5"] + features["share_6_15"]
    features["dependency_ratio"] = (young + features["share_67_plus"]) / (
        features["share_16_19"] + features["share_20_66"]
    )

    stats = ages.groupby(keys).apply(
        lambda g: pd.Series(
            {
                "mean_age": np.average(g["age"], weights=g["population"]) if g["population"].sum() else np.nan,
                "median_age": _median_from_single_ages(g["age"].to_numpy(), g["population"].to_numpy()),
            }
        ),
        include_groups=False,
    )
    features = features.join(stats)

    # Time-based features, computed within each municipality.
    features = features.sort_index()
    grouped = features.groupby(level="municipality_code")
    features["log_population"] = np.log(features["population"])
    features["growth_1y"] = grouped["population"].pct_change(1, fill_method=None)
    features["growth_5y_annualised"] = (
        features["population"] / grouped["population"].shift(5)
    ) ** (1 / 5) - 1
    features["foreign_share_change_5y_pp"] = 100 * (features["foreign_share"] - grouped["foreign_share"].shift(5))

    features = features.reset_index()
    names = municipality_names() if names is None else names
    features.insert(1, "municipality", features["municipality_code"].map(names))
    features.insert(2, "region", features["municipality_code"].str[0].map(REGION_BY_PREFIX))
    return features


def main() -> None:
    long = load_long()
    check_consistency(long)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    long.to_csv(PROCESSED_DIR / "population_long.csv.gz", index=False)
    features = build_features(long)
    features.to_csv(PROCESSED_DIR / "population_features.csv", index=False, float_format="%.6f")
    adjusted = apply_profile_overrides(features)
    adjusted.to_csv(PROCESSED_DIR / "population_features_adjusted.csv", index=False, float_format="%.6f")
    print(
        f"[done] {features['municipality_code'].nunique()} municipalities, "
        f"years {features['year'].min()}-{features['year'].max()}, {len(features)} rows"
    )


if __name__ == "__main__":
    main()
