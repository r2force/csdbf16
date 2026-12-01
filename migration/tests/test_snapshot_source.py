from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
import urllib.error

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/snapshot_source.py"
SPEC = importlib.util.spec_from_file_location("snapshot_source", SCRIPT)
assert SPEC and SPEC.loader
snapshot = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = snapshot
SPEC.loader.exec_module(snapshot)


class SnapshotSourceTests(unittest.TestCase):
    def test_semantic_html_capture_omits_script_and_style(self):
        parser = snapshot.TreeParser()
        parser.feed('<html><body><article><h1>Тест</h1><p>Текст <a href="/x">ссылка</a></p><script>bad()</script><img src="/a.jpg" alt="Фото"></article></body></html>')
        article = next(node for node in snapshot.walk(parser.root) if node.tag == "article")
        rendered = snapshot.serialize(article)
        self.assertIn("Тест", rendered)
        self.assertIn('href="/x"', rendered)
        self.assertIn('alt="Фото"', rendered)
        self.assertNotIn("bad()", rendered)
        self.assertIn("Тест", snapshot.text_of(article))
        self.assertIn("Текст ссылка", snapshot.text_of(article))

    def test_internal_urls_are_host_limited_and_fragments_removed(self):
        self.assertEqual(snapshot.normalize("/section/a#top", "https://csdbf16.ufacsdb.ru/", True), "https://csdbf16.ufacsdb.ru/section/a")
        unicode_url = snapshot.normalize("/index.php/Новости/Права?название=тест", "https://csdbf16.ufacsdb.ru/", True)
        self.assertEqual(unicode_url, "https://csdbf16.ufacsdb.ru/index.php/%D0%9D%D0%BE%D0%B2%D0%BE%D1%81%D1%82%D0%B8/%D0%9F%D1%80%D0%B0%D0%B2%D0%B0?%D0%BD%D0%B0%D0%B7%D0%B2%D0%B0%D0%BD%D0%B8%D0%B5=%D1%82%D0%B5%D1%81%D1%82")
        self.assertIsNone(snapshot.normalize("https://elsewhere.example/article", "https://csdbf16.ufacsdb.ru/", True))
        self.assertIsNotNone(snapshot.normalize("https://elsewhere.example/photo.png", "https://csdbf16.ufacsdb.ru/", False))

    def test_srcset_retains_all_candidate_urls(self):
        self.assertEqual(snapshot.srcset_urls("small.jpg 320w, large.jpg 1280w"), ["small.jpg", "large.jpg"])

    def test_http_image_fetch_falls_back_to_https(self):
        response = (200, {"content-type": "image/jpeg"}, b"image", "https://images.example/p.jpg")
        with patch.object(snapshot, "get", side_effect=[urllib.error.URLError("timeout"), response]) as mocked:
            self.assertEqual(snapshot.get_image("http://images.example/p.jpg", 3, 1024), response)
        self.assertEqual(mocked.call_args_list[0].args[0], "http://images.example/p.jpg")
        self.assertEqual(mocked.call_args_list[1].args[0], "https://images.example/p.jpg")

    def test_image_signatures_are_verified(self):
        self.assertEqual(snapshot.sniff_image(b"\x89PNG\r\n\x1a\nrest", "text/plain"), (True, "PNG"))
        self.assertEqual(snapshot.sniff_image(b"not an image", "image/jpeg"), (False, "unknown"))


if __name__ == "__main__":
    unittest.main()
