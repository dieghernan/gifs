"""Check Dataset JSON-LD after building the Jekyll site."""

import csv
import json
import re
import unittest
from decimal import Decimal
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]


class DatasetTests(unittest.TestCase):
    def test_downloads_match_the_six_public_files(self):
        site = ROOT / "_site"
        page = BeautifulSoup((site / "index.html").read_bytes(), "html.parser")
        links = page.select("a[download]")
        expected = {
            f"rdata/{stem}.{ext}"
            for stem in ("egif_parts", "gif_d2010")
            for ext in ("csv", "json", "geojson")
        }
        files = (site / "rdata").rglob("*")
        self.assertEqual({p.relative_to(site).as_posix() for p in files if p.is_file()}, expected)
        self.assertCountEqual([a["href"] for a in links], [f"/gifs/{path}" for path in expected])
        for link in links:
            path = link["href"].removeprefix("/gifs/")
            with self.subTest(path=path):
                self.assertEqual((site / path).read_bytes(), (ROOT / path).read_bytes())
                self.assertIn(link.get_text(strip=True), link["aria-label"])
                title = "Partes EGIF" if path.startswith("rdata/egif_parts.") else "Incendios"
                self.assertIn(title, link["aria-label"])

    def test_reconciled_view_preserves_legacy_records_and_source_priority(self):
        with (ROOT / "rdata/gif_d2010.csv").open(encoding="utf-8", newline="") as stream:
            records = list(csv.DictReader(stream))
        with (ROOT / "data-raw/legacy/fires.csv").open(encoding="utf-8", newline="") as stream:
            legacy = list(csv.DictReader(stream))
        with (ROOT / "data-raw/fire-registry.csv").open(encoding="utf-8", newline="") as stream:
            registry = list(csv.DictReader(stream))
        self.assertEqual(len(legacy), 449)
        self.assertEqual(sum(Decimal(row["area_forestal_ha"]) for row in legacy), Decimal("1311239.9728"))
        self.assertEqual({int(row["legacy_row"]) for row in registry if row["legacy_row"]}, set(range(1, 450)))
        self.assertEqual(len(records), 455)
        self.assertEqual(records, sorted(records, key=lambda row: (row["date"], -Decimal(row["area_forestal_ha"]), row["fire_id"])))
        self.assertEqual(len({row["fire_id"] for row in records}), len(records))
        for row in records:
            with self.subTest(fire=row["fire_id"]):
                self.assertGreaterEqual(Decimal(row["area_forestal_ha"]), Decimal(500))
                self.assertEqual(row["cpro"] + row["cmun"], row["codmun"])
                self.assertEqual(len(row["codmun"]), 5)
        year_2019 = [row for row in records if row["date"].startswith("2019-")]
        self.assertEqual(len(year_2019), 15)
        self.assertEqual(sum(Decimal(row["area_forestal_ha"]) for row in year_2019), Decimal("30789.09"))
        descriptor = json.loads((ROOT / "croissant.json").read_text(encoding="utf-8"))
        self.assertEqual(descriptor["creator"]["name"], "Diego Hernangómez")
        self.assertIn("EGIF", descriptor["description"])
        citation = json.loads((ROOT / "_data/citation.json").read_text(encoding="utf-8"))
        self.assertEqual(descriptor["version"], citation["version"])
        self.assertEqual(descriptor.get("identifier"), citation["doiUrl"])

    def test_collection_contains_two_independent_datasets_matching_the_cards(self):
        html = (ROOT / "_site/index.html").read_text(encoding="utf-8")
        schemas = [json.loads(raw) for raw in re.findall(
            r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html, re.S)]
        catalog, = [item for item in schemas if item.get("@type") == "Dataset" and 'hasPart' in item]
        self.assertEqual(catalog, json.loads((ROOT / "catalog.json").read_text(encoding="utf-8")))
        self.assertEqual(catalog, json.loads((ROOT / "_data/catalog.json").read_text(encoding="utf-8")))
        self.assertNotIn("distribution", catalog)
        self.assertNotIn("recordSet", catalog)
        self.assertEqual(len(catalog["hasPart"]), 2)
        self.assertEqual(
            {item["@id"].split("#")[1]: item["datePublished"] for item in catalog["hasPart"]},
            {"dataset-parts": "2026-11-03", "dataset-fires": "2025-02-21"},
        )
        self.assertEqual(catalog["creator"]["@type"], "Person")
        self.assertEqual(catalog["creator"]["@id"], "https://dieghernan.github.io/gifs/#author")
        self.assertEqual(catalog["creator"]["name"], "Diego Hernangómez")
        self.assertEqual(catalog["creator"]["url"], "https://dieghernan.github.io/")
        self.assertEqual(catalog["creator"]["sameAs"], "https://orcid.org/0000-0001-8457-4658")
        self.assertEqual(catalog["license"], "https://www.miteco.gob.es/es/atencion-al-ciudadano/aviso-legal.html")
        snapshot = json.loads((ROOT / "_data/structured_data.json").read_text(encoding="utf-8"))["croissant"]
        for dataset, resource in zip(catalog["hasPart"], snapshot["resources"]):
            with self.subTest(dataset=resource["recordSet"]):
                self.assertEqual(dataset["@type"], "Dataset")
                self.assertNotIn('includedInDataCatalog', dataset)
                self.assertEqual(dataset["@id"], "https://dieghernan.github.io/gifs/#dataset-" + resource["recordSet"])
                self.assertEqual(dataset, json.loads((ROOT / f'croissant/{resource["recordSet"]}.json').read_text(encoding="utf-8")))
                self.assertEqual(dataset, json.loads((ROOT / f'_site/croissant/{resource["recordSet"]}.json').read_text(encoding="utf-8")))
                with (ROOT / resource["path"]).open(encoding="utf-8", newline="") as stream:
                    rows = list(csv.DictReader(stream))
                dates = sorted(row["date"] for row in rows)
                self.assertEqual(dataset["temporalCoverage"], f"{dates[0]}/{dates[-1]}")
                self.assertEqual(len(dataset["recordSet"]), 1)
                self.assertEqual(dataset["recordSet"][0]["name"], resource["recordSet"])
                self.assertEqual([item["encodingFormat"] for item in dataset["distribution"]], ["text/csv", "application/json", "application/geo+json"])
                for download, path in zip(dataset["distribution"], [resource["path"], resource["structuredPath"], resource["geoPath"]]):
                    self.assertEqual(download["contentUrl"], f'https://raw.githubusercontent.com/dieghernan/gifs/{snapshot["sourceRevision"]}/{path}')
                    self.assertIn(download["contentUrl"], html)
        self.assertNotIn('content="noindex', html)


if __name__ == "__main__":
    unittest.main()
