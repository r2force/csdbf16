import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from verify_migration import parse, semantic_tags, verify, verify_article_structure


class VerifyMigrationTests(unittest.TestCase):
    def test_semantic_tags_skip_spacers_and_keep_anchors_and_cells(self):
        content = parse(
            '<p class="MsoNormal"><span> &nbsp; </span><br></p>'
            '<p id="anchor"></p><p><a href="/target"></a></p>'
            '<table><tbody><tr><td></td></tr></tbody></table>'
        )
        self.assertEqual(list(semantic_tags(content)), ["p", "p", "a", "table", "tbody", "tr", "td"])

    def test_verify_article_structure_accepts_breaks_as_paragraph_boundaries(self):
        source = parse('<p>Первая строка<br> Вторая строка <a href="/target">ссылка</a></p>')
        built = parse('<p>Первая строка</p><p>Вторая строка <a href="/target">ссылка</a></p>')
        verify_article_structure(source, built, "https://example.test/")
        with self.assertRaisesRegex(ValueError, "Semantic HTML sequence differs"):
            verify_article_structure(source, parse('<p>Первая строка Вторая строка ссылка</p>'), "https://example.test/")

    def test_rejects_published_page_outside_url_map(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "migration/config").mkdir(parents=True)
            (root / "_afcms").mkdir()
            source = "https://example.test/"
            (root / "migration/config/source-sections.yml").write_text(
                "site_only_pages:\n  cookie: /cookie/\n", encoding="utf-8"
            )
            (root / "migration/url-map.csv").write_text(
                f"source_url,target_id,target_route\n{source},home,/\n", encoding="utf-8"
            )
            (root / "_afcms/manifest.json").write_text(json.dumps({
                "pages": {"home": {"url": "/"}, "cookie": {"url": "/cookie/"}, "extra": {"url": "/extra/"}},
            }), encoding="utf-8")
            with ZipFile(root / "snapshot.zip", "w") as archive:
                archive.writestr("summary.json", json.dumps({"source": source}))
                archive.writestr("pages.jsonl", json.dumps({
                    "source_url": source, "http_status": 200, "semantic_body_file": "home.html",
                }))
                archive.writestr("home.html", "<html></html>")
                with self.assertRaisesRegex(ValueError, r"extra pages: \[\('extra', '/extra/'\)\]$"):
                    verify(root, archive, root, None)
