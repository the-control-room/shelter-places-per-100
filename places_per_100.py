"""Shelter places per 100 inhabitants, country by country.

Every numerator is a figure an official document states (data/shelter_places.csv
names the document and the page). Every denominator is the World Bank's
population for the same year (data/population_worldbank.csv, CC BY 4.0).

The program does one division per row. It does not estimate, project or fill
gaps: a country without an official figure is not in the table.

Usage:
    python places_per_100.py            print the table
    python places_per_100.py --write    also write out/places_per_100.csv and .txt
    python places_per_100.py --plain    the same table without the source column

Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PLACES_CSV = ROOT / "data" / "shelter_places.csv"
POPULATION_CSV = ROOT / "data" / "population_worldbank.csv"
OUT_DIR = ROOT / "out"

# What a row may claim to count. The video compares only "places" rows with
# each other; the other kinds are printed in their own blocks.
KINDS = {
    "places": "Places in shelters, as counted by the state",
    "designated": "South Korea, capacity listed in the government's open shelter file (our sum)",
    "wider": "A wider count the same state also publishes",
    "historic": "United States, fallout spaces identified in existing buildings",
}
KIND_ORDER = ["places", "designated", "wider", "historic"]


@dataclass(frozen=True)
class Row:
    key: str
    iso3: str
    country: str
    year: int
    # Year of the population figure. Same as `year` unless the World Bank has not
    # yet published that year; then the latest published year, named in the table.
    population_year: int
    places: int
    kind: str
    counts: str
    official_percent: float | None
    official_population: int | None
    tolerance: float
    source: str
    page: str
    grade: str


@dataclass(frozen=True)
class Result:
    row: Row
    population: int
    per_100: float
    # Places per 100 using the population the document itself uses, if it gives one.
    per_100_official_population: float | None


def _optional_float(text: str) -> float | None:
    text = text.strip()
    return float(text) if text else None


def _optional_int(text: str) -> int | None:
    text = text.strip()
    return int(text) if text else None


def load_rows(path: Path = PLACES_CSV) -> list[Row]:
    rows: list[Row] = []
    with path.open(newline="", encoding="utf-8") as handle:
        for record in csv.DictReader(handle):
            rows.append(
                Row(
                    key=record["key"].strip(),
                    iso3=record["iso3"].strip(),
                    country=record["country"].strip(),
                    year=int(record["year"]),
                    population_year=int(record["population_year"] or record["year"]),
                    places=int(record["places"]),
                    kind=record["kind"].strip(),
                    counts=record["counts"].strip(),
                    official_percent=_optional_float(record["official_percent"]),
                    official_population=_optional_int(record["official_population"]),
                    tolerance=float(record["tolerance"] or 1.0),
                    source=record["source"].strip(),
                    page=record["page"].strip(),
                    grade=record["grade"].strip(),
                )
            )
    return rows


def load_population(path: Path = POPULATION_CSV) -> dict[tuple[str, int], int]:
    population: dict[tuple[str, int], int] = {}
    with path.open(newline="", encoding="utf-8") as handle:
        for record in csv.DictReader(handle):
            population[(record["iso3"], int(record["year"]))] = int(record["population"])
    return population


def per_100(places: int, population: int) -> float:
    """Places for every 100 inhabitants."""
    if population <= 0:
        raise ValueError("population must be positive")
    if places < 0:
        raise ValueError("places cannot be negative")
    return places / population * 100


def compute(rows: list[Row], population: dict[tuple[str, int], int]) -> list[Result]:
    results = []
    for row in rows:
        try:
            inhabitants = population[(row.iso3, row.population_year)]
        except KeyError:
            raise KeyError(
                f"no population for {row.iso3} in {row.population_year} (row {row.key})"
            ) from None
        own = (
            per_100(row.places, row.official_population)
            if row.official_population is not None
            else None
        )
        results.append(Result(row, inhabitants, per_100(row.places, inhabitants), own))
    return results


def disagreements(results: list[Result]) -> list[str]:
    """Rows where our division and the document's own percentage differ by more
    than the row's tolerance (in percentage points). Empty when all agree."""
    problems = []
    for result in results:
        stated = result.row.official_percent
        if stated is None:
            continue
        ours = (
            result.per_100_official_population
            if result.per_100_official_population is not None
            else result.per_100
        )
        if abs(ours - stated) > result.row.tolerance:
            problems.append(
                f"{result.row.key}: document says {stated:g} per 100, division gives {ours:.1f}"
            )
    return problems


def _number(value: float) -> str:
    return f"{value:.2f}" if value < 10 else f"{value:.0f}"


def render(results: list[Result], sources: bool = True) -> str:
    lines = []
    for kind in KIND_ORDER:
        block = sorted(
            (r for r in results if r.row.kind == kind), key=lambda r: r.per_100, reverse=True
        )
        if not block:
            continue
        lines.append(KINDS[kind])
        lines.append(
            f"  {'country':<16}{'year':>5}{'places':>14}{'population':>14}{'per 100':>9}"
            + ("   source" if sources else "")
        )
        for result in block:
            row = result.row
            note = "" if row.population_year == row.year else f" [population {row.population_year}]"
            lines.append(
                f"  {row.country:<16}{row.year:>5}{row.places:>14,}{result.population:>14,}"
                f"{_number(result.per_100):>9}"
                + (f"   {row.source}, {row.page}{note}" if sources else "")
            )
        lines.append("")
    problems = disagreements(results)
    checked = sum(1 for r in results if r.row.official_percent is not None)
    if problems:
        lines.append("DISAGREES WITH THE DOCUMENT:")
        lines.extend(f"  {problem}" for problem in problems)
    else:
        lines.append(f"{checked} rows state their own percentage; all {checked} match our division.")
    lines.append("Population: World Bank SP.POP.TOTL, CC BY 4.0.")
    return "\n".join(lines)


def write_outputs(results: list[Result], text: str) -> None:
    OUT_DIR.mkdir(exist_ok=True)
    (OUT_DIR / "places_per_100.txt").write_text(text + "\n", encoding="utf-8")
    with (OUT_DIR / "places_per_100.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(
            ["key", "iso3", "country", "year", "kind", "places", "population_year", "population",
             "per_100", "source", "page", "grade"]
        )
        for result in sorted(results, key=lambda r: (KIND_ORDER.index(r.row.kind), -r.per_100)):
            row = result.row
            writer.writerow(
                [row.key, row.iso3, row.country, row.year, row.kind, row.places, row.population_year,
                 result.population, f"{result.per_100:.2f}", row.source, row.page, row.grade]
            )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--write", action="store_true", help="also write out/places_per_100.csv and .txt")
    parser.add_argument("--plain", action="store_true", help="print the table without the source column")
    args = parser.parse_args(argv)

    results = compute(load_rows(), load_population())
    print(render(results, sources=not args.plain))
    if args.write:
        write_outputs(results, render(results))
    return 1 if disagreements(results) else 0


if __name__ == "__main__":
    sys.exit(main())
