# AsterIndex

AsterIndex combines keyword and semantic search to find documentation and generate answers with clickable citations.

[Try the live search lab](https://asterindex.vercel.app/) · [Compare neural reranking](https://asterindex.vercel.app/?q=how+do+spiders+visit+websites&mode=rerank)

Search 24 built-in articles plus up to 12 public documentation pages you choose.
Try “How do spiders visit websites?” and switch modes. The number beside each
result is a raw score, meaningful only within that method.

| Mode | How results are ranked |
| --- | --- |
| BM25 / TF-IDF | C++17 tokenizer, positional index and field-weighted rankers, using a union of matching tokens for natural-language queries |
| Semantic | Mean-pooled, normalized MiniLM sentence embeddings and exact cosine search with FAISS IndexFlatIP |
| Hybrid | Reciprocal rank fusion using 1/(60 + rank) across the top 50 from each of BM25 and semantic search |
| Neural rerank | MS MARCO MiniLM cross-encoder applied to the top 12 hybrid candidates |

## Live features

1. **Crawler** — Start with https://docs.python.org/3/tutorial/index.html. A breadth-first traversal follows links on the same host, checks robots.txt and skips redirects. Choose a budget of one to five pages. Supported roots are Python 3 documentation, MDN English documentation and SQLite. Each page contributes its title and up to 3,000 characters of paragraph text.
2. **Search** — The browser stores the last 12 pages locally and submits them with each search. Each extended collection owns a separate native C++ index and a copy of the base FAISS vectors. Your crawls do not alter other visitors’ indexes. Shareable URLs include the query and ranking mode only.
3. **Generate cited answer** — Try “What is an inverted index?” A cross-encoder reranks hybrid candidates independently of the visible ranking. The top article supplies up to 450 characters to [FLAN-T5 small](https://huggingface.co/Xenova/flan-t5-small). The app links directly to that source. A low relevance score triggers abstention. A short, incomplete or low-overlap generation falls back to a labeled excerpt. These heuristics cannot establish factual correctness. Check the source. The first answer requires downloading about 97 MB of checksum-verified model assets into the server’s temporary cache.
4. **Analytics** — Per-browser counters show crawl runs, pages, searches by mode, empty responses and cited answers including excerpts. Median and p95 cover the last 100 successful search requests, including network time. Reset counters independently of the extra pages. The dashboard does not aggregate visitors or store query text.

### API examples

Send JSON to `POST /api/search`. The first request returns a `docs` array that can be passed into either of the next requests to include crawled pages.

```json
{"action":"crawl","seed":"https://docs.python.org/3/tutorial/index.html","limit":3}
```

```json
{"q":"inverted index","mode":"hybrid","docs":[]}
```

```json
{"action":"answer","q":"What is an inverted index?","docs":[]}
```

### Run the lab locally

Use Linux, Python 3.12, g++ with C++17 support and curl. From the repository root run

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r api/requirements.txt
sh v2/build.sh
python -m unittest v2.test_search v2.test_live
python -m v2.serve
```

Open http://127.0.0.1:8090/ or request
`/api/search?q=python&mode=hybrid`. Valid modes are `tfidf`, `bm25`,
`dense`, `hybrid` and `rerank`. Queries accept 1–300 characters.

The build downloads checksum-verified quantized ONNX files and tokenizers
from [Xenova/all-MiniLM-L6-v2](https://huggingface.co/Xenova/all-MiniLM-L6-v2)
and [Xenova/ms-marco-MiniLM-L-6-v2](https://huggingface.co/Xenova/ms-marco-MiniLM-L-6-v2).
Inference runs on CPU with a 256-token limit. No model API keys are required.
Deploy from the repository root on Vercel using the Other preset and vercel.json.

### BEIR SciFact evaluation

Run from the same virtual environment after building. The evaluation uses
the full SciFact test split, separate from the demo pages.

```sh
curl -fL https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/scifact.zip -o /tmp/scifact.zip
unzip -q /tmp/scifact.zip -d /tmp
python -m v2.evaluate /tmp/scifact
```

5,183 documents and 300 judged queries. Single local run on an Intel Xeon
Platinum 8573C with a two-core CPU quota. Latency includes query inference
and ranking, excluding startup, indexing, network and serialization.
Results can vary across hardware and runtime versions.

| Ranking | nDCG@10 | Recall@10 | p95 latency |
| --- | ---: | ---: | ---: |
| BM25 | 0.6820 | 0.8116 | 3.23 ms |
| Semantic | 0.6434 | 0.7933 | 6.46 ms |
| Hybrid | 0.7040 | 0.8339 | 6.96 ms |
| Neural rerank | 0.6903 | 0.8243 | 695.59 ms |

Hybrid had the highest nDCG and recall in this run. The cross-encoder
improved over BM25 but fell short of hybrid while adding substantial latency.
Hybrid is the default. The test uses scientific claims, so these results
may not generalize to the programming documentation in the demo.

## Test the C++ search core independently

From the repository root, run the native tests for text processing, indexing and ranking without downloading any models or installing Python packages.

```sh
g++ -std=c++17 -Iinclude tests/*.cpp src/*/*.cpp -o /tmp/aster-tests
/tmp/aster-tests
```

Check the final line for zero failures. The [native tests](tests/) cover the C++ core. Use the Python tests in [Run the lab locally](#run-the-lab-locally) to check the search service as well.
