"""Start the web server safely."""

from __future__ import annotations

import errno
import socket
import threading
import webbrowser
from collections.abc import Callable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from flask import Flask


class PortInUseError(Exception):
    def __init__(self, port: int) -> None:
        self.port = port
        super().__init__(f"Port {port} is already in use.")


class PortPermissionError(Exception):
    def __init__(self, port: int) -> None:
        self.port = port
        super().__init__(f"You do not have permission to use port {port}.")


def run_server(
    app: Flask,
    host: str,
    port: int,
    open_browser: bool,
    on_start: Callable[[], None] = lambda: None,
) -> None:
    """Run the web interface until the user presses Ctrl+C.

    Raises ``PortInUseError`` before starting if the port is busy. Calls
    ``on_start`` once the port is known to be free, just before starting.
    """
    check_port_is_free(host, port)
    on_start()
    if open_browser:
        timer = threading.Timer(1.0, _open_browser, args=(f"http://127.0.0.1:{port}",))
        timer.daemon = True
        timer.start()
    # Debug mode lets anyone who can reach the server run code, and the
    # reloader would open the browser twice. Both must stay off.
    app.run(host=host, port=port, debug=False, use_reloader=False)


def check_port_is_free(host: str, port: int) -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        try:
            probe.bind((host, port))
        except PermissionError as error:
            raise PortPermissionError(port) from error
        except OSError as error:
            if error.errno == errno.EADDRINUSE:
                raise PortInUseError(port) from error
            raise


def find_network_address() -> str | None:
    """Return this computer's address on the local network, if it has one."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            # Connecting a UDP socket sends no data. It only makes the
            # operating system choose the network connection it would use.
            probe.connect(("10.255.255.255", 1))
            address: str = probe.getsockname()[0]
    except OSError:
        return None
    return address


def _open_browser(url: str) -> None:
    try:
        webbrowser.open(url)
    except Exception:
        # The address is printed in the terminal, so the user can open it.
        pass
