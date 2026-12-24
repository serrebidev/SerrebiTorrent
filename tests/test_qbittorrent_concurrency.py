"""The GUI, details pane and Web UI share one qBittorrent client across threads."""

import json
import threading
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

import pytest

import clients


class _Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self):
        super().__init__(("127.0.0.1", 0), _Handler)
        self.sessions = set()
        self.logins = 0
        self.torrents = {f"{i:040x}" for i in range(20)}
        self.guard = threading.Lock()


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _reply(self, status, body=b"", cookie=None):
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        if cookie:
            self.send_header("Set-Cookie", f"SID={cookie}; path=/")
        self.end_headers()
        self.wfile.write(body)

    def do_HEAD(self):
        self._reply(200)

    def do_POST(self):
        server = self.server
        form = parse_qs(self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode())
        if self.path.endswith("/auth/login"):
            with server.guard:
                server.logins += 1
                sid = str(server.logins)
                server.sessions.add(sid)
            return self._reply(200, b"Ok.", cookie=sid)
        sid = (self.headers.get("Cookie") or "").partition("SID=")[2]
        if sid not in server.sessions:
            return self._reply(403, b"Forbidden")
        wanted = set(form.get("hashes", [""])[0].split("|")) - {""}
        with server.guard:
            if self.path.endswith("/torrents/delete"):
                server.torrents -= wanted
                return self._reply(200)
            rows = [{"hash": h} for h in server.torrents if not wanted or h in wanted]
        return self._reply(200, json.dumps(rows).encode())


@pytest.fixture
def server():
    srv = _Server()
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv
    srv.shutdown()
    srv.server_close()


def test_delete_survives_login_expiring_under_parallel_requests(server):
    client = clients.QBittorrentClient(f"http://127.0.0.1:{server.server_port}", "u", "p")
    hashes = sorted(server.torrents)

    for h in hashes:
        server.sessions.clear()
        logins = server.logins
        start = threading.Barrier(4)

        def poll():
            start.wait()
            client.c.torrents_info()

        def delete():
            start.wait()
            client.remove_torrent_with_data(h)

        with ThreadPoolExecutor(4) as pool:
            for job in [pool.submit(delete)] + [pool.submit(poll) for _ in range(3)]:
                job.result(timeout=30)

        assert h not in server.torrents
        assert server.logins == logins + 1


def test_rtorrent_http_connection_is_not_shared_between_threads():
    client = clients.RTorrentClient("http://127.0.0.1:1/RPC2")
    transport = client.srv("transport")
    transport.make_connection("127.0.0.1:1")
    mine = transport._connection
    seen = []
    worker = threading.Thread(target=lambda: seen.append(transport._connection))
    worker.start()
    worker.join()

    assert mine[1] is not None
    assert seen == [(None, None)]


def test_batch_delete_reports_why_it_failed():
    client = clients.RTorrentClient("http://127.0.0.1:1/RPC2")

    with pytest.raises(clients.BatchRemoveError, match="delete-with-data is not supported"):
        client.remove_torrents(["a" * 40], df=True)


def test_detail_fetch_for_a_row_already_left_is_skipped(monkeypatch):
    import main

    monkeypatch.setattr(main.wx, "CallAfter", lambda func, *args: func(*args))
    fetched, finished = [], []

    class Panel:
        _run_detail_fetch = main.TorrentDetailsPanel._run_detail_fetch
        _finish_detail_refresh = staticmethod(finished.append)

        def _detail_target(self):
            return (1, "current")

    for h in ("left", "current"):
        Panel()._run_detail_fetch(lambda *args: fetched.append(args[2]), None, 1, h, h)

    assert fetched == ["current"]
    assert finished == ["left"]
