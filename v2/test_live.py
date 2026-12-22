from unittest import TestCase
from unittest.mock import patch

from api.search import collection, engine
from v2.crawl import allowed, crawl
from v2.answer import answer


class WebTests(TestCase):
    def test_boundary(self):
        for url in ['http://localhost/', 'https://docs.python.org.other/3/',
                    'https://docs.python.org/3/../dev/', 'https://docs.python.org/3/?a=b']:
            self.assertFalse(allowed(url))

    @patch('v2.crawl.sleep')
    @patch('v2.crawl.fetch')
    def test_robots_and_duplicate_links(self, fetch, sleep):
        fetch.side_effect = ['User-agent: *\nDisallow: /3/private',
            '<title>Index</title><p>Corpus</p><a href="private">x</a>'
            '<a href="ok">a</a><a href="ok#part">b</a>',
            '<title>Page</title><p>Doc</p>']
        result = crawl('https://docs.python.org/3/', 5)
        self.assertEqual(len(result['docs']), 2)
        self.assertEqual(len(result['skipped']), 1)
        self.assertEqual(fetch.call_count, 3)

    def test_separate_collections(self):
        other = collection([dict(url='https://docs.python.org/3/', title='astrolabium', text='astrolabium')])
        self.assertTrue(other.search('astrolabium', 'bm25')['results'])
        self.assertFalse(engine.search('astrolabium', 'bm25')['results'])

    @patch('v2.answer.generate', return_value='Unrelated stuff')
    def test_citation_fallback(self, generate):
        result = answer(engine, 'What is Python?')
        self.assertTrue(result['quoted'])
        self.assertIn(result['answer'], result['source']['text'])
