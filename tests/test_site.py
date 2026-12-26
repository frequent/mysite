import re
import unittest
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
BASE_URL = 'https://svenfranck.eu/'
HTML_FILES = sorted(
    path for path in ROOT.rglob('*.html')
    if '.git' not in path.parts
)
PUBLIC_PAGES = sorted(
    path for path in HTML_FILES
    if 'temp' not in path.parts and path.name != 'gadget_sven_style.html'
)
FEEDS = ('feed.xml', 'en/feed.xml', 'de/feed.xml')
CUSTOM_META_URL = re.compile(
    r'<meta\b[^>]*\bname\s*=\s*(["\'])url\1',
    re.IGNORECASE,
)


def expected_url(path):
    rel = path.relative_to(ROOT).as_posix()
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
    target = ROOT / unquote(parts.path).lstrip('/')
    if parts.path.endswith('/') or target.is_dir():
        target = target / 'index.html'
    return target


def resolve_reference(page, reference):
    page_url = urljoin(BASE_URL, page.relative_to(ROOT).as_posix())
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
        self.references = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'a' and attrs.get('href'):
            self.references.append(('link', attrs['href']))
        if tag == 'link' and attrs.get('href'):
            rel = attrs.get('rel', '').split()
            is_metadata_alternate = (
                'alternate' in rel
                and attrs.get('type') is None
                and attrs.get('hreflang')
            )
            if 'canonical' not in rel and not is_metadata_alternate:
                self.references.append(('resource', attrs['href']))
        if tag == 'body':
            for name in ('data-nostyle-css-url', 'data-nostyle-gadget-url'):
                if attrs.get(name):
                    self.references.append(('resource', attrs[name]))
        if tag == 'source' and attrs.get('srcset'):
            self.references.append(('srcset', attrs['srcset']))
        if tag == 'meta':
            key = attrs.get('property') or attrs.get('name')
            if key in ('og:image', 'og:image:url', 'twitter:image', 'twitter:image:src') and attrs.get('content'):
                self.references.append(('resource', attrs['content']))
        if tag in ('script', 'img', 'input', 'source', 'video', 'audio', 'iframe', 'embed', 'object', 'form'):
            for name in ('src', 'poster', 'data', 'action'):
                if attrs.get(name):
                    self.references.append(('resource', attrs[name]))


@lru_cache(maxsize=None)
def references(page):
    parser = ReferenceParser()
    parser.feed(page.read_text(encoding='utf-8'))
    result = []
    for kind, value in parser.references:
        if kind != 'srcset':
            result.append((kind, value))
            continue
        for candidate in value.split(','):
            candidate = candidate.strip()
            if candidate:
                result.append(('resource', candidate.split()[0]))
    return result


class MetadataParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.html_lang = None
        self.canonicals = []
        self.og_urls = []
        self.twitter_urls = []
        self.alternates = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'html':
            self.html_lang = attrs.get('lang')
        elif tag == 'link' and attrs.get('rel') == 'canonical':
            self.canonicals.append(attrs.get('href'))
        elif tag == 'link' and attrs.get('rel') == 'alternate' and attrs.get('type') is None and attrs.get('hreflang'):
            self.alternates.append((attrs['hreflang'], attrs.get('href')))
        elif tag == 'meta':
            key = attrs.get('property') or attrs.get('name')
            if key == 'og:url':
                self.og_urls.append(attrs.get('content'))
            elif key == 'twitter:url':
                self.twitter_urls.append(attrs.get('content'))


@lru_cache(maxsize=None)
def metadata(page):
    parser = MetadataParser()
    parser.feed(page.read_text(encoding='utf-8'))
    return parser


PUBLIC_BY_URL = {
    unquote(expected_url(page)): page
    for page in PUBLIC_PAGES
}


def self_langs(page):
    own_url = unquote(expected_url(page))
    return [
        lang
        for lang, url in metadata(page).alternates
        if unquote(url) == own_url
    ]


@lru_cache(maxsize=1)
def sitemap_references():
    root = ET.parse(ROOT / 'sitemap.xml').getroot()
    references = []
    for element in root.iter():
        tag = element.tag.rsplit('}', 1)[-1]
        if tag == 'loc' and element.text:
            references.append(element.text.strip())
        elif tag == 'link' and element.get('href'):
            references.append(element.get('href').strip())
    return references


def feed_channel(rel):
    return ET.parse(ROOT / rel).getroot().find('channel')


