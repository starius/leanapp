#!/usr/bin/env python3
"""Static files only: Lean runs in the browser, never in this HTTP server."""
import argparse
import re
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, '.mjs': 'text/javascript', '.wasm': 'application/wasm'}
    def send_response(self, code, message=None):
        self._cache_ok = code == 200
        super().send_response(code, message)

    def send_head(self):
        # Nix outputs share a fixed mtime across rebuilds. A date comparison cannot
        # tell whether the files behind result-web changed to a newer output.
        if 'If-Modified-Since' in self.headers:
            del self.headers['If-Modified-Since']
        return super().send_head()

    def end_headers(self):
        path = unquote(urlsplit(self.path).path)
        immutable = re.search(r'/engine/[0-9a-f]{64}/lean\.(?:js|wasm)$', path)
        self.send_header('Cache-Control', 'public, max-age=31536000, immutable' if immutable and self._cache_ok else 'no-store')
        self.send_header('Cross-Origin-Opener-Policy', 'same-origin')
        self.send_header('Cross-Origin-Embedder-Policy', 'require-corp')
        self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
        super().end_headers()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory')
    parser.add_argument('--port', type=int, default=8000)
    args = parser.parse_args()
    with ThreadingHTTPServer(('127.0.0.1', args.port), partial(Handler, directory=args.directory)) as server:
        print(f'Lean Offline: http://localhost:{args.port}/', flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass
