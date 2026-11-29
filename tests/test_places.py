"""Tests for places_per_100.py. Standard library only: python -m unittest discover -s tests"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import fetch_population  # noqa: E402
import places_per_100 as calc  # noqa: E402


def make_row(**overrides) -> calc.Row:
    base = dict(
        key="xx-2000", iso3="XXX", country="Testland", year=2000, population_year=2000,
        places=50, kind="places", counts="test places", official_percent=None,
        official_population=None, tolerance=1.0, source="Test document", page="p. 1", grade="A",
    )
    base.update(overrides)
    return calc.Row(**base)


class Arithmetic(unittest.TestCase):
    def test_one_place_each_is_100(self):
        self.assertEqual(calc.per_100(200, 200), 100)

    def test_half_is_50(self):
        self.assertEqual(calc.per_100(50, 100), 50)

    def test_more_places_than_people_goes_over_100(self):
        self.assertAlmostEqual(calc.per_100(107, 100), 107)

    def test_zero_places_is_zero(self):
        self.assertEqual(calc.per_100(0, 1000), 0)

    def test_zero_population_is_refused(self):
        with self.assertRaises(ValueError):
            calc.per_100(10, 0)

    def test_negative_places_are_refused(self):
        with self.assertRaises(ValueError):
            calc.per_100(-1, 10)


class Compute(unittest.TestCase):
    def test_uses_the_population_of_the_population_year(self):
        row = make_row(year=2026, population_year=2025, places=70)
        result = calc.compute([row], {("XXX", 2025): 100, ("XXX", 2026): 999})[0]
        self.assertEqual(result.population, 100)
        self.assertEqual(result.per_100, 70)

    def test_missing_population_is_an_error_not_a_guess(self):
        with self.assertRaises(KeyError):
            calc.compute([make_row()], {("XXX", 1999): 100})

    def test_documents_own_population_gives_a_second_ratio(self):
        row = make_row(places=107, official_population=100)
        result = calc.compute([row], {("XXX", 2000): 101})[0]
        self.assertAlmostEqual(result.per_100_official_population, 107)
        self.assertAlmostEqual(result.per_100, 107 / 101 * 100)


class CrossCheck(unittest.TestCase):
    def test_agreement_inside_tolerance_is_silent(self):
        row = make_row(places=106, official_percent=107, tolerance=1.0)
        results = calc.compute([row], {("XXX", 2000): 100})
        self.assertEqual(calc.disagreements(results), [])

    def test_disagreement_outside_tolerance_is_reported(self):
        row = make_row(places=90, official_percent=107, tolerance=1.0)
        results = calc.compute([row], {("XXX", 2000): 100})
        self.assertEqual(len(calc.disagreements(results)), 1)

    def test_check_prefers_the_documents_own_population(self):
        row = make_row(places=107, official_percent=107, official_population=100, tolerance=0.5)
        results = calc.compute([row], {("XXX", 2000): 120})
        self.assertEqual(calc.disagreements(results), [])


class Rendering(unittest.TestCase):
    def test_each_kind_is_its_own_block_and_sorted_high_to_low(self):
        rows = [
            make_row(key="a", country="Low", places=10),
            make_row(key="b", country="High", places=90),
            make_row(key="c", country="Old", places=50, kind="historic"),
        ]
        text = calc.render(calc.compute(rows, {("XXX", 2000): 100}))
        self.assertLess(text.index("High"), text.index("Low"))
        self.assertLess(text.index("Low"), text.index(calc.KINDS["historic"]))
        self.assertLess(text.index(calc.KINDS["historic"]), text.index("Old"))

    def test_a_borrowed_population_year_is_named(self):
        row = make_row(year=2026, population_year=2025)
        text = calc.render(calc.compute([row], {("XXX", 2025): 100}))
        self.assertIn("[population 2025]", text)

    def test_plain_table_has_the_same_figures_without_sources(self):
        rows = [make_row(key="a", country="Alpha", places=62, source="Some Document")]
        results = calc.compute(rows, {("XXX", 2000): 100})
        full, plain = calc.render(results), calc.render(results, sources=False)
        self.assertIn("Some Document", full)
        self.assertNotIn("Some Document", plain)
        self.assertIn("       62", plain)

    def test_small_values_keep_two_decimals(self):
        self.assertEqual(calc._number(0.5719), "0.57")
        self.assertEqual(calc._number(106.4), "106")


class PopulationParser(unittest.TestCase):
    def test_parse_skips_empty_years_and_sorts(self):
        payload = [
            {"pages": 1, "lastupdated": "2026-01-01"},
            [
                {"countryiso3code": "BBB", "date": "2001", "value": 5},
                {"countryiso3code": "AAA", "date": "2001", "value": None},
                {"countryiso3code": "AAA", "date": "2000", "value": 7},
            ],
        ]
        updated, rows = fetch_population.parse(payload)
        self.assertEqual(updated, "2026-01-01")
        self.assertEqual(rows, [("AAA", 2000, 7), ("BBB", 2001, 5)])

    def test_parse_refuses_a_paginated_response(self):
        with self.assertRaises(ValueError):
            fetch_population.parse([{"pages": 2}, []])


class CommittedData(unittest.TestCase):
    """The data files in the repository, as they are."""

    @classmethod
    def setUpClass(cls):
        cls.rows = calc.load_rows()
        cls.population = calc.load_population()
        cls.results = calc.compute(cls.rows, cls.population)
        cls.by_key = {result.row.key: result for result in cls.results}

    def test_keys_are_unique(self):
        keys = [row.key for row in self.rows]
        self.assertEqual(len(keys), len(set(keys)))

    def test_every_row_names_a_document_and_a_place_in_it(self):
        for row in self.rows:
            with self.subTest(row=row.key):
                self.assertTrue(row.source)
                self.assertTrue(row.page)
                self.assertTrue(row.counts)
                self.assertIn(row.grade, {"A", "B"})

    def test_every_kind_is_known(self):
        for row in self.rows:
            self.assertIn(row.kind, calc.KINDS, row.key)

    def test_population_year_is_never_after_the_count_and_at_most_one_year_before(self):
        for row in self.rows:
            with self.subTest(row=row.key):
                self.assertLessEqual(row.population_year, row.year)
                self.assertLessEqual(row.year - row.population_year, 1)

    def test_no_row_disagrees_with_its_own_document(self):
        self.assertEqual(calc.disagreements(self.results), [])

    def test_population_snapshot_matches_its_recorded_hash(self):
        meta = json.loads((ROOT / "data" / "population_worldbank.meta.json").read_text(encoding="utf-8"))
        digest = hashlib.sha256(calc.POPULATION_CSV.read_bytes()).hexdigest()
        self.assertEqual(digest, meta["csv_sha256"])

    def test_population_snapshot_covers_every_country_the_fetcher_lists(self):
        present = {iso3 for iso3, _ in self.population}
        self.assertEqual(present, set(fetch_population.COUNTRIES))

    def test_written_csv_matches_a_fresh_run(self):
        out = ROOT / "out" / "places_per_100.csv"
        if not out.exists():
            self.skipTest("out/places_per_100.csv not written yet; run with --write")
        with out.open(newline="", encoding="utf-8") as handle:
            written = {record["key"]: record for record in csv.DictReader(handle)}
        self.assertEqual(set(written), set(self.by_key))
        for key, result in self.by_key.items():
            self.assertEqual(written[key]["per_100"], f"{result.per_100:.2f}", key)

    def test_main_prints_the_table_and_exits_zero(self):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = calc.main([])
        self.assertEqual(code, 0)
        self.assertIn("Population: World Bank SP.POP.TOTL", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()
