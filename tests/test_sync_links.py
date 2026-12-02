import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import sync_links as sync


class CollectionSyncTest(unittest.TestCase):
    def setUp(self):
        self.tables, self.schema = sync.load_fixture(
            ROOT / "tests/fixtures/airtable.json", sync.load_schema()
        )

    def test_rejects_unplaced_records(self):
        self.tables["items"][0]["fields"].pop("section")
        with self.assertRaisesRegex(ValueError, "no section"):
            sync.build(self.tables, self.schema)

    def test_rejects_missing_section_record(self):
        self.tables["sections"].pop(0)
        with self.assertRaisesRegex(ValueError, "missing section"):
            sync.build(self.tables, self.schema)

    def test_favorite_stays_in_home_section_and_retains_project_metadata(self):
        result = sync.build(self.tables, self.schema)
        project = result["sections"][0]["items"][0]
        self.assertEqual(project["id"], "sample-project")
        self.assertEqual([item["id"] for item in result["favorites"]], ["sample-project"])
        self.assertEqual(project["presentation"], "featured")
        self.assertEqual(project["description"], "A sample description for offline testing.")
        self.assertTrue(project["isProject"])
        self.assertEqual(project["imageUrl"], "https://example.com/project.webp")
        self.assertEqual(project["primaryUrl"], "https://example.com/project")
        self.assertEqual(result["sections"][0]["subtitle"], "Made with intention")

    def test_requires_a_primary_destination(self):
        fields = self.tables["items"][0]["fields"]
        fields.pop("primaryUrl")
        fields["link1Url"] = "https://example.com/legacy"
        with self.assertRaisesRegex(ValueError, "no destination"):
            sync.build(self.tables, self.schema)

    def test_image_url_requires_https(self):
        self.tables["items"][0]["fields"]["imageUrl"] = "http://example.com/image"
        with self.assertRaisesRegex(ValueError, "invalid image URL"):
            sync.build(self.tables, self.schema)
