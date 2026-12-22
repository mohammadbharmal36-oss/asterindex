import json
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlsplit
from v2.search import Engine, corpus
from v2.crawl import allowed, crawl
from v2.answer import answer

engine = Engine(list(corpus()))


def collection(extra):
    if not isinstance(extra, list) or len(extra) > 12:
        raise ValueError('Up to 12 additional pages supported.')
    docs = []
    for d in extra:
        if (not isinstance(d, dict) or not allowed(d.get('url'))
                or not isinstance(d.get('title'), str) or not isinstance(d.get('text'), str)
                or len(d['text']) > 3000 or len(d['title']) > 350):
            raise ValueError('Invalid page.')
        docs.append(dict(id=d['url'], url=d['url'], title=d['title'], text=d['text']))
    return Engine(engine.docs + docs, engine) if docs else engine


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        params = parse_qs(urlsplit(self.path).query)
        try:
            self.reply(engine.search(params.get('q', [''])[0], params.get('mode', ['hybrid'])[0]))
        except ValueError as error:
            self.reply({'error': str(error)}, 400)

    def do_POST(self):
        try:
            size = int(self.headers.get('Content-Length', 0))
            if not 0 < size <= 180000 or self.headers.get_content_type() != 'application/json':
                raise ValueError('Expected a small JSON request.')
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError('Invalid payload.')
            if data.get('action') == 'crawl':
                self.reply(crawl(data.get('seed'), data.get('limit', 3)))
                return
            q, mode = data.get('q'), data.get('mode', 'hybrid')
            if not isinstance(q, str) or not q.strip() or len(q) > 300:
                raise ValueError('Invalid query.')
            index = collection(data.get('docs', []))
            if data.get('action') == 'answer':
                self.reply(answer(index, q))
            else:
                self.reply(index.search(q, mode))
        except ValueError as error:
            self.reply({'error': str(error)}, 400)
        except OSError:
            self.reply({'error': 'Could not reach the upstream host.'}, 502)

    def reply(self, data, status=200):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)
