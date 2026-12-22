import unittest
from .evaluate import metrics
from .search import Engine, MODES, corpus, fuse


class SearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = Engine(list(corpus()))

    def test_modes(self):
        for mode in MODES:
            with self.subTest(mode=mode):
                result = self.engine.search('inverted index', mode)
                scores = [hit['score'] for hit in result['results']]
                self.assertTrue(scores)
                self.assertEqual(scores, sorted(scores, reverse=True))
                self.assertNotIn('secret', [doc['id'] for doc in self.engine.docs])

    def test_keywords(self):
        self.assertEqual(self.engine.search('inverted index', 'bm25')['results'][0]['id'],
                         'inverted-index')
        self.assertEqual(self.engine.search('zzxxqqww', 'bm25')['results'], [])

    def test_validation(self):
        for query, mode in [(' ', 'dense'), ('x'*301, 'dense'), ('test', 'invalid')]:
            with self.assertRaises(ValueError):
                self.engine.search(query, mode)

    def test_fusion(self):
        hits = fuse([(5, 9), (3, 2)], [(3, .5), (7, .2)])
        self.assertEqual(hits[0][0], 3)
        self.assertAlmostEqual(hits[0][1], 1/61 + 1/62)

    def test_metrics(self):
        self.assertEqual(metrics(['a'], {'a': 1}), (1, 1))
        self.assertEqual(metrics(['b'], {'a': 1}), (0, 0))
