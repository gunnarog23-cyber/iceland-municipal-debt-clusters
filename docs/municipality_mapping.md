# Mapping municipalities to current boundaries

## How it is done

Population data comes from Statistics Iceland table **MAN04208**
(population by sex, municipality, age and citizenship, 1 January 1998–2026).
Like the sibling table MAN02005 ("Sveitarfélagaskipan 1. janúar 2026"), it lists
only the **62 municipalities that exist today**. Statistics Iceland has already
summed the population of former municipalities into the municipality they
later became part of, for every year back to 1998.

So for population **no mapping is done in this project's code**: the 4-digit
municipality code (`municipality_code`) of the current municipality is used as
the key for every year. The finance data (Samband) uses the same 62 codes and
identical names (checked 2026-12-07), so the two join on `municipality_code`.

> The table title of MAN04208 does not state the boundary year explicitly.
> That it uses current boundaries is inferred from its municipality list being
> identical to MAN02005 (which states 1 January 2026), and is supported by the
> municipal sums matching the national resident totals for every year (see below).

## Mergers since 2011 (for joining financial data)

**Verified 2026-12-07.** Sources: (1) Samband's annual-accounts file, where each
record carries both the reporting unit's own code (`Svnr`) and the current
municipality it belongs to; (2) Statistics Iceland table MAN09000 (all
historical municipality codes and names). The list is kept in code in
`src/municipalities.py`, and `src/build_finance_panel.py` checks every
municipality-year against it: the data contains no unit that the list does not
expect.

"First joint year" is the first financial year reported only by the merged
unit, read from the data, not the legal merger date.

| First joint year | Former municipalities (code) | Current municipality (code) |
|---|---|---|
| 2012 | Bæjarhreppur, Strandasýsla (4908) joins Húnaþing vestra (5508) | Húnaþing vestra (5508) |
| 2013 | Sveitarfélagið Álftanes (1603) joins Garðabær (1300) | Garðabær (1300) |
| 2018 | Sandgerðisbær (2503), Sveitarfélagið Garður (2504) | Suðurnesjabær (2510) |
| 2018 | Breiðdalshreppur (7613) joins Fjarðabyggð (7300) | Fjarðabyggð (7300) |
| 2020 | Seyðisfjarðarkaupstaður (7000), Borgarfjarðarhreppur (7509), Djúpavogshreppur (7617), Fljótsdalshérað (7620) | Múlaþing (7400) |
| 2022 | Helgafellssveit (3710), Stykkishólmsbær (3711) | Sveitarfélagið Stykkishólmur (3716) |
| 2022 | Blönduósbær (5604), Húnavatnshreppur (5612) | Húnabyggð (5613) |
| 2022 | Sveitarfélagið Skagafjörður (5200), Akrahreppur (5706) | Skagafjörður (5716) |
| 2022 | Skútustaðahreppur (6607), Þingeyjarsveit (6612) | Þingeyjarsveit (6613) |
| 2022 | Svalbarðshreppur (6706), Langanesbyggð (6709) | Langanesbyggð (6710) |
| 2024 | Skagabyggð (5611) joins Húnabyggð | Húnabyggð (5613) |
| 2024 | Tálknafjarðarhreppur (4604), Vesturbyggð (4607) | Vesturbyggð (4604) |

Corrections to the earlier, unverified list: Bæjarhreppur → Húnaþing vestra
(2012) was missing; former codes added. Note that **code 4604 changed meaning**:
it was Tálknafjarðarhreppur until 2023 and is the merged Vesturbyggð from 2024.

Samband has already summed former units into the current municipality for
every year, so the finance data needs no re-mapping in code, only the check.
Summing former municipalities' accounts does not remove claims between them;
for these small units the effect should be negligible but it is not measured.

## Known caveats

- **2024 change of method.** Statistics Iceland changed how residence is
  determined in 2024; earlier figures overstated population, mostly foreign
  citizens. **Checked 2026-12-07: MAN04208 already uses the new method back
  to 2011.** Its national sum equals MAN90004 `RES` (residents) exactly for
  every year 2011–2024, and 836 of 868 municipality-years match (4 differ by
  ±1; the rest are the boundary issue below). MAN90004 `TOTAL` is the old,
  overstated figure (e.g. Reykjavík 2020: 131,136 old vs 126,549 new).
- **MAN90004 uses older boundaries:** Tálknafjörður (4604) and Vesturbyggð
  (4607) are separate, as are 5611 and 5613. To use it, map 4607→4604 and
  5611→5613. Its male/female split for 2024 looks wrong (national women drop
  by ~16,000 from 2023); use only its totals (T).
- **Grindavík (2300).** Evacuated in November 2023. Registered residence and
  actual residence diverge from 2024 onward. *Decision (2026-12-07):* in
  `population_features_adjusted.csv` all of Grindavík's features for
  2024–2026 are set to its 2023 values (`profile_override_year = 2023`);
  the real count is kept in `population_observed`. The growth columns
  (`growth_1y`, `growth_5y_annualised`, `foreign_share_change_5y_pp`) are set
  to NaN for those years, since a fixed profile has no growth. The unadjusted table is
  kept as well. Grindavík is still expected to be an outlier.
- **Mýrdalshreppur (8508).** About 63% foreign citizens in 2026. Treated as a real
  feature of the municipality and kept unchanged (decision 2026-12-07).
- **Timing.** Population is 1 January. Annual accounts are 31 December, so
  population on 1 January of year t+1 is the natural match for accounts of year t.
