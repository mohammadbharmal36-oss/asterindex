"""Bounded breadth-first traversal of public documentation."""
from collections import deque
from html.parser import HTMLParser
from time import sleep, monotonic
from urllib.parse import urljoin, urlsplit, urldefrag
from urllib.request import build_opener, HTTPRedirectHandler, Request
from urllib.error import HTTPError
from urllib.robotparser import RobotFileParser
import re

ROOTS = ('https://docs.python.org/3/', 'https://developer.mozilla.org/en-US/docs/',
         'https://www.sqlite.org/')
AGENT = 'AsterIndex/1.0'


def allowed(url):
    if not isinstance(url, str) or len(url) > 350 or not url.startswith(ROOTS):
        return False
    path = urlsplit(url).path
    return bool(re.fullmatch(r'/[a-zA-Z0-9_./~-]*', path) and '..' not in path
                and '?' not in url and '#' not in url and not re.search(
                    r'\.(?!html?$)[a-zA-Z]{2,6}$', path))


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title, self.parts, self.links = [], [], []
        self.tag = ''

    def handle_starttag(self, tag, attrs):
        if tag in ('title', 'p'):
            self.tag = tag
        if tag == 'a' and dict(attrs).get('href'):
            self.links.append(dict(attrs)['href'])

    def handle_endtag(self, tag):
        if tag in ('p', 'title'):
            self.tag = ''

    def handle_data(self, data):
        if self.tag:
            (self.title if self.tag == 'title' else self.parts).append(data)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(url):
    req = Request(url, headers={'User-Agent': AGENT, 'Accept': 'text/html,text/plain'})
    with build_opener(NoRedirect).open(req, timeout=5) as response:
        if response.headers.get_content_type() not in ('text/plain', 'text/html'):
            raise ValueError('Unsupported content type')
        return response.read(850000).decode('utf-8', 'replace')


def crawl(seed, limit):
    if not allowed(seed) or type(limit) is not int or not 1 <= limit <= 5:
        raise ValueError('Use a supported documentation URL and a limit from 1 to 5.')
    rules = RobotFileParser()
    origin = 'https://' + urlsplit(seed).netloc
    try:
        rules.parse(fetch(origin + '/robots.txt').splitlines())
    except HTTPError as e:
        if e.code != 404:
            raise
        rules.allow_all = True
    queue, seen, docs, skipped = deque([seed]), {seed}, [], []
    start = monotonic()
    while queue and len(docs)+len(skipped) < limit and monotonic()-start < 30:
        url = queue.popleft()
        if not rules.can_fetch(AGENT, url):
            skipped.append(url)
            continue
        delay = max(0.6, rules.crawl_delay(AGENT) or 0)
        if delay > 10:
            raise ValueError('This site requires a longer crawl delay.')
        sleep(delay)
        page = Page()
        try:
            page.feed(fetch(url))
        except (OSError, ValueError):
            skipped.append(url)
            continue
        for href in page.links:
            target = urldefrag(urljoin(url, href)).url
            if target.startswith(origin + '/') and allowed(target) and target not in seen:
                seen.add(target)
                queue.append(target)
        text = ' '.join(''.join(page.parts).split())[:3000]
        if text:
            docs.append(dict(url=url, title=''.join(page.title)[:160] or url, text=text))
        else:
            skipped.append(url)
    return dict(docs=docs, skipped=skipped, ms=round((monotonic()-start)*1000))
