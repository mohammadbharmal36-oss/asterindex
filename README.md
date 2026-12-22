# AsterIndex

[Try the live search lab](https://asterindex.vercel.app/) · [Compare neural reranking](https://asterindex.vercel.app/?q=how+do+spiders+visit+websites&mode=rerank)

Search 24 built-in articles plus up to 12 public documentation pages you choose.
Try “How do spiders visit websites?” and switch modes. The number beside each
result is a raw score, meaningful only within that method.

| Mode | How results are ranked |
| --- | --- |
| BM25 / TF-IDF | Original C++17 tokenizer, positional index and field-weighted rankers, using a union of matching tokens for natural-language queries |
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

The native standalone application below also offers persistent SQLite storage, Boolean queries and exact phrases.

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

## Original C++ application

A miniature, fully working web search engine built **from scratch** in C++17:
a polite web crawler, Gumbo-based HTML extraction, a hand-written
text-processing pipeline, a hand-built inverted index, TF-IDF and BM25
ranking, Boolean + exact-phrase query processing, SQLite-backed
persistence with a serialized binary index, an HTTP API, and a clean web
front-end — all wired together so that **every search result comes from
documents this engine actually crawled, parsed, indexed and ranked**.

**Ground rules this project holds itself to (and how you can check them):**

- The inverted index, TF-IDF, BM25, and query processing are hand-written
  C++ — no Elasticsearch/Solr/Meilisearch/Typesense, no third-party
  retrieval or ranking library anywhere in the engine.
- External libraries are used only where the spec allows: **libcurl**
  (networking), **Gumbo** (HTML5 parsing), **nlohmann/json** (JSON),
  **SQLite** (document storage), **Crow** (HTTP framework), vanilla
  HTML/CSS/JS (front-end).
- No hardcoded results, no fake statistics: the analytics page reads live
  engine counters; the benchmark command measures on your machine.
- Not-implemented things are documented as such (see *Known limitations*).

<p align="center">
  <img src="frontend/assets/favicon.svg" width="72" alt="MiniSearch logo">
</p>

<p align="center">
  <img src="docs/images/minisearch-pipeline.svg" alt="Diagram showing MiniSearch's crawling, indexing, ranking, API and web UI pipeline">
</p>

## What it does

MiniSearch crawls pages, extracts and indexes their content, then serves
search results from that index through a C++ HTTP API and browser UI. The
crawler can also index the included documentation corpus served locally by
the app.

---

## Quick start

Install the [build prerequisites](#building), then run from the repository root:

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j

./build/minisearch serve                          # http://localhost:8080
```

Then open <http://localhost:8080> and start a crawl from the
**Crawler** page. To crawl the included sample corpus from a terminal,
leave the server running and use a second terminal:

```bash
# The server hosts a 22-page documentation corpus as its own site on
# port 8081 (with robots.txt). Crawl it through the engine itself:
./build/minisearch crawl --seeds http://localhost:8081/ --max-depth 3 --delay-ms 50

# Search the newly indexed corpus:
./build/minisearch search "c++ programming"
./build/minisearch search "\"competitive programming\""
./build/minisearch search "inverted AND index"
```

The CLI crawl writes its index to disk. Restart the running server to see
those results in the web UI, or start the crawl from the **Crawler** page
to update the running server directly.

The database and index are runtime data and are not committed to Git. On a
fresh clone, crawl the sample corpus before searching; `wipe` clears the
local index.

## Features

| Capability | Where | Notes |
|---|---|---|
| Web crawler | `src/crawler/` | BFS frontier, depth/page budgets, per-host politeness, robots.txt (RFC 9309 subset), allowed domains, login/admin avoidance, redirect dedup, size caps |
| HTML parsing | `src/parser/` | Gumbo tree walk: title, meta description, canonical, h1/h2, links, visible text; script/style/nav/aside/footer removed |
| Text processing | `src/processor/` | protected technical terms (`C++→cpp`, `Node.js→nodejs`), light stemmer, stop-word policy, per-field positions |
| Inverted index | `src/index/` | hand-built posting lists (sorted by doc id), per-field tf, positions with field-boundary gaps |
| TF-IDF / BM25 | `src/ranking/` | both hand-written, selectable per query, field boosts 3/2/1 and k1/b configurable |
| Query language | `src/query/` | AND / OR / NOT, `"exact phrases"`, parentheses, implicit AND; recursive-descent parser, two-pointer set ops |
| Persistence | `src/storage/` | SQLite metadata (stable ids, upsert by URL) + atomic binary index (varint + delta encoding), corruption detection, incremental startup reconciliation |
| HTTP API | `src/api/` | Crow; see below |
| Web UI | `frontend/` | home, results, analytics, crawler console — all live data |
| Tests | `tests/` | 138 unit tests + 12 integration tests (real HTTP) |
| Benchmarks | `minisearch benchmark` | brute force vs inverted index, measured live |

## Architecture

The engine is a static library (`minisearch_core`) with **no HTTP and no UI
knowledge**. The CLI and the Crow API are thin front-ends over the same
`SearchEngine` facade — which is why the web UI can never display anything
the engine did not produce.

```
WEBSITES ──► WebCrawler ──► HTMLParser ──► TextProcessor ──► InvertedIndex
             (libcurl,      (Gumbo)        (tokens, terms)      │
              robots.txt,                                        ├─► StorageManager
              politeness)                                        │    (SQLite + binary
                                                                  │     index file)
                                                                  ▼
                                              QueryProcessor ──► TFIDF / BM25
                                              (AST, two-pointer     │
                                               merges, phrases)      ▼
                                                              SearchAPI (Crow)
                                                                    │ JSON
                                                                    ▼
                                                                Web UI (vanilla JS)
```

Full module inventory, data contracts, threading model and design
rationale: [docs/architecture.md](docs/architecture.md).
Exact rules (tokenizer table, stemmer table, ranking formulas, query
grammar, index file format): [docs/algorithms.md](docs/algorithms.md).

## Technology stack

| Layer | Choice |
|---|---|
| Core engine | C++17, STL, CMake ≥ 3.16 |
| Networking | libcurl |
| HTML parsing | Gumbo (included in the repository) |
| JSON | nlohmann/json single header (included in the repository) |
| Storage | SQLite 3 + custom binary posting format |
| HTTP framework | Crow (header-only, system Boost.Asio) |
| Front-end | HTML5 / CSS3 / vanilla JavaScript |
| Tests | built-in GoogleTest-style harness (`tests/test_framework.h`) |

## Building

Requirements: a C++17 toolchain (C and C++ compilers), CMake ≥ 3.16,
and development packages for libcurl, SQLite 3, and Boost (≥ 1.70).
The repository already includes Gumbo, nlohmann/json, and Crow in
`vendor/`. Once the system dependencies are installed, the CMake build
does not need to download anything.

```bash
sudo apt install build-essential cmake libcurl4-openssl-dev \
                   libsqlite3-dev libboost-dev        # Debian/Ubuntu
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
```

Artifacts: `build/minisearch` (CLI + server), `build/minisearch_tests`,
`build/minisearch_integration_tests`, `build/libminisearch_core.a`.

### Windows with MinGW (MSYS2 UCRT64)

Open the **MSYS2 UCRT64** terminal and install the compiler and libraries:

```bash
pacman -S --needed mingw-w64-ucrt-x86_64-gcc \
  mingw-w64-ucrt-x86_64-cmake mingw-w64-ucrt-x86_64-make \
  mingw-w64-ucrt-x86_64-boost mingw-w64-ucrt-x86_64-sqlite3 \
  mingw-w64-ucrt-x86_64-curl
```

From that terminal, go to your clone of MiniSearch and configure and build:

```bash
cmake -G "MinGW Makefiles" -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
```

The executable is `build/minisearch.exe`. Run it from the project root so
the default config and frontend paths resolve:

```bash
./build/minisearch.exe serve
```

Then open <http://localhost:8080>. Press `Ctrl+C` in the terminal to stop
the server. The corpus test site is served on port `8081`.

## Running

```
minisearch serve [--port N] [--host H]        HTTP API + web UI + corpus site
minisearch crawl  --seeds URL[,URL..]         crawl + index (blocking, live progress)
minisearch search "QUERY" [--algo tfidf|bm25] [--limit N] [--offset N] [--json]
minisearch stats [--json]                     live index statistics
minisearch doc ID                             stored document record
minisearch reindex                            rebuild the index from SQLite
minisearch benchmark [--runs N] [--scale N]   brute force vs inverted index
minisearch wipe [--yes]                       delete all indexed documents
minisearch demo | tokenize                    text-pipeline inspection tools
```

The server occupies **two** ports: the app on `--port` (default 8080) and
the seed corpus as its own site on port+1 (default 8081) — the corpus
site has its own `robots.txt`, so crawler compliance is genuinely
exercised when you crawl `http://localhost:8081/`.

## Example searches

```
c++ programming              keyword search (technical terms preserved)
"competitive programming"    exact phrase (order + adjacency verified)
inverted AND index           Boolean intersection
python OR sql                Boolean union
index NOT sql                exclusion
(inverted OR boolean) AND index   grouping
```

## Query syntax

```
expr    := or_expr
or_expr := and_expr ( OR and_expr )*
and_expr := not_expr ( [AND] not_expr )*     // adjacent terms imply AND
not_expr := primary ( NOT primary )*
primary := '(' expr ')' | '"' phrase '"' | TERM
```

Operators are case-insensitive; phrases keep stop words (`"state of the
art"` matches the real four-word sequence). Syntax errors are reported,
never silently ignored.

## API

| Endpoint | Purpose |
|---|---|
| `GET /api/search?q=&algorithm=tfidf\|bm25&limit=&offset=` | ranked results: id, title, url, snippet, score, matched terms, total, took_ms |
| `GET /api/suggest?q=prefix` | term completions with document counts |
| `GET /api/stats` | documents, unique terms, postings, index size, avg doc length, avg search latency, crawl counters, last indexing time, top terms |
| `GET /api/document/{id}` | full stored document (content capped at 20 KB) |
| `POST /api/crawl` | body: `{"seeds":[url..],"max_depth":0..5,"max_pages":1..500,"delay_ms":0..10000,"allowed_domains":[..]}` |
| `GET /api/crawl/status` | live job progress, counters and the last 50 crawl-log entries |

```bash
curl "http://localhost:8080/api/search?q=c%2B%2B%20programming&algorithm=bm25&limit=3"
curl -X POST http://localhost:8080/api/crawl \
     -H "Content-Type: application/json" \
     -d '{"seeds":["http://localhost:8081/"],"max_depth":3,"max_pages":30}'
```

Errors: `400` invalid input (missing q, bad algorithm, malformed JSON,
invalid seeds, query syntax), `404` unknown document/route, `409` crawl
already running, `500` generic internal error (no internals leaked).

## Testing

```bash
cd build && ctest --output-on-failure
# Test #1: unit_tests         - 138 tests (document/text/index/ranking/
#                                query/persistence/parser/url/robots/crawler)
# Test #2: integration_tests  - 12 tests: boots the real Crow server,
#                                crawls the corpus over HTTP, verifies
#                                robots compliance, all query types, both
#                                algorithms, suggestions, stats, documents,
#                                error codes, and persistence restart.
```

The harness (`tests/test_framework.h`) mirrors the GoogleTest macro
interface; migrating suites later is mechanical. It is kept dependency-
free deliberately — see `docs/architecture.md` §testing for the rationale.

## Benchmarks

```bash
./build/minisearch benchmark --runs 25 --scale 500 --markdown docs/benchmarks.md
```

Compares (A) the full engine search path (retrieval + BM25 + snippets +
SQLite reads) and (B) the retrieval core at scale — the real corpus
replicated in memory — inverted index vs brute-force document scanning on
identical data and queries. On the reference machine: **4.46× mean
speedup at 10,500 documents** on a distribution that is worst-case for
the index (replication puts common terms in *every* document, so posting
lists are maximally long). Full numbers and methodology:
[docs/benchmarks.md](docs/benchmarks.md).

## The inverted index in one paragraph

Every term maps to a sorted posting list; each posting records the
document id, per-field term frequencies (title / heading / body) and the
term's positions in a *virtual position stream* that spans the document's
title, headings and body with deliberate gaps at the boundaries. Sorted
lists make Boolean operations two-pointer merges; stored positions make
phrase verification possible; the boundary gaps make phrase matches
field-correct (a phrase can never match across a title/body edge).
Details and complexity: [docs/algorithms.md](docs/algorithms.md).

## Repository layout

```
MiniSearch/
├── CMakeLists.txt          config/config.json      .gitignore
├── data/                   # runtime storage (db + index file); contents gitignored
├── include/  + src/        # one directory per module:
│   ├── common/             #   Document, EngineConfig
│   ├── processor/          #   TextProcessor
│   ├── index/              #   InvertedIndex
│   ├── ranking/            #   Ranker, TFIDF, BM25
│   ├── query/              #   QueryParser, QueryProcessor
│   ├── storage/            #   StorageManager (SQLite + binary index)
│   ├── parser/             #   HTMLParser (Gumbo)
│   ├── crawler/            #   Url, RobotsTxt, HttpDownloader, WebCrawler
│   ├── engine/             #   SearchEngine facade
│   ├── api/                #   SearchAPI (Crow)
│   ├── benchmark/          #   Benchmark harness
│   └── main.cpp            # CLI front-end
├── frontend/               # index/search/analytics/crawler + css/js/assets
├── tools/                  # generate_corpus.py + the 22-page seed corpus
├── tests/                  # unit + integration suites + harness
├── docs/                   # architecture.md, algorithms.md, benchmarks.md, images/
└── vendor/                 # Gumbo, Crow, and nlohmann/json
```
⚠️ Before making any pull requests,please question your life decisions,reconsider your entire existence,and make sure you're mentally prepared for the consequences.Proceed at your own risk.
## Known limitations

- **ASCII tokenization.** Non-ASCII bytes act as separators (`café → caf`);
  pinned by a test; ICU/UTF-8 is future work.
- **Light stemmer quirks.** `series → sery`, `heroes → heroe`,
  `control/controlled` don't unify. Documented in `docs/algorithms.md`;
  a Snowball/Porter stemmer is future work.
- **robots.txt subset.** No `Sitemap:` handling, no wildcards (`*`/`$`) in
  paths, unreachable robots = allow-all per RFC 9309 defaults.
- **Crawl-delay** is honored as a *minimum* delay (max of config and
  robots value), not re-scheduled dynamically.
- **One crawl job at a time** (a second request gets `409`).
- **Duplicate content across different URLs** is not merged (canonical
  URLs are stored but not used for dedup) — listed under future work.
- **Searches take a shared lock; indexing briefly takes the exclusive
  lock** — a search during heavy indexing may pause for milliseconds.

## Future improvements (design room reserved, not implemented)

Semantic search & vector embeddings, cosine similarity, HNSW ANN, hybrid
keyword+semantic fusion, autocomplete beyond prefix terms, result
highlighting server-side, PageRank over the crawled link graph,
distributed crawling, duplicate-content detection via MinHash, Snowball
stemming, UTF-8/ICU tokenization.
