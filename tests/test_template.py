import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class TemplateTest(unittest.TestCase):
    def test_contact_page_render_is_deterministic_and_unchanged(self):
        build_dict = runpy.run_path(str(ROOT / 'tools' / 'build_site.py'))
        render_page = build_dict['render_page']
        relative_path = Path('en/contact.html')
        rendered_html = render_page(relative_path)
        expected_html = (ROOT / 'en' / 'contact.html').read_text(encoding='utf-8')
        self.assertEqual(rendered_html, render_page(relative_path))
        self.assertEqual(rendered_html, expected_html)


if __name__ == '__main__':
    unittest.main()
