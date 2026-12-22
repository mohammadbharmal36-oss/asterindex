"""Run the SciFact test split from BEIR. Pass the unzipped dataset directory."""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
from math import log2
import numpy as np
from .search import Engine


def metrics(ids, relevant):
    def dcg(scores):
        return sum(s / log2(i+2) for i, s in enumerate(scores[:10]))
    ideal = dcg(sorted(relevant.values(), reverse=True))
    return (dcg([relevant.get(i, 0) for i in ids]) / ideal,
            len(set(ids[:10]) & relevant.keys()) / len(relevant))


def main(path):
    def read(file):
        with (path / file).open() as f:
            for line in f:
                yield json.loads(line)
    queries = {x['_id']: x['text'] for x in read('queries.jsonl')}
    judgments = defaultdict(dict)
    with (path / 'qrels/test.tsv').open() as f:
        rows = csv.reader(f, delimiter='\t')
        next(rows)
        for q, d, score in rows:
            if int(score) > 0:
                judgments[q][d] = int(score)
    docs = [dict(id=x['_id'], title=x['title'], text=x['text']) for x in read('corpus.jsonl')]
    print(len(docs), 'documents,', len(judgments), 'queries', flush=True)
    engine = Engine(docs)
    for mode in ('bm25', 'dense', 'hybrid', 'rerank'):
        rows = []
        for q, relevant in judgments.items():
            r = engine.search(queries[q], mode)
            rows.append((*metrics([d['id'] for d in r['results']], relevant), r['ms']))
        a = np.asarray(rows)
        print(mode, 'nDCG@10 %.4f Recall@10 %.4f p95 %.2f ms' %
              (*a[:, :2].mean(0), np.percentile(a[:, 2], 95)), flush=True)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
