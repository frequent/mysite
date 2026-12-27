import re
import runpy
import unittest
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SITE_ROOT = ROOT / 'dist'
runpy.run_path(str(ROOT / 'tools' / 'build_site.py'))['main']()
BASE_URL = 'https://svenfranck.eu/'
HTML_FILE_LIST = sorted(SITE_ROOT.rglob('*.html'))
PUBLIC_PAGE_LIST = sorted(
    path for path in HTML_FILE_LIST
    if path.name != 'gadget_sven_style.html'
)
FEED_LIST = ['feed.xml', 'en/feed.xml', 'de/feed.xml']
CUSTOM_META_URL = re.compile(
    r'<meta\b[^>]*\bname\s*=\s*(["\'])url\1',
    re.IGNORECASE,
)


def expected_url(path):
    rel = path.relative_to(SITE_ROOT).as_posix()
    if rel == 'index.html':
        return BASE_URL
    if rel.endswith('/index.html'):
        rel = rel[:-len('index.html')]
    return (BASE_URL + rel).replace(' ', '%20')


def is_local_url(url):
    return urlsplit(url).netloc == 'svenfranck.eu'


def local_target(url):
    parts = urlsplit(url)
    if parts.netloc != 'svenfranck.eu':
        return None
    target = SITE_ROOT / unquote(parts.path).lstrip('/')
    if parts.path.endswith('/') or target.is_dir():
        target = target / 'index.html'
    return target


def resolve_reference(page, reference):
    page_url = urljoin(BASE_URL, page.relative_to(SITE_ROOT).as_posix())
    return urljoin(page_url, reference.strip())


def assert_resolves(test, source, kind, reference, url):
    target = local_target(url)
    test.assertIsNotNone(
        target,
        f'{source}: {kind} {reference!r} is not a local URL: {url}',
    )
    test.assertTrue(
        target.is_file(),
        f'{source}: {kind} {reference!r} resolves to {url}, missing {target}',
    )


class ReferenceParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.reference_list = []

    def handle_starttag(self, tag, attr_dict):
        attr_dict = dict(attr_dict)
        if tag == 'a' and attr_dict.get('href'):
            self.reference_list.append(('link', attr_dict['href']))
        if tag == 'link' and attr_dict.get('href'):
            rel_list = attr_dict.get('rel', '').split()
            is_metadata_alternate = (
                'alternate' in rel_list
                and attr_dict.get('type') is None
                and attr_dict.get('hreflang')
            )
            if 'canonical' not in rel_list and not is_metadata_alternate:
                self.reference_list.append(('resource', attr_dict['href']))
        if tag == 'body':
            for name in ('data-nostyle-css-url', 'data-nostyle-gadget-url'):
                if attr_dict.get(name):
                    self.reference_list.append(('resource', attr_dict[name]))
        if tag == 'source' and attr_dict.get('srcset'):
            self.reference_list.append(('srcset', attr_dict['srcset']))
        if tag == 'meta':
            key = attr_dict.get('property') or attr_dict.get('name')
            if key in ('og:image', 'og:image:url', 'twitter:image', 'twitter:image:src') and attr_dict.get('content'):
                self.reference_list.append(('resource', attr_dict['content']))
        if tag in ('script', 'img', 'input', 'source', 'video', 'audio', 'iframe', 'embed', 'object', 'form'):
            for name in ('src', 'poster', 'data', 'action'):
                if attr_dict.get(name):
                    self.reference_list.append(('resource', attr_dict[name]))


@lru_cache(maxsize=None)
def get_reference_list(page):
    parser = ReferenceParser()
    parser.feed(page.read_text(encoding='utf-8'))
    result_list = []
    for kind, value in parser.reference_list:
        if kind != 'srcset':
            result_list.append((kind, value))
            continue
        for candidate in value.split(','):
            candidate = candidate.strip()
            if candidate:
                result_list.append(('resource', candidate.split()[0]))
    return result_list


class MetadataParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.html_lang = None
        self.canonical_list = []
        self.og_url_list = []
        self.twitter_url_list = []
        self.alternate_list = []

    def handle_starttag(self, tag, attr_dict):
        attr_dict = dict(attr_dict)
        if tag == 'html':
            self.html_lang = attr_dict.get('lang')
        elif tag == 'link' and attr_dict.get('rel') == 'canonical':
            self.canonical_list.append(attr_dict.get('href'))
        elif tag == 'link' and attr_dict.get('rel') == 'alternate' and attr_dict.get('type') is None and attr_dict.get('hreflang'):
            self.alternate_list.append((attr_dict['hreflang'], attr_dict.get('href')))
        elif tag == 'meta':
            key = attr_dict.get('property') or attr_dict.get('name')
            if key == 'og:url':
                self.og_url_list.append(attr_dict.get('content'))
            elif key == 'twitter:url':
                self.twitter_url_list.append(attr_dict.get('content'))


@lru_cache(maxsize=None)
def metadata(page):
    parser = MetadataParser()
    parser.feed(page.read_text(encoding='utf-8'))
    return parser


PUBLIC_PAGE_BY_URL_DICT = {
    unquote(expected_url(page)): page
    for page in PUBLIC_PAGE_LIST
}


def get_self_lang_list(page):
    own_url = unquote(expected_url(page))
    return [
        lang
        for lang, url in metadata(page).alternate_list
        if unquote(url) == own_url
    ]


@lru_cache(maxsize=1)
def get_sitemap_reference_list():
    root = ET.parse(SITE_ROOT / 'sitemap.xml').getroot()
    reference_list = []
    for element in root.iter():
        tag = element.tag.rsplit('}', 1)[-1]
        if tag == 'loc' and element.text:
            reference_list.append(element.text.strip())
        elif tag == 'link' and element.get('href'):
            reference_list.append(element.get('href').strip())
    return reference_list


def feed_channel(rel):
    return ET.parse(SITE_ROOT / rel).getroot().find('channel')


class LinkTests(unittest.TestCase):
    def test_internal_links_resolve(self):
        for page in HTML_FILE_LIST:
            rel = page.relative_to(SITE_ROOT).as_posix()
            for kind, reference in get_reference_list(page):
                if kind != 'link':
                    continue
                url = resolve_reference(page, reference)
                if not is_local_url(url):
                    continue
                with self.subTest(page=rel, reference=reference):
                    assert_resolves(self, rel, kind, reference, url)

    def test_local_resources_resolve(self):
        for page in HTML_FILE_LIST:
            rel = page.relative_to(SITE_ROOT).as_posix()
            for kind, reference in get_reference_list(page):
                if kind != 'resource':
                    continue
                url = resolve_reference(page, reference)
                if not is_local_url(url):
                    continue
                with self.subTest(page=rel, reference=reference):
                    assert_resolves(self, rel, kind, reference, url)


class SitemapFeedTests(unittest.TestCase):
    def test_sitemap_references_resolve(self):
        for url in get_sitemap_reference_list():
            with self.subTest(url=url):
                assert_resolves(self, 'sitemap.xml', 'sitemap URL', url, url)

    def test_sitemap_covers_public_pages(self):
        covered_url_set = {unquote(url) for url in get_sitemap_reference_list()}
        for page in PUBLIC_PAGE_LIST:
            rel = page.relative_to(SITE_ROOT).as_posix()
            with self.subTest(page=rel):
                self.assertIn(unquote(expected_url(page)), covered_url_set)

    def test_feeds_parse_and_have_correct_self_links(self):
        for rel in FEED_LIST:
            with self.subTest(feed=rel):
                channel = feed_channel(rel)
                self_link_list = [
                    element.get('href')
                    for element in channel.iter()
                    if element.tag.rsplit('}', 1)[-1] == 'link'
                    and element.get('rel') == 'self'
                ]
                self.assertEqual(self_link_list, [expected_url(SITE_ROOT / rel)])

    def test_feed_item_links_match_guids_and_have_no_whitespace(self):
        for rel in FEED_LIST:
            for index, item in enumerate(feed_channel(rel).findall('item'), 1):
                link = item.findtext('link')
                guid = item.findtext('guid')
                with self.subTest(feed=rel, item=index):
                    self.assertIsNotNone(link)
                    self.assertEqual(link, guid)
                    self.assertFalse(any(character.isspace() for character in link))
                    if guid:
                        self.assertFalse(any(character.isspace() for character in guid))

    def test_feed_item_targets_resolve(self):
        for rel in FEED_LIST:
            feed_url = expected_url(SITE_ROOT / rel)
            for index, item in enumerate(feed_channel(rel).findall('item'), 1):
                link = item.findtext('link')
                if not link:
                    continue
                url = urljoin(feed_url, link)
                if not is_local_url(url):
                    continue
                with self.subTest(feed=rel, item=index, url=url):
                    assert_resolves(self, rel, 'feed item link', link, url)