class LinkTests(unittest.TestCase):
    def test_internal_links_resolve(self):
        for page in HTML_FILES:
            rel = page.relative_to(ROOT).as_posix()
            for kind, reference in references(page):
                if kind != 'link':
                    continue
                url = resolve_reference(page, reference)
                if not is_local_url(url):
                    continue
                with self.subTest(page=rel, reference=reference):
                    assert_resolves(self, rel, kind, reference, url)

    def test_local_resources_resolve(self):
        for page in HTML_FILES:
            rel = page.relative_to(ROOT).as_posix()
            for kind, reference in references(page):
                if kind != 'resource':
                    continue
                url = resolve_reference(page, reference)
                if not is_local_url(url):
                    continue
                with self.subTest(page=rel, reference=reference):
                    assert_resolves(self, rel, kind, reference, url)


class SitemapFeedTests(unittest.TestCase):
    def test_sitemap_references_resolve(self):
        for url in sitemap_references():
            with self.subTest(url=url):
                assert_resolves(self, 'sitemap.xml', 'sitemap URL', url, url)

    def test_sitemap_covers_public_pages(self):
        covered = {unquote(url) for url in sitemap_references()}
        for page in PUBLIC_PAGES:
            rel = page.relative_to(ROOT).as_posix()
            with self.subTest(page=rel):
                self.assertIn(unquote(expected_url(page)), covered)

    def test_feeds_parse_and_have_correct_self_links(self):
        for rel in FEEDS:
            with self.subTest(feed=rel):
                channel = feed_channel(rel)
                self_links = [
                    element.get('href')
                    for element in channel.iter()
                    if element.tag.rsplit('}', 1)[-1] == 'link'
                    and element.get('rel') == 'self'
                ]
                self.assertEqual(self_links, [expected_url(ROOT / rel)])

    def test_feed_item_links_match_guids_and_have_no_whitespace(self):
        for rel in FEEDS:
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
        for rel in FEEDS:
            feed_url = expected_url(ROOT / rel)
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
        for page in PUBLIC_PAGES:
            rel = page.relative_to(ROOT).as_posix()
            expected = expected_url(page)
            parser = metadata(page)
            with self.subTest(page=rel):
                self.assertEqual(parser.canonicals, [expected])
                self.assertEqual(parser.og_urls, [expected])
                self.assertEqual(parser.twitter_urls, [expected])
                self.assertEqual(local_target(expected), page)

    def test_hreflang_targets_resolve(self):
        for page in PUBLIC_PAGES:
            rel = page.relative_to(ROOT).as_posix()
            for lang, url in metadata(page).alternates:
                with self.subTest(page=rel, lang=lang, url=url):
                    self.assertIn(unquote(url), PUBLIC_BY_URL)

    def test_hreflang_self_reference_present(self):
        for page in PUBLIC_PAGES:
            rel = page.relative_to(ROOT).as_posix()
            with self.subTest(page=rel):
                self.assertTrue(
                    self_langs(page),
                    f'{rel} has no hreflang self-reference for {expected_url(page)}',
                )

    def test_hreflang_target_language_matches_cluster(self):
        for page in PUBLIC_PAGES:
            rel = page.relative_to(ROOT).as_posix()
            for lang, url in metadata(page).alternates:
                target = PUBLIC_BY_URL.get(unquote(url))
                with self.subTest(page=rel, lang=lang, url=url):
                    self.assertIsNotNone(target)
                    self.assertIn(lang, self_langs(target))

    def test_hreflang_clusters_are_reciprocal(self):
        for source in PUBLIC_PAGES:
            source_rel = source.relative_to(ROOT).as_posix()
            source_langs = self_langs(source)
            if not source_langs:
                continue
            own_url = unquote(expected_url(source))
            for target_lang, url in metadata(source).alternates:
                target = PUBLIC_BY_URL.get(unquote(url))
                if target is None:
                    continue
                target_rel = target.relative_to(ROOT).as_posix()
                for source_lang in source_langs:
                    back_urls = {
                        unquote(back_url)
                        for lang, back_url in metadata(target).alternates
                        if lang == source_lang
                    }
                    with self.subTest(source=source_rel, source_lang=source_lang, target=target_rel, target_lang=target_lang):
                        self.assertIn(own_url, back_urls)

    def test_html_lang_matches_self_hreflang(self):
        for page in PUBLIC_PAGES:
            rel = page.relative_to(ROOT).as_posix()
            with self.subTest(page=rel):
                self.assertIn(metadata(page).html_lang, self_langs(page))

    def test_custom_meta_url_is_absent(self):
        for page in HTML_FILES:
            rel = page.relative_to(ROOT).as_posix()
            with self.subTest(page=rel):
                self.assertIsNone(CUSTOM_META_URL.search(page.read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
