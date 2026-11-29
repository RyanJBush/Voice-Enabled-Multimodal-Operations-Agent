from pathlib import Path
import importlib
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import real_adapters


@pytest.mark.parametrize('redirect_status', [302, 303])
def test_proxy_is_not_used_and_redirects_are_refused(monkeypatch, redirect_status):
    received = []
    class Proxy(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers.get('Content-Length', 0)))
            received.append(self.path)
            self.send_response(200); self.end_headers(); self.wfile.write(b'{}')
        do_GET = do_POST
        def log_message(self, *_): pass
    class Local(Proxy):
        def do_POST(self):
            self.rfile.read(int(self.headers.get('Content-Length', 0)))
            if self.path == '/redirect':
                self.send_response(redirect_status)
                self.send_header('Location', f'http://127.0.0.1:{proxy.server_port}/leak')
                self.end_headers()
            else:
                self.send_response(200); self.end_headers(); self.wfile.write(b'{"local": true}')
    proxy = ThreadingHTTPServer(('127.0.0.1', 0), Proxy)
    local = ThreadingHTTPServer(('127.0.0.1', 0), Local)
    for server in (proxy, local): threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        monkeypatch.setenv('HTTP_PROXY', f'http://127.0.0.1:{proxy.server_port}')
        monkeypatch.setenv('http_proxy', f'http://127.0.0.1:{proxy.server_port}')
        monkeypatch.setenv('NO_PROXY', '')
        monkeypatch.setenv('no_proxy', '')
        monkeypatch.setattr(real_adapters.urllib.request, 'proxy_bypass', lambda *_: False)
        # Default ProxyHandler reads the environment when the opener is built.
        importlib.reload(real_adapters)
        monkeypatch.setattr(real_adapters, 'BASE', f'http://127.0.0.1:{local.server_port}')
        assert real_adapters.call('/api/chat', {'synthetic': 'test'}, timeout=2) == {'local': True}
        with pytest.raises(real_adapters.urllib.error.HTTPError) as error:
            real_adapters.call('/redirect', {'synthetic': 'test'}, timeout=2)
        assert error.value.code == redirect_status
        assert received == []
        # Positive control: without NoRedirect, the same request reaches the leak listener.
        monkeypatch.setattr(real_adapters, 'OPENER', real_adapters.urllib.request.build_opener(
            real_adapters.urllib.request.ProxyHandler({})))
        assert real_adapters.call('/redirect', {'synthetic': 'test'}, timeout=2) == {}
        assert received == ['/leak']
        received.clear()
        # Positive control: a default opener must observe the configured proxy.
        monkeypatch.setattr(real_adapters, 'OPENER', real_adapters.urllib.request.build_opener())
        assert real_adapters.call('/api/chat', {'synthetic': 'test'}, timeout=2) == {}
        assert received == [f'{real_adapters.BASE}/api/chat']
    finally:
        for server in (proxy, local): server.shutdown(); server.server_close()
