import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from verify_migration import verify


class VerifyMigrationTests(unittest.TestCase):
    def test_rejects_published_page_outside_url_map(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "migration").mkdir()
            (root / "_afcms").mkdir()
            source = "https://example.test/"
            (root / "migration/url-map.csv").write_text(
                f"source_url,target_id,target_route\n{source},home,/\n", encoding="utf-8"
            )
            (root / "_afcms/manifest.json").write_text(json.dumps({
                "pages": {"home": {"url": "/"}, "extra": {"url": "/extra/"}},
            }), encoding="utf-8")
            with ZipFile(root / "snapshot.zip", "w") as archive:
                archive.writestr("summary.json", json.dumps({"source": source}))
                archive.writestr("pages.jsonl", json.dumps({
                    "source_url": source, "http_status": 200, "semantic_body_file": "home.html",
                }))
                archive.writestr("home.html", "<html></html>")
                with self.assertRaisesRegex(ValueError, r"extra pages: .*'extra', '/extra/'"):
                    verify(root, archive, root, None)
