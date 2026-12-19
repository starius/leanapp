"""Rebuilt Nix outputs must replace cached files despite their identical mtimes."""
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import importlib.util
import os
from pathlib import Path
import tempfile
from threading import Thread
import unittest

spec = importlib.util.spec_from_file_location('web_serve', Path(__file__).parents[1] / 'serve.py')
serve = importlib.util.module_from_spec(spec)
spec.loader.exec_module(serve)


class ServerTest(unittest.TestCase):
    def test_rebuilt_file_with_same_timestamp(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / 'index.html'
            file.write_text('first build')
            os.utime(file, (1, 1))

            class Handler(serve.Handler):
                def __init__(self, *args, **kwargs):
                    super().__init__(*args, directory=directory, **kwargs)

                def log_message(self, *_):
                    pass

            with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
                thread = Thread(target=lambda: server.serve_forever(poll_interval=0.05), daemon=True)
                thread.start()
                connection = HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                try:
                    connection.request('GET', '/')
                    first = connection.getresponse()
                    modified = first.getheader('Last-Modified')
                    self.assertEqual(first.read(), b'first build')
                    file.write_text('second build')
                    os.utime(file, (1, 1))
                    connection.request('GET', '/', headers={'If-Modified-Since': modified})
                    second = connection.getresponse()
                    self.assertEqual(second.status, 200)
                    self.assertEqual(second.read(), b'second build')
                    self.assertEqual(second.getheader('Cache-Control'), 'no-store')
                    asset = Path(directory) / 'engine' / ('a' * 64) / 'lean.wasm'
                    asset.parent.mkdir(parents=True)
                    asset.write_bytes(b'wasm fixture')
                    connection.request('GET', '/' + asset.relative_to(directory).as_posix())
                    cached = connection.getresponse()
                    self.assertEqual(cached.read(), b'wasm fixture')
                    self.assertEqual(cached.getheader('Cache-Control'), 'public, max-age=31536000, immutable')
                    self.assertEqual(cached.getheader('Cross-Origin-Embedder-Policy'), 'require-corp')
                    connection.request('GET', '/engine/' + 'b' * 64 + '/lean.wasm')
                    missing = connection.getresponse()
                    self.assertEqual(missing.status, 404)
                    missing.read()
                    self.assertEqual(missing.getheader('Cache-Control'), 'no-store')
                    connection.request('GET', '/engine/unversioned/lean.wasm')
                    unversioned = connection.getresponse()
                    unversioned.read()
                    self.assertEqual(unversioned.getheader('Cache-Control'), 'no-store')
                finally:
                    connection.close()
                    server.shutdown()
                    thread.join(timeout=5)
