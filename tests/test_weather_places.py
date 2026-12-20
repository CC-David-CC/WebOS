"""Tests for name lookup used by both Weather apps and browser qcodex."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from webos_weather.places import point, search


class PlaceSearchTests(unittest.TestCase):
    def test_cedartown(self):
        for text in (
            "Cedartown",
            "cedartown, ga",
            "Cedartown, Georgia",
            "Cedartown GA",
            "Cedartown, GA, US",
            "  Cedartown   Georgia  ",
            "Cedartown, GA, United States",
        ):
            with self.subTest(query=text):
                self.assertEqual(
                    search(text, 8),
                    [
                        dict(
                            id="geonames:4186955",
                            name="Cedartown",
                            admin1="GA",
                            countryCode="US",
                            lat=34.01123,
                            lon=-85.25593,
                            timezone="America/New_York",
                        )
                    ],
                )

    def test_towns_and_coordinates(self):
        self.assertEqual(point(34.01123, -85.25593)["name"], "Cedartown")
        self.assertEqual(search("34.01,-85.26", 8), [point(34.01, -85.26)])
        self.assertEqual(search("Tallapoosa, GA", 8)[0]["name"], "Tallapoosa")
        self.assertEqual(search("cedart, ga", 8)[0]["name"], "Cedartown")

    def test_region_applies_before_limit(self):
        self.assertEqual(
            [p["admin1"] for p in search("Portland", 3)], ["OR", "ME", "TX"]
        )
        self.assertEqual(search("Portland, Maine", 1)[0]["admin1"], "ME")
        self.assertEqual(search("Portland, TN", 1)[0]["admin1"], "TN")
        self.assertEqual(search("Charleston, West Virginia", 1)[0]["admin1"], "WV")
        self.assertEqual(search("Rome, Georgia", 1)[0]["countryCode"], "US")
        self.assertEqual(search("Rome, IT", 1)[0]["countryCode"], "IT")
        self.assertEqual(search("Cedartown, ME", 8), [])
        self.assertEqual(search("Cedartown, GA, CA", 8), [])

    def test_deleted_redford_duplicate_never_appears_in_search_or_nearby_labels(self):
        for text in ("Redford", "Redford, Michigan", "Redf"):
            rows = search(text, 15)
            self.assertEqual(rows[0]["id"], "geonames:5006917")
            self.assertEqual(rows[0]["name"], "Redford")
            self.assertNotIn("geonames:7259466", {row["id"] for row in rows})
        self.assertEqual(point(42.39475, -83.29554)["name"], "Redford")

    def test_hawaiian_place_and_state_spellings_keep_the_original_name_and_id(self):
        for mark in ("", "'", "‘", "’", "ʻ", "ʼ"):
            for query in (f"{mark}Aiea", f"{mark}Aiea, HI", f"{mark}Aiea Hawai{mark}i"):
                with self.subTest(query=query):
                    rows = search(query, 8)
                    self.assertEqual([p["name"] for p in rows], ["‘Aiea", "‘Aiea Heights"])
                    self.assertEqual(rows[0]["id"], "geonames:5856430")
            self.assertEqual(search(f"Honolulu, Hawai{mark}i", 1), search("Honolulu, HI", 1))
            self.assertEqual(search(f"Hawai{mark}i Kai", 1)[0]["id"], "geonames:5855754")

    def test_numbered_city_names_are_distinct_from_coordinate_requests(self):
        for name in ("Sector 3", "6th of October City", "Socorro Mission Number 1 Colonia"):
            self.assertEqual(search(name, 1)[0]["name"], name)
        self.assertEqual(search("34.01,-85.26", 1), [point(34.01, -85.26)])
        for name in ("Aiea\nHI", "Redford\x00", "Aiea\u202e HI"):
            self.assertEqual(search(name, 8), [])

    def test_import_excludes_duplicate_annotations_and_urls_in_either_name(self):
        import gzip
        import tempfile
        import zipfile
        from extract_weather_towns import extract

        def record(ident, name, ascii_name):
            return "\t".join([ident, name, ascii_name, "", "42", "-83", "P", "PPL", "US", "",
                              "MI", "", "", "", "1001", "", "", "America/Detroit", "2026-12-01"])

        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "sample.zip"
            output = Path(tmp) / "places.tsv.gz"
            with zipfile.ZipFile(archive, "w") as source:
                source.writestr("cities1000.txt", "\n".join([
                    record("900000001", "Town 2 / Heights", "Town 2 / Heights"),
                    record("900000002", "Town DUPLICATE OF another", "Town"),
                    record("900000003", "Town", "Town https://example.invalid/123"),
                    record("900000004", "WWW.example.invalid", "Town"),
                    record("5006917", "Redford", "Redford"),
                ]))
            extract(archive, output)
            with gzip.open(output, "rt", encoding="utf8") as rows:
                self.assertEqual([row.split("\t")[1] for row in rows], ["Town 2 / Heights"])

    def test_state_suffix_before_unrelated_prefix(self):
        # "Springfield Ga" also prefixes Springfield Gardens in New York.
        self.assertEqual(search("Springfield GA", 1), search("Springfield, GA", 1))
        self.assertEqual(search("Springfield GA", 8)[0]["admin1"], "GA")
        self.assertEqual(search("Springfield G", 1)[0]["name"], "Springfield Gardens")
        self.assertEqual(search("Springfield Gardens", 1)[0]["admin1"], "NY")
        self.assertEqual(search("Franklin, GA", 1)[0]["name"], "Franklin")
        self.assertEqual(search("Lake Wisconsin", 1)[0]["name"], "Lake Wisconsin")
        self.assertEqual(search("La Virginia", 1)[0]["countryCode"], "CO")
        self.assertEqual(search("cedart GA", 1)[0]["name"], "Cedartown")

    def test_international_and_boundaries(self):
        self.assertEqual(search("sao paulo", 1)[0]["name"], "São Paulo")
        self.assertEqual(search("Mexico City", 1)[0]["countryCode"], "MX")
        self.assertEqual(search("west virginia", 8), [])
        self.assertEqual(search("W", 1), [])
        self.assertEqual(search("a" * 121, 1), [])
        for text in ["Portland", "New", "Ch", "Al"]:
            rows = search(text, 15)
            self.assertLessEqual(len(rows), 15)
            self.assertEqual(len(rows), len({p["id"] for p in rows}))


if __name__ == "__main__":
    unittest.main()
