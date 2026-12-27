import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class TemplateTest(unittest.TestCase):
    def test_page_render_is_deterministic_and_unchanged(self):
        build_dict = runpy.run_path(str(ROOT / 'tools' / 'build_site.py'))
        render_page = build_dict['render_page']
        page_list = [
            Path('en/contact.html'),
            Path('en/topics.html'),
        ]
        for relative_path in page_list:
            with self.subTest(page=relative_path.as_posix()):
                rendered_html = render_page(relative_path)
                expected_html = (ROOT / relative_path).read_text(encoding='utf-8')
                self.assertEqual(rendered_html, render_page(relative_path))
                self.assertEqual(rendered_html, expected_html)


if __name__ == '__main__':
    unittest.main()
