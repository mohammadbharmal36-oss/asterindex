"""Local-only development server for the same UI and API as Vercel."""
from http.server import SimpleHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit
from api.search import handler
from .search import ROOT


class Local(SimpleHTTPRequestHandler):
    do_POST = handler.do_POST
    reply = handler.reply

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT.parent / 'public'), **kwargs)

    def do_GET(self):
        if urlsplit(self.path).path == '/api/search':
            return handler.do_GET(self)
        return super().do_GET()


if __name__ == '__main__':
    HTTPServer(('127.0.0.1', 8090), Local).serve_forever()
