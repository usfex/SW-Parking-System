"""Finds a free port and opens the website in Chrome."""

import socket
import subprocess
import sys
import urllib.request
import webbrowser
from collections.abc import Iterable
from enum import Enum
from http.client import HTTPException
from pathlib import Path

from .. import APP_NAME


class PortState(Enum):
    FREE = "free"
    OUR_WEBSITE = "our website"
    OTHER_PROGRAM = "other program"


def address(port: int) -> str:
    return f"http://127.0.0.1:{port}"


def _is_free(port: int) -> bool:
    """Try to take the port. Connecting instead would take Windows 2 seconds to refuse."""
    with socket.socket() as probe:
        if sys.platform == "win32":
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            probe.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def check_port(port: int) -> PortState:
    if _is_free(port):
        return PortState.FREE
    direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with direct.open(address(port), timeout=2) as response:
            page = response.read(4096).decode("utf-8", "replace")
    except (OSError, HTTPException):
        return PortState.OTHER_PROGRAM
    return PortState.OUR_WEBSITE if f"<title>{APP_NAME}" in page else PortState.OTHER_PROGRAM


def choose_port(ports: Iterable[int]) -> tuple[int, PortState] | None:
    """Return the first port that is free or already serves this website."""
    for port in ports:
        state = check_port(port)
        if state is not PortState.OTHER_PROGRAM:
            return port, state
    return None


def find_chrome() -> Path | None:
    """Ask Windows where Chrome is installed."""
    if sys.platform != "win32":
        return None
    import winreg

    key_path = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe"
    for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            path = Path(winreg.QueryValue(root, key_path).strip('"'))
        except OSError:
            continue
        if path.is_file():
            return path
    return None


def open_website(url: str) -> None:
    """Open Chrome, or the default browser when Chrome is not installed."""
    chrome = find_chrome()
    if chrome:
        subprocess.Popen([str(chrome), url])
    else:
        webbrowser.open(url)
