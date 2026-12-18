# Municipal finance data

Checked 2026-12-07.

## Sources

| Source | Per municipality? | Years | A / A+B | Format | Used |
|---|---|---|---|---|---|
| **Samband íslenskra sveitarfélaga**, [Ársreikningar](https://www.samband.is/arsreikningar): `Net_Ársreikningar_Pivot.xlsx` | Yes, 62 current municipalities, plus the code of each former municipality | 2002–2025 | Both (`Hluti` = `A_hluti`, `A_og_B_hluti`) | Excel pivot table; full data in its pivot cache | **Main source** |
| Samband, `Net_Sundurliðun_aðalsjóðs(.xlsx / _kr_á_íbúa)` | Yes | not yet inspected | General fund (aðalsjóður) only, a subset of A-hluti | Excel pivot | Downloaded, not used yet (spending by service area) |
| Statistics Iceland, `Efnahagur/fjaropinber/fjarmal_sveitarf` (THJ05311–THJ05381) | **No**: national totals for the municipal sector | 1998–2025 | National-accounts definition (not A/B) | PxWeb | Not usable for the panel |
| Eftirlitsnefnd með fjármálum sveitarfélaga (EFS), [annual reports](https://www.stjornarradid.is/verkefni/sveitarstjornir-og-byggdamal/sveitarstjornarmal/fjarmal-sveitarfelaga/eftirlitsnefnd-med-fjarmalum-sveitarfelaga/) | Yes, tables at the end of each report (A-hluti in section 5, A+B in section 6 of the 2024 report) | reports for 2010–2023 accounts | Both | PDF | Not used yet. Only source of the statutory *skuldaviðmið*; could validate or add it |

Samband's file is built from the same annual accounts the EFS reports use
(the association collects them together with Statistics Iceland). Its
connection string shows it is an export of Samband's internal Access database
(`Qry_Arsreikningar`). The file has no documented revision policy: the
download is stored by date in `data/raw/samband/<date>/` with URL, time,
`Last-Modified` and SHA-256 so results can be traced to the exact file
(the first download had `Last-Modified: 9 July 2026`).

## A-hluti and B-hluti

Local Government Act 138/2011, art. 60 (in force 1 January 2012):

- **A-hluti**: the general fund (aðalsjóður) and other funds and institutions
  financed wholly or partly by tax revenue.
- **B-hluti**: institutions, companies and other units at least 50% owned by
  the municipality and run as financially independent units (e.g. utilities,
  harbours, social housing).

Art. 64: the 150% ceiling applies to total debts and obligations of
**A- and B-hluti together** relative to regular revenue.

**Does every municipality have a B-hluti?** Every municipality must split its
accounts, but not every one owns B-hluti units. In the data, A+B liabilities
equal A-hluti liabilities in 52 of 924 municipality-years (2011–2025):
Tjörneshreppur (13 years), Eyja- og Miklaholtshreppur (12), Hörgársveit (10),
Árneshreppur (7), Hvalfjarðarsveit (6), Kjósarhreppur (4). For the rest,
B-hluti changes total liabilities by anything from −54% (Kaldrananeshreppur,
2024, where A owes its own B units) to +256% (Kjósarhreppur, 2024), and
+158% in Reykjavík (2024; mainly Orkuveita Reykjavíkur).

**Choice for this project (2026-12-07, project owner):** A-hluti is the main
definition; A+B is used as a sensitivity analysis. See
[analysis_decisions.md](analysis_decisions.md). The panel contains both parts
in column `part` (`A`, `AB`).

## Measures in `finance_panel.csv`

Amounts in **thousands of ISK at current prices**, except per-capita columns
(ISK) and columns ending in `_real`, which are at **constant 2025 prices**.

| Column | Definition |
|---|---|
| `revenue` | Total revenue (Tekjur): local income tax, property tax, Equalisation Fund, service and other income |
| `total_liabilities` | Long-term debt + short-term debt + obligations (pension and other) = "heildarskuldir og skuldbindingar" |
| `debt_ratio` | `total_liabilities / revenue` = **skuldahlutfall** |
| `operating_result`, `operating_margin` | Rekstrarniðurstaða, and as a share of revenue |
| `pension_obligation`, `cash` | Single lines (cash only from 2012) |
| `population_next_jan1` | Population 1 January t+1 (accounts are 31 December t) |
| `*_per_capita_isk` | Amount in ISK per inhabitant |
| `missing_units`, `quality_flag` | Data-quality checks, see below |
| `*_real` | Same amount at 2025 prices (see below) |

### Deflation

CPI from Statistics Iceland table VIS01000 (headline CPI incl. housing,
1988=100, monthly), fetched by `src/fetch_cpi.py`. Two deflators, because the
amounts are of two kinds:

- **Stocks** (balance sheet at 31 December: liabilities, debt per capita):
  December CPI. Real value = value × CPI(Dec 2025) / CPI(Dec t).
- **Flows** (income statement over the year: revenue, operating result):
  annual mean of the monthly CPI. Real value = value × mean(2025) / mean(t).

`debt_ratio` is a ratio of two amounts in the same year's prices, so it is
not deflated. The headline CPI includes housing costs, which rose faster than
other prices in parts of the period; it is the standard measure for
indexation in Iceland, so it is used here.

**Skuldahlutfall is not skuldaviðmið.** The statutory measure deducts e.g.
pension obligations due after 15 years, cash and some lease obligations, and
the inputs for that are not in the file. Example, Reykjavík 2024: our
skuldahlutfall is 105% (A) and 189% (A+B); the city reports skuldaviðmið of
77% (A) and 104% (A+B)
([reykjavik.is](https://reykjavik.is/frettir/2025/vidsnuningur-i-rekstri-reykjavikurborgar-rumir-14-milljardar)).
The same source reports an A-hluti operating result of 4.7 bn ISK, which
matches the panel (4,745,727 thousand ISK).

Accounting changed format in 2012: before 2012 only subtotals exist (e.g. one
line for long-term debt); from 2012 lines are detailed. Subtotals are
consistent, so totals are comparable across the break.

## Gaps and anomalies

| What | Effect | Handling |
|---|---|---|
| Skorradalshreppur (3506): no data for 2011, 2014–2018 | Gaps in its series | Left missing. Small municipality (~60 residents) |
| Stykkishólmur (3716), 2017: Helgafellssveit (3710) missing | Understated by a very small unit | Flagged `missing_units:3710` |
| Tjörneshreppur (6611), 2012: assets ≠ liabilities + equity (equity 559,361 vs assets 286,130 thousand ISK) | Source error | Flagged `balance_sheet_does_not_balance`; treat as missing |
| Tjörneshreppur 2025: revenue 316,173 vs 81,942 in 2024 | Not verified | Check before use |
| Grindavík 2024–2025 | Per-capita values explode (population 819 in 2026) | Use `debt_ratio`, not per capita, or exclude (see analysis_decisions.md) |
| Current-price columns | Include inflation (high in 2022–2023) | Use the `_real` columns to compare levels over time |
