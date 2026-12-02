from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from format_article_media import format_media


class FormatArticleMediaTests(unittest.TestCase):
    def test_keeps_photo_order_with_insertions_before_image_dimension_edits(self):
        image = '<img src="{{ asset_url(\'images/example.png\') }}" alt="Фото" width="10">'
        source = f'---\ntitle: Фото\n---\n\n<table><tbody><tr><td>{image}</td><td></td></tr></tbody></table>\n'
        with TemporaryDirectory() as directory:
            assets = Path(directory)
            (assets / 'images').mkdir()
            Image.new('RGB', (30, 20)).save(assets / 'images/example.png')
            result = format_media(source, assets)
            self.assertEqual(result, source.replace('<table>', '<table data-photo-gallery role="presentation">').replace('width="10"', 'width="30" height="20"'))
            self.assertEqual(format_media(result, assets), result)

    def test_does_not_turn_a_table_with_text_or_header_cells_into_a_gallery(self):
        text_table = '<table><tr><td>Значение</td><td><img src="/example.png"></td></tr></table>'
        header_table = '<table><tr><th></th><td><img src="/example.png"></td></tr></table>'
        for source in (text_table, header_table):
            self.assertEqual(format_media(source, Path('assets')), source)