class MetadataTests(unittest.TestCase):
    def test_canonical_and_social_urls_are_self_referential(self):
        for page in PUBLIC_PAGE_LIST:
            rel = page.relative_to(SITE_ROOT).as_posix()
            expected = expected_url(page)
            parser = metadata(page)
            with self.subTest(page=rel):
                self.assertEqual(parser.canonical_list, [expected])
                self.assertEqual(parser.og_url_list, [expected])
                self.assertEqual(parser.twitter_url_list, [expected])
                self.assertEqual(local_target(expected), page)

    def test_hreflang_targets_resolve(self):
        for page in PUBLIC_PAGE_LIST:
            rel = page.relative_to(SITE_ROOT).as_posix()
            for lang, url in metadata(page).alternate_list:
                with self.subTest(page=rel, lang=lang, url=url):
                    self.assertIn(unquote(url), PUBLIC_PAGE_BY_URL_DICT)

    def test_hreflang_self_reference_present(self):
        for page in PUBLIC_PAGE_LIST:
            rel = page.relative_to(SITE_ROOT).as_posix()
            with self.subTest(page=rel):
                self.assertTrue(
                    get_self_lang_list(page),
                    f'{rel} has no hreflang self-reference for {expected_url(page)}',
                )

    def test_hreflang_target_language_matches_cluster(self):
        for page in PUBLIC_PAGE_LIST:
            rel = page.relative_to(SITE_ROOT).as_posix()
            for lang, url in metadata(page).alternate_list:
                target = PUBLIC_PAGE_BY_URL_DICT.get(unquote(url))
                with self.subTest(page=rel, lang=lang, url=url):
                    self.assertIsNotNone(target)
                    self.assertIn(lang, get_self_lang_list(target))

    def test_hreflang_clusters_are_reciprocal(self):
        for source in PUBLIC_PAGE_LIST:
            source_rel = source.relative_to(SITE_ROOT).as_posix()
            source_lang_list = get_self_lang_list(source)
            if not source_lang_list:
                continue
            own_url = unquote(expected_url(source))
            for target_lang, url in metadata(source).alternate_list:
                target = PUBLIC_PAGE_BY_URL_DICT.get(unquote(url))
                if target is None:
                    continue
                target_rel = target.relative_to(SITE_ROOT).as_posix()
                for source_lang in source_lang_list:
                    back_url_set = {
                        unquote(back_url)
                        for lang, back_url in metadata(target).alternate_list
                        if lang == source_lang
                    }
                    with self.subTest(source=source_rel, source_lang=source_lang, target=target_rel, target_lang=target_lang):
                        self.assertIn(own_url, back_url_set)

    def test_html_lang_matches_self_hreflang(self):
        for page in PUBLIC_PAGE_LIST:
            rel = page.relative_to(SITE_ROOT).as_posix()
            with self.subTest(page=rel):
                self.assertEqual(
                    get_self_lang_list(page),
                    [metadata(page).html_lang],
                    f'{rel} must have exactly one self-hreflang matching its HTML language',
                )

    def test_custom_meta_url_is_absent(self):
        for page in HTML_FILE_LIST:
            rel = page.relative_to(SITE_ROOT).as_posix()
            with self.subTest(page=rel):
                self.assertIsNone(CUSTOM_META_URL.search(page.read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
