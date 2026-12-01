from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/analyze_source_snapshot.py"
SPEC = importlib.util.spec_from_file_location("analyze_source_snapshot", SCRIPT)
assert SPEC and SPEC.loader
analysis = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = analysis
SPEC.loader.exec_module(analysis)


class AnalyzeSourceSnapshotTests(unittest.TestCase):
    def test_article_text_excludes_known_nonarticle_subtrees_and_normalizes_image_urls(self):
        parser = analysis.TreeParser()
        parser.feed(
            '<div class="item-page"><h2>Заголовок</h2>'
            '<p>Текст статьи.</p><div id="jb-sn"><p>Посторонняя вставка.</p></div>'
            '<table><tr><td><img src="/images/story/photo.jpg"></td></tr></table>'
            '<ul class="pagenav"><li><a href="/next">Вперёд</a></li></ul></div>'
        )
        container = next(node for node in analysis.walk(parser.root) if node.attrs.get("class") == "item-page")
        paragraphs, image_urls = analysis.collect_article_text(container, "https://csdbf16.ufacsdb.ru/index.php/novosti/123-story")
        self.assertEqual(paragraphs, ["Текст статьи."])
        self.assertEqual(image_urls, ["https://csdbf16.ufacsdb.ru/images/story/photo.jpg"])


if __name__ == "__main__":
    unittest.main()
