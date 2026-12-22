import ctypes as ct
import html
import weakref
import re
from pathlib import Path
from time import perf_counter

import faiss
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

ROOT = Path(__file__).resolve().parent
MODES = ('bm25', 'tfidf', 'dense', 'hybrid', 'rerank')


def corpus():
    for file in sorted((ROOT.parent / 'public/corpus').glob('*.html')):
        raw = file.read_text()
        title = re.search(r'<title>(.*?)</title>', raw, re.S)[1]
        text = ' '.join(re.findall(r'<p>(.*?)</p>', raw, re.S))
        yield dict(id=file.stem, title=html.unescape(title),
                   text=html.unescape(re.sub('<[^>]+>', '', text)),
                   url='/corpus/' + file.name)


class Model:
    def __init__(self, name):
        path = ROOT / 'models' / name
        self.tokenizer = Tokenizer.from_file(str(path.with_suffix('.json')))
        self.tokenizer.enable_padding()
        self.tokenizer.enable_truncation(max_length=256)
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        self.session = ort.InferenceSession(str(path.with_suffix('.onnx')), opts)

    def __call__(self, texts):
        batch = self.tokenizer.encode_batch(texts)
        attrs = dict(input_ids='ids', attention_mask='attention_mask', token_type_ids='type_ids')
        feed = {i.name: np.asarray([getattr(x, attrs[i.name]) for x in batch], dtype=np.int64)
                for i in self.session.get_inputs()}
        output = self.session.run(None, feed)[0]
        if output.ndim == 2:
            return output.ravel()
        mask = feed['attention_mask'][:, :, None].astype('float32')
        pooled = (output * mask).sum(1) / mask.sum(1)
        faiss.normalize_L2(pooled)
        return pooled


def fuse(*lists):
    scores = {}
    for hits in lists:
        for rank, (i, _) in enumerate(hits, 1):
            scores[i] = scores.get(i, 0) + 1 / (60 + rank)
    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))


class Engine:
    """Each collection owns its native index. Share models and cached base vectors."""
    def __init__(self, docs, base=None):
        self.docs = docs
        self.texts = [d['title'] + ' ' + d['text'] for d in docs]
        self.lib = ct.CDLL(str(ROOT / 'core.so'))
        self.lib.create_index.restype = ct.c_void_p
        self.lib.free_index.argtypes = [ct.c_void_p]
        self.lib.free_index.restype = None
        self.handle = self.lib.create_index()
        weakref.finalize(self, self.lib.free_index, self.handle)
        self.lib.add.argtypes = [ct.c_void_p, ct.c_int, ct.c_char_p, ct.c_char_p]
        self.lib.scores.argtypes = [ct.c_void_p, ct.c_char_p, ct.c_int, np.ctypeslib.ndpointer(np.float64)]
        self.lib.add.restype = self.lib.scores.restype = None
        for i, d in enumerate(docs):
            self.lib.add(self.handle, i, d['title'].encode(), d['text'].encode())
        self.encoder = base.encoder if base else Model('dense')
        self.ranker = base.ranker if base else Model('rank')
        self.index = faiss.clone_index(base.index) if base else faiss.IndexFlatIP(384)
        for i in range(len(base.docs) if base else 0, len(docs), 16):
            self.index.add(self.encoder(self.texts[i:i+16]))

    def search(self, q, mode):
        start = perf_counter()
        if mode not in MODES or not q.strip() or len(q) > 300 or '\x00' in q:
            raise ValueError('Choose a search mode and enter 1–300 characters.')
        if mode != 'dense':
            a = np.zeros(len(self.docs))
            self.lib.scores(self.handle, q.encode(), mode == 'tfidf', a)
            hits = [(int(i), float(a[i])) for i in np.argsort(-a, kind='stable')[:50] if a[i] > 0]
        if mode not in ('bm25', 'tfidf'):
            scores, ids = self.index.search(self.encoder([q]), min(50, len(self.docs)))
            dense = [(int(i), float(s)) for i, s in zip(ids[0], scores[0])]
            hits = dense if mode == 'dense' else fuse(hits, dense)
        if mode == 'rerank':
            ids = [i for i, _ in hits[:12]]
            logits = self.ranker([(q, self.texts[i]) for i in ids])
            hits = sorted(zip(ids, map(float, logits)), key=lambda x: -x[1])
        return dict(results=[dict(self.docs[i], score=s) for i, s in hits[:10]],
                    count=len(self.docs), ms=round((perf_counter()-start)*1000, 2))
