import json
import re
import unittest

from fastapi.testclient import TestClient

from src.backend.app import app

HEADERS = {"x-forwarded-proto": "https", "x-forwarded-host": "margsetu.example"}


class TestSeo(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_dashboard_has_one_title_canonical_and_valid_json_ld(self):
        page = self.client.get("/", headers=HEADERS).text
        self.assertEqual(page.count("<title>"), 1)
        self.assertEqual(page.count('name="description"'), 1)
        self.assertIn('<link rel="canonical" href="https://margsetu.example/"/>', page)
        self.assertIn('id="about-margsetu"', page)
        ld = re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S).group(1)
        types = [n["@type"] for n in json.loads(ld)["@graph"]]
        self.assertEqual(types, ["SoftwareApplication", "FAQPage"])

    def test_crawler_files_use_request_host(self):
        self.assertIn("Sitemap: https://margsetu.example/sitemap.xml",
                      self.client.get("/robots.txt", headers=HEADERS).text)
        self.assertIn("<loc>https://margsetu.example/</loc>",
                      self.client.get("/sitemap.xml", headers=HEADERS).text)
        self.assertTrue(self.client.get("/llms.txt").text.startswith("# MargSetu"))

    def test_static_mount_does_not_expose_repo_files(self):
        for path in ("/static/.env.local", "/static/README.md", "/static/requirements.txt"):
            self.assertEqual(self.client.get(path).status_code, 404, path)
        self.assertEqual(self.client.get("/static/og-image.png").status_code, 200)


if __name__ == "__main__":
    unittest.main()
