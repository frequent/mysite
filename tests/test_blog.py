import runpy
import unittest
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SITE_ROOT = ROOT / 'dist'
BASE_URL = 'https://svenfranck.eu/'
LANGUAGE_DICT = {
    'fr': {
        'blog_path': 'blog.html',
        'front_path': 'index.html',
        'project_path': 'projets/jumpstartEU.html',
        'post_root': 'blog',
        'page_url': 'https://svenfranck.eu/blog.html',
    },
    'en': {
        'blog_path': 'en/blog.html',
        'front_path': 'en/index.html',
        'project_path': 'en/projects/jumpstartEU.html',
        'post_root': 'en/blog',
        'page_url': 'https://svenfranck.eu/en/blog.html',
    },
    'de': {
        'blog_path': 'de/blog.html',
        'front_path': 'de/index.html',
        'project_path': 'de/projekte/jumpstartEU.html',
        'post_root': 'de/blog',
        'page_url': 'https://svenfranck.eu/de/blog.html',
    },
}


def setUpModule():
    runpy.run_path(str(ROOT / 'tools' / 'build_site.py'))['main']()


class CardParser(HTMLParser):
    def __init__(self, page_url):
        super().__init__(convert_charrefs=True)
        self.page_url = page_url
        self.card_list = []
        self.current_card_dict = None
        self.li_depth = 0

    def handle_starttag(self, tag, attr_list):
        attr_dict = dict(attr_list)
        class_set = set(attr_dict.get('class', '').split())
        if tag == 'li':
            if self.current_card_dict is None and 'h-entry' in class_set:
                self.current_card_dict = {'class_set': class_set, 'url': None}
                self.li_depth = 1
            elif self.current_card_dict is not None:
                self.li_depth += 1
        if (
            tag == 'a'
            and self.current_card_dict is not None
            and 'u-url' in class_set
            and attr_dict.get('href')
        ):
            self.current_card_dict['url'] = unquote(
                urljoin(self.page_url, attr_dict['href'])
            )

    def handle_endtag(self, tag):
        if tag != 'li' or self.current_card_dict is None:
            return
        self.li_depth -= 1
        if self.li_depth == 0:
            self.card_list.append(self.current_card_dict)
            self.current_card_dict = None


class AlternateParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.alternate_dict = {}

    def handle_starttag(self, tag, attr_list):
        attr_dict = dict(attr_list)
        if (
            tag == 'link'
            and attr_dict.get('rel') == 'alternate'
            and attr_dict.get('type') is None
            and attr_dict.get('hreflang')
        ):
            self.alternate_dict[attr_dict['hreflang']] = attr_dict.get('href')


def get_card_list(path, page_url):
    parser = CardParser(page_url)
    parser.feed(path.read_text(encoding='utf-8'))
    return parser.card_list


def get_alternate_dict(path):
    parser = AlternateParser()
    parser.feed(path.read_text(encoding='utf-8'))
    return parser.alternate_dict


def get_post_url(path):
    return unquote(urljoin(BASE_URL, path.relative_to(SITE_ROOT).as_posix()))


class BlogTests(unittest.TestCase):
    def test_blog_post_language_clusters_are_complete(self):
        for language, config_dict in LANGUAGE_DICT.items():
            post_path_list = sorted((SITE_ROOT / config_dict['post_root']).glob('*.html'))
            self.assertTrue(post_path_list)
            for post_path in post_path_list:
                with self.subTest(language=language, post=post_path.name):
                    self.assertEqual(
                        set(get_alternate_dict(post_path)),
                        {'fr', 'en', 'de'},
                    )

    def test_blog_indexes_cover_every_post_exactly_once(self):
        for language, config_dict in LANGUAGE_DICT.items():
            with self.subTest(language=language):
                post_path_list = sorted((SITE_ROOT / config_dict['post_root']).glob('*.html'))
                expected_url_list = [get_post_url(path) for path in post_path_list]
                card_list = get_card_list(
                    SITE_ROOT / config_dict['blog_path'],
                    config_dict['page_url'],
                )
                card_url_list = [card_dict['url'] for card_dict in card_list]
                self.assertEqual(len(card_url_list), len(set(card_url_list)))
                self.assertEqual(set(card_url_list), set(expected_url_list))
                self.assertEqual(len(card_url_list), len(expected_url_list))

    def test_front_and_project_pages_match_latest_blog_index_cards(self):
        for language, config_dict in LANGUAGE_DICT.items():
            with self.subTest(language=language):
                blog_card_list = get_card_list(
                    SITE_ROOT / config_dict['blog_path'],
                    config_dict['page_url'],
                )
                expected_url_list = [card_dict['url'] for card_dict in blog_card_list[:2]]
                front_card_list = get_card_list(
                    SITE_ROOT / config_dict['front_path'],
                    config_dict['page_url'],
                )
                project_card_list = get_card_list(
                    SITE_ROOT / config_dict['project_path'],
                    config_dict['page_url'],
                )
                self.assertEqual(len(front_card_list), 2)
                self.assertEqual(len(project_card_list), 2)
                self.assertEqual(
                    [card_dict['url'] for card_dict in front_card_list],
                    expected_url_list,
                )
                self.assertEqual(
                    [card_dict['url'] for card_dict in project_card_list],
                    expected_url_list,
                )

    def test_feeds_have_twenty_unique_items_in_reverse_chronological_order(self):
        for feed_path in ['feed.xml', 'en/feed.xml', 'de/feed.xml']:
            with self.subTest(feed=feed_path):
                channel = ET.parse(SITE_ROOT / feed_path).getroot().find('channel')
                item_list = channel.findall('item')
                link_list = [item.findtext('link') for item in item_list]
                date_list = [parsedate_to_datetime(item.findtext('pubDate')) for item in item_list]
                build_date = parsedate_to_datetime(channel.findtext('lastBuildDate'))
                self.assertEqual(len(item_list), 20)
                self.assertEqual(len(link_list), len(set(link_list)))
                self.assertEqual(date_list, sorted(date_list, reverse=True))
                self.assertEqual(build_date, date_list[0])


if __name__ == '__main__':
    unittest.main()
