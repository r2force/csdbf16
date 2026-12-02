from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from clean_legacy_markup import clean_page


class CleanLegacyMarkupTests(unittest.TestCase):
    def test_clean_markup_preserves_text_structure_and_functional_attributes(self):
        source = (
            '<style>p { font-size: 20pt; }</style>\n'
            '<CENTER><FONT size="4" face="Times" color="red" id="chapter">Текст</FONT></CENTER>\n'
            '<table width="90%" cellspacing="5" border="0"><tr><td align="left" rowspan="2">'
            '<legacy-widget><img width="300" height="200" border="0" alt="Подпись" '
            'src="{{ asset_url("images/picture.jpg") }}" STYLE="border: 0"></legacy-widget>'
            '<a href="{{ url_for(\'article-1\') }}">Читать</a>{loadposition toolbar}</td></tr></table>\n'
        )
        expected = (
            '\n<div><span id="chapter">Текст</span></div>\n'
            '<table><tr><td rowspan="2"><img width="300" height="200" alt="Подпись" '
            'src="{{ asset_url("images/picture.jpg") }}"><a href="{{ url_for(\'article-1\') }}">'
            'Читать</a></td></tr></table>\n'
        )
        self.assertEqual(clean_page(source, markdown=True), expected)
        self.assertEqual(clean_page(expected, markdown=True), expected)

    def test_preserves_front_matter_code_and_supported_components(self):
        protected = (
            '---\ntitle: "Пример <font>"\n---\n\n'
            'Параграф с `<p style="color: red">` и `{loadmodule x}`.\n\n'
            '```html\n<font size="4">Образец</font>\n```\n\n'
            '    <p align="left">Образец</p>\n\n'
            '{{ component("callout", text="<font color=red>") }}\n\n'
            '<site-widget data-afcms-component="example">Рабочий виджет</site-widget>\n\n'
        )
        self.assertEqual(
            clean_page(protected + '<p style="color: red">Текст</p>\n', markdown=True),
            protected + '<p>Текст</p>\n',
        )
