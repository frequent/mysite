import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD_DICT = runpy.run_path(str(ROOT / 'tools' / 'build_site.py'))


def setUpModule():
    BUILD_DICT['main']()


class TemplateTest(unittest.TestCase):
    def test_page_render_is_deterministic_and_matches_build(self):
        get_page_list = BUILD_DICT['get_page_list']
        render_page = BUILD_DICT['render_page']
        for relative_path in get_page_list():
            with self.subTest(page=relative_path.as_posix()):
                rendered_html = render_page(relative_path)
                expected_html = (ROOT / 'dist' / relative_path).read_text(encoding='utf-8')
                self.assertEqual(rendered_html, render_page(relative_path))
                self.assertEqual(rendered_html, expected_html)

    def test_build_contains_exact_runtime_file_set(self):
        static_root = ROOT / 'static'
        output_root = ROOT / 'dist'
        static_path_list = sorted(
            path for path in static_root.rglob('*')
            if path.is_file()
        )
        expected_path_set = {
            path.relative_to(static_root).as_posix()
            for path in static_path_list
        }
        expected_path_set.update(
            path.as_posix() for path in BUILD_DICT['get_page_list']()
        )
        actual_path_set = {
            path.relative_to(output_root).as_posix()
            for path in output_root.rglob('*')
            if path.is_file()
        }
        self.assertEqual(actual_path_set, expected_path_set)
        for static_path in static_path_list:
            relative_path = static_path.relative_to(static_root)
            with self.subTest(static_file=relative_path.as_posix()):
                self.assertEqual(
                    (output_root / relative_path).read_bytes(),
                    static_path.read_bytes(),
                )


if __name__ == '__main__':
    unittest.main()
