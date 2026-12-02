import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from verify_migration import new_publications, parse, semantic_tags, verify_article_structure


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

    def test_accepts_unmapped_new_news_and_rejects_unmapped_imports(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "site.yml").write_text(
                "cms:\n  version: 1\nsite:\n  name: Test\n  base_url: https://example.test\n", encoding="utf-8"
            )
            article = root / "content/articles/news/extra.md"
            article.parent.mkdir(parents=True)
            front = "id: extra\ntitle: Новость\nstatus: published\ndate: 2026-12-02\n"
            published = {"home": {"url": "/"}, "extra": {"url": "/articles/news/extra/"}}
            source_home = "https://old.example.test/"
            article.write_text(f"---\n{front}---\n\nТекст.\n", encoding="utf-8")
            self.assertEqual([page.id for page in new_publications(root, published, {"home"}, source_home)], ["extra"])
            metadata = f"metadata:\n  source_url: {source_home}imported-news\n"
            article.write_text(f"---\n{front}{metadata}---\n\nТекст.\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Migrated page is missing from the URL map: extra"):
                new_publications(root, published, {"home"}, source_home)
