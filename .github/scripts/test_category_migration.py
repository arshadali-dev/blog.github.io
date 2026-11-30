"""Regression checks for the category taxonomy and permanent Fabric URL migration."""

import json
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

from verify_site import (
    Page, migration_redirects, verify_category_migration, verify_live_migration,
)

ORIGIN = "https://example.test"
ROOT = Path(__file__).resolve().parents[2]
ARTICLES = (
    "04/02/fabric-runtime-2-0-why-it-matters",
    "04/17/identity-columns-fabric-runtime-2-0",
    "04/24/variant-data-type-fabric-runtime-2-0",
    "10/13/native-python-udf-fabric-runtime-2-0",
    "10/15/fabric-spark-livy-api",
    "10/19/pipe-syntax-spark-4-1-fabric-runtime-2-0",
    "11/17/spark-sql-enhancements-fabric-runtime-2-0",
    "11/22/medallion-architecture-fabric-lakehouse",
)


class CategoryMigration(unittest.TestCase):
    def setUp(self):
        self.content = (ROOT / "_redirects").read_text(encoding="utf-8")
        self.rules = migration_redirects(self.content)
        self.targets = sorted(set(self.rules.values()))
        self.files = {
            "/": (
                '<div data-default-category="microsoft-fabric">'
                '<a data-category="microsoft-fabric">Microsoft Fabric</a>'
                '<a data-category="product-management">Product Management</a>'
                '<a data-category="general-oss-fundamentals">General, OSS &amp; Fundamentals</a></div>'
            ),
            "/categories/": (
                '<a class="category-chip">Microsoft Fabric</a>'
                '<a class="category-chip">Product Management</a>'
                '<a class="category-chip">General, OSS &amp; Fundamentals</a>'
                '<section class="category-section" data-category="microsoft-fabric">'
                + "".join(f'<a href="{target}">Article</a>' for target in self.targets)
                + '</section>'
                '<section class="category-section" data-category="product-management"></section>'
                '<section class="category-section" data-category="general-oss-fundamentals">'
                '<a href="/2026/03/26/welcome">Welcome</a></section>'
            ),
            "/sitemap.xml": (
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                + "".join(f"<url><loc>{ORIGIN}{url}</loc></url>" for url in self.targets)
                + "</urlset>"
            ),
            "/search/": (
                "<script>window.store = " + json.dumps({
                    target: {"url": target, "category": "Microsoft Fabric"}
                    for target in self.targets
                } | {
                    "/2026/03/26/welcome": {
                        "url": "/2026/03/26/welcome", "category": "General, OSS & Fundamentals",
                    }
                }) + ";</script>"
            ),
            "/llms.txt": " ".join(ORIGIN + url for url in self.targets),
            "/2026/03/26/welcome": (
                f'<link rel="canonical" href="{ORIGIN}/2026/03/26/welcome">'
                '<a class="category">General, OSS &amp; Fundamentals</a>'
            ),
        }
        for target in self.targets:
            self.files[target] = (
                f'<link rel="canonical" href="{ORIGIN}{target}">'
                '<a class="category">Microsoft Fabric</a>'
            )
        self.files["/feed.xml"] = (
            "<rss><channel>"
            + "".join(
                f"<item><link>{ORIGIN}{target}</link>"
                f"<guid>{ORIGIN}{target.replace('/microsoft-fabric/', '/data-engineering/')}</guid>"
                "</item>" for target in self.targets
            ) + "</channel></rss>"
        )

    def read(self, path):
        return self.files[path].encode(), "text/html"

    def test_exact_published_addresses_and_all_variants_are_preserved(self):
        expected = {
            "/data-engineering/2026/" + article + suffix: "/microsoft-fabric/2026/" + article
            for article in ARTICLES for suffix in ("", ".html", "/")
        }
        self.assertEqual(self.rules, expected)

    def test_rules_reject_temporary_wildcard_duplicate_and_missing_redirects(self):
        first = next(line for line in self.content.splitlines() if line.startswith("/"))
        for content in (
            self.content.replace(" 301", " 302", 1),
            self.content + "\n/data-engineering/* /microsoft-fabric/:splat 301",
            self.content + "\n" + first,
            self.content.replace(first, "", 1),
            self.content.replace("/microsoft-fabric/", "/data-engineering/", 1),
        ):
            with self.subTest(content=content[-100:]):
                with self.assertRaises(ValueError):
                    migration_redirects(content)

    def test_valid_migration(self):
        verify_category_migration(self.read, ORIGIN, self.rules)

    def test_welcome_cannot_remain_in_another_category(self):
        for category in ("microsoft-fabric", "product-management"):
            original = self.files["/categories/"]
            with self.subTest(category=category):
                marker = f'data-category="{category}">'
                self.files["/categories/"] = original.replace(
                    marker, marker + '<a href="/2026/03/26/welcome">Welcome</a>'
                )
                with self.assertRaisesRegex(ValueError, "belong only"):
                    verify_category_migration(self.read, ORIGIN, self.rules)
            self.files["/categories/"] = original

    def test_welcome_search_category_must_match(self):
        self.files["/search/"] = self.files["/search/"].replace(
            "General, OSS & Fundamentals", "Product Management"
        )
        with self.assertRaisesRegex(ValueError, "Welcome must be indexed"):
            verify_category_migration(self.read, ORIGIN, self.rules)

    def test_wrong_category_default_index_or_article_is_rejected(self):
        for path in ("/", "/categories/", self.targets[0], "/2026/03/26/welcome"):
            original = self.files[path]
            with self.subTest(path=path):
                self.files[path] = original.replace("Microsoft Fabric", "Data Engineering").replace(
                    'rel="canonical"', 'rel="unused"'
                )
                with self.assertRaises(ValueError):
                    verify_category_migration(self.read, ORIGIN, self.rules)
            self.files[path] = original
        self.files["/"] = self.files["/"].replace(
            'data-default-category="microsoft-fabric"',
            'data-default-category="product-management"',
        )
        with self.assertRaisesRegex(ValueError, "default"):
            verify_category_migration(self.read, ORIGIN, self.rules)

    def test_wrong_canonical_missing_discovery_and_stale_index_are_rejected(self):
        target = self.targets[0]
        for path, replacement in (
            (target, self.files[target].replace(target, "/wrong")),
            ("/search/", self.files["/search/"].replace(target, "")),
            ("/llms.txt", self.files["/llms.txt"].replace(target, "")),
            ("/search/", self.files["/search/"] + next(iter(self.rules))),
        ):
            original = self.files[path]
            with self.subTest(path=path):
                self.files[path] = replacement
                with self.assertRaises(ValueError):
                    verify_category_migration(self.read, ORIGIN, self.rules)
            self.files[path] = original

    def test_new_rss_links_keep_original_guids(self):
        self.files["/feed.xml"] = self.files["/feed.xml"].replace(
            "/data-engineering/", "/microsoft-fabric/"
        )
        with self.assertRaisesRegex(ValueError, "GUID changed"):
            verify_category_migration(self.read, ORIGIN, self.rules)

    def test_search_requires_valid_json_and_display_categories(self):
        original = self.files["/search/"]
        for content in (
            original.replace('": {', '" {', 1),
            original.replace("Microsoft Fabric", "Data Engineering"),
            "<script>window.store = [];</script>",
        ):
            with self.subTest(content=content[:100]):
                self.files["/search/"] = content
                with self.assertRaises(ValueError):
                    verify_category_migration(self.read, ORIGIN, self.rules)

    def test_page_extracts_category_labels_without_treating_tags_as_categories(self):
        page = Page(
            b'<a class="category">Microsoft <strong>Fabric</strong></a>'
            b'<a class="tag">data-engineering</a>'
        )
        self.assertEqual(page.category_chips, ["Microsoft Fabric"])

    @patch("verify_site.build_opener")
    def test_live_rules_require_direct_permanent_redirects(self, build_opener):
        source, target = next(iter(self.rules.items()))
        opener = build_opener.return_value
        opener.open.side_effect = HTTPError(
            ORIGIN + source, 301, "Moved", {"Location": target}, None,
        )
        verify_live_migration(ORIGIN, {source: target})
        for status, location in ((302, target), (301, source), (301, "https://other.test" + target)):
            with self.subTest(status=status, location=location):
                opener.open.side_effect = HTTPError(
                    ORIGIN + source, status, "Moved", {"Location": location}, None,
                )
                with self.assertRaisesRegex(ValueError, "HTTP 301"):
                    verify_live_migration(ORIGIN, {source: target})
        opener.open.side_effect = None
        opener.open.return_value = MagicMock()
        with self.assertRaisesRegex(ValueError, "permanent redirect"):
            verify_live_migration(ORIGIN, {source: target})


if __name__ == "__main__":
    unittest.main()
