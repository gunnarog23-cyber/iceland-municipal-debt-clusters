"""Former municipalities (since 2011) and the current municipality they belong to.

Verified on 2026-12-07 against two independent sources:

1. Samband íslenskra sveitarfélaga, Net_Ársreikningar_Pivot.xlsx: every record
   carries both the reporting unit's own number (`Svnr`) and the current
   municipality it is assigned to (`Sveitarfelag`). The years in which each
   `Svnr` appears give the first year of joint accounts.
2. Statistics Iceland table MAN09000 (population by municipality 1 Dec
   1997-2022, all historical municipalities): names of the former codes.

Only mergers that affect 2011 onwards are listed (2011 is kept so that a
change from 2011 to 2012 can be computed). Earlier mergers are already folded
into the current municipality in both the population and the finance data.

`first_joint_year` is the first financial year for which only the merged unit
reports. It is taken from the data, not from the legal merger date: e.g.
Múlaþing formally came into being in October 2020, but the 2020 accounts are
reported for Múlaþing as a whole.

Note: code 4604 was Tálknafjarðarhreppur until 2023. Since the 2024 merger the
merged municipality is called Vesturbyggð and uses code 4604, while the former
Vesturbyggð had code 4607.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Unit:
    """A reporting unit (`Svnr`) and the years it reports separately."""

    code: str
    name: str
    current_code: str
    first_year: int | None = None  # None: reports from before 2011
    last_year: int | None = None  # None: still reports

    def active(self, year: int) -> bool:
        return (self.first_year is None or year >= self.first_year) and (
            self.last_year is None or year <= self.last_year
        )


# Units of current municipalities that changed since 2011. All other current
# municipalities report under their own code in every year.
CHANGED_UNITS: list[Unit] = [
    # Garðabær (1300): merged with Álftanes from 2013
    Unit("1300", "Garðabær", "1300"),
    Unit("1603", "Sveitarfélagið Álftanes", "1300", last_year=2012),
    # Suðurnesjabær (2510) from 2018
    Unit("2503", "Sandgerðisbær", "2510", last_year=2017),
    Unit("2504", "Sveitarfélagið Garður", "2510", last_year=2017),
    Unit("2510", "Suðurnesjabær", "2510", first_year=2018),
    # Sveitarfélagið Stykkishólmur (3716) from 2022
    Unit("3710", "Helgafellssveit", "3716", last_year=2021),
    Unit("3711", "Stykkishólmsbær", "3716", last_year=2021),
    Unit("3716", "Sveitarfélagið Stykkishólmur", "3716", first_year=2022),
    # Vesturbyggð (4604) from 2024
    Unit("4604", "Tálknafjarðarhreppur (to 2023), Vesturbyggð (from 2024)", "4604"),
    Unit("4607", "Vesturbyggð (to 2023)", "4604", last_year=2023),
    # Húnaþing vestra (5508): Bæjarhreppur joined from 2012
    Unit("4908", "Bæjarhreppur (Strandasýslu)", "5508", last_year=2011),
    Unit("5508", "Húnaþing vestra", "5508"),
    # Húnabyggð (5613) from 2022, Skagabyggð joined from 2024
    Unit("5604", "Blönduósbær", "5613", last_year=2021),
    Unit("5612", "Húnavatnshreppur", "5613", last_year=2021),
    Unit("5611", "Skagabyggð", "5613", last_year=2023),
    Unit("5613", "Húnabyggð", "5613", first_year=2022),
    # Skagafjörður (5716) from 2022
    Unit("5200", "Sveitarfélagið Skagafjörður", "5716", last_year=2021),
    Unit("5706", "Akrahreppur", "5716", last_year=2021),
    Unit("5716", "Skagafjörður", "5716", first_year=2022),
    # Þingeyjarsveit (6613) from 2022
    Unit("6607", "Skútustaðahreppur", "6613", last_year=2021),
    Unit("6612", "Þingeyjarsveit (before 2022)", "6613", last_year=2021),
    Unit("6613", "Þingeyjarsveit", "6613", first_year=2022),
    # Langanesbyggð (6710) from 2022
    Unit("6706", "Svalbarðshreppur", "6710", last_year=2021),
    Unit("6709", "Langanesbyggð (before 2022)", "6710", last_year=2021),
    Unit("6710", "Langanesbyggð", "6710", first_year=2022),
    # Fjarðabyggð (7300): Breiðdalshreppur joined from 2018
    Unit("7300", "Fjarðabyggð", "7300"),
    Unit("7613", "Breiðdalshreppur", "7300", last_year=2017),
    # Múlaþing (7400) from 2020
    Unit("7000", "Seyðisfjarðarkaupstaður", "7400", last_year=2019),
    Unit("7509", "Borgarfjarðarhreppur", "7400", last_year=2019),
    Unit("7617", "Djúpavogshreppur", "7400", last_year=2019),
    Unit("7620", "Fljótsdalshérað", "7400", last_year=2019),
    Unit("7400", "Múlaþing", "7400", first_year=2020),
]


def expected_units(current_code: str, year: int) -> set[str]:
    """Reporting units that should make up `current_code` in `year`."""
    units = [u for u in CHANGED_UNITS if u.current_code == current_code]
    if not units:
        return {current_code}
    return {u.code for u in units if u.active(year)}
