"""Tests for choosing a port and opening the browser."""

import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from campus_parking.web import launcher
from campus_parking.web.launcher import PortState, check_port, choose_port, open_website


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


@pytest.fixture
def serve():
    """Return a function that serves one fixed page and gives back its port."""
    servers = []

    def start(body: bytes) -> int:
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
        return server.server_port

    yield start
    for server in servers:
        server.shutdown()
        server.server_close()


def test_port_states(serve):
    assert check_port(free_port()) is PortState.FREE
    assert check_port(serve(b"<title>Smart Campus Parking</title>")) is PortState.OUR_WEBSITE
    assert check_port(serve(b"<title>Something else</title>")) is PortState.OTHER_PROGRAM


def test_busy_ports_are_skipped(serve):
    busy, free = serve(b"Something else"), free_port()
    assert choose_port([busy, free]) == (free, PortState.FREE)
    assert choose_port([busy]) is None


def test_chrome_is_used_when_it_is_installed(monkeypatch, tmp_path):
    started, default = [], []
    monkeypatch.setattr(launcher.subprocess, "Popen", started.append)
    monkeypatch.setattr(launcher.webbrowser, "open", default.append)
    chrome = tmp_path / "chrome.exe"
    monkeypatch.setattr(launcher, "find_chrome", lambda: chrome)
    open_website("http://127.0.0.1:8000")
    assert started == [[str(chrome), "http://127.0.0.1:8000"]]
    monkeypatch.setattr(launcher, "find_chrome", lambda: None)
    open_website("http://127.0.0.1:8000")
    assert default == ["http://127.0.0.1:8000"]
