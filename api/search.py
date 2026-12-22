import json
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlsplit
from v2.search import Engine, corpus

engine = Engine(list(corpus()))


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        params = parse_qs(urlsplit(self.path).query)
        try:
            data = engine.search(params.get('q', [''])[0], params.get('mode', ['hybrid'])[0])
            status = 200
        except ValueError as error:
            data, status = {'error': str(error)}, 400
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)
