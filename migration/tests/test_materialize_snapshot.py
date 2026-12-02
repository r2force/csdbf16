from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/materialize_snapshot.py"
SPEC = importlib.util.spec_from_file_location("materialize_snapshot", SCRIPT)
assert SPEC and SPEC.loader
materializer = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = materializer
SPEC.loader.exec_module(materializer)


class MaterializeSnapshotTests(unittest.TestCase):
    def test_article_html_does_not_invent_missing_image_alt_text(self):
        parser = materializer.TreeParser()
        parser.feed('<div class="item-page"><img src="/images/photo.jpg"></div>')
        container = next(node for node in materializer.walk(parser.root) if node.attrs.get("class") == "item-page")
        result = materializer.transform_article_html(
            container,
            source_url="https://csdbf16.ufacsdb.ru/index.php/novosti/123-current",
            source_id="123",
            image_targets={"https://csdbf16.ufacsdb.ru/images/photo.jpg": "images/articles/news/article-123-01.jpg"},
            article_ids_by_source_id={},
            news_id="news-index",
            token_map={},
            unresolved_links=[],
        )
        self.assertIn('alt=""', result)

    def test_unmigrated_same_host_file_link_is_preserved_as_absolute_source_url(self):
        parser = materializer.TreeParser()
        parser.feed('<div class="item-page"><a href="/../images/old.pdf">Документ</a></div>')
        container = next(node for node in materializer.walk(parser.root) if node.attrs.get("class") == "item-page")
        unresolved: list[dict] = []
        result = materializer.transform_article_html(
            container,
            source_url="https://csdbf16.ufacsdb.ru/index.php/novosti/57-example",
            source_id="57",
            image_targets={},
            article_ids_by_source_id={},
            news_id="news-index",
            token_map={},
            unresolved_links=unresolved,
        )
        self.assertIn('href="https://csdbf16.ufacsdb.ru/images/old.pdf"', result)
        self.assertEqual(unresolved[0]["normalized_url"], "https://csdbf16.ufacsdb.ru/images/old.pdf")

    def test_article_html_localizes_images_and_migrated_article_links(self):
        parser = materializer.TreeParser()
        parser.feed(
            '<div class="item-page"><h2>Заголовок</h2><p class="MsoNormal" style="font-size: 20pt">Текст&nbsp;статьи\r\n'
            '<a href="/index.php/novosti/124-example">другая статья</a></p>\r\n\r\n'
            '<p><span>&nbsp;</span><br></p>\r\n'
            '<p>Следующий абзац</p><img src="/images/photo.jpg" alt="Подпись">'
            '<div id="jb-sn"><a href="https://spam.example/">Вставка</a></div>'
            '<ul class="pagenav"><li>Следующая</li></ul></div>'
        )
        container = next(node for node in materializer.walk(parser.root) if node.attrs.get("class") == "item-page")
        tokens: dict[str, str] = {}
        unresolved: list[dict] = []
        result = materializer.transform_article_html(
            container,
            source_url="https://csdbf16.ufacsdb.ru/index.php/novosti/123-current",
            source_id="123",
            image_targets={"https://csdbf16.ufacsdb.ru/images/photo.jpg": "images/articles/news/article-123-01.jpg"},
            article_ids_by_source_id={"124": "article-124"},
            news_id="news-index",
            token_map=tokens,
            unresolved_links=unresolved,
        )
        self.assertIn('src="{{ asset_url(\'images/articles/news/article-123-01.jpg\') }}"', result)
        self.assertIn('href="{{ url_for(\'article-124\') }}"', result)
        self.assertIn('alt="Подпись"', result)
        self.assertIn("Следующий абзац", result)
        self.assertIn("</p>\n<p>Следующий абзац</p>", result)
        self.assertIn("<p>Текст статьи", result)
        self.assertNotIn("style=", result)
        self.assertNotIn("\r", result)
        self.assertNotIn("Заголовок", result)
        self.assertNotIn("Вставка", result)
        self.assertNotIn("Следующая", result)
        self.assertEqual(unresolved, [])

    def test_article_html_rewrites_section_alias_and_preserves_informative_alt(self):
        parser = materializer.TreeParser()
        parser.feed(
            '<div class="item-page"><a href="/index.php/услуги#section">Ссылка</a>'
            '<img src="/missing.jpg" alt="Исходная подпись">'
            '<img src="/noConflict.jpg" alt="no conflicts"></div>'
        )
        container = next(node for node in materializer.walk(parser.root) if node.attrs.get("class") == "item-page")
        base = "https://csdbf16.ufacsdb.ru/"
        result = materializer.transform_article_html(
            container,
            source_url=base,
            source_id="contacts",
            image_targets={},
            article_ids_by_source_id={},
            news_id="news-index",
            token_map={},
            unresolved_links=[],
            page_ids_by_url={materializer.normalize("/index.php/услуги", base): "services"},
            unavailable_images=frozenset({base + "missing.jpg", base + "noConflict.jpg"}),
            unavailable_image_alt_omissions={base + "noConflict.jpg": "no conflicts"},
        )
        self.assertIn("{{ url_for('services', anchor='section') }}", result)
        self.assertIn("Исходная подпись", result)
        self.assertNotIn("no conflicts", result)
        self.assertNotIn("<img", result)


if __name__ == "__main__":
    unittest.main()
