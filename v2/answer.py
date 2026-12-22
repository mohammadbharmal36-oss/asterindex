"""Generate short answers from retrieved evidence using FLAN-T5 small on CPU."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from threading import Lock
from urllib.request import urlopen
import tempfile
import re

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

lock = Lock()
models = None


def fetch(line):
    digest, name = line.split()
    path = Path(tempfile.gettempdir()) / 'flan' / name
    path.parent.mkdir(exist_ok=True)
    if path.exists() and sha256(path.read_bytes()).hexdigest() == digest:
        return str(path)
    asset = ('onnx/' if name.endswith('.onnx') else '') + name
    with urlopen('https://huggingface.co/Xenova/flan-t5-small/resolve/main/' + asset, timeout=20) as f:
        content = f.read(64000000)
    if sha256(content).hexdigest() != digest:
        raise ValueError('Invalid model digest')
    path.write_bytes(content)
    return str(path)


def load():
    global models
    with lock:
        if models is None:
            lines = Path(__file__).with_name('flan.sha256').read_text().splitlines()
            with ThreadPoolExecutor(3) as pool:
                dec, enc, vocab = pool.map(fetch, lines)
            options = ort.SessionOptions()
            options.intra_op_num_threads = 2
            models = (Tokenizer.from_file(vocab), ort.InferenceSession(enc, options),
                      ort.InferenceSession(dec, options))
            models[0].enable_truncation(max_length=512)
    return models


def generate(q, text):
    tok, enc, dec = load()
    ids = np.array([tok.encode(f'Summarize this passage in one sentence to answer "{q}"\n{text}\nSummary:').ids], dtype=np.int64)
    mask = np.ones_like(ids)
    state = enc.run(None, dict(input_ids=ids, attention_mask=mask))[0]
    out = [0]
    for _ in range(48):
        logits = dec.run(['logits'], dict(input_ids=np.array([out], dtype=np.int64),
                         encoder_attention_mask=mask, encoder_hidden_states=state))[0]
        token = int(logits[0, -1].argmax())
        if token == 1:
            break
        out.append(token)
    return tok.decode(out).strip()


def answer(engine, q):
    results = engine.search(q, 'rerank')['results']
    source = results[0]
    if source['score'] < -3:
        return {'answer': None}
    context = source['text'][:450]
    text = generate(q, context)
    words = set(re.findall(r'\w{3,}', text.lower()))
    supported = words & set(re.findall(r'\w{3,}', context.lower()))
    if (len(supported) < 5 or len(supported) < .8 * len(words)
            or len(text.split()) > 3 * len(words) or not text.endswith(('.', '!', '?'))):
        sentence = re.split(r'(?<=[.!?])\s', source['text'], 1)[0]
        return dict(answer=sentence[:500], source=source, quoted=True)
    return dict(answer=text, source=source)
