import socket
from typing import Any

import pytest
from flask import Flask

from simplewiki.application.wiki_service import WikiService
from simplewiki.presentation.web import server
from simplewiki.presentation.web.app import create_app
from simplewiki.presentation.web.server import (
    PortInUseError,
    PortPermissionError,
    check_port_is_free,
    run_server,
)


def test_check_port_is_free_reports_a_busy_port() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as busy:
        busy.bind(("127.0.0.1", 0))
        busy.listen()
        port = busy.getsockname()[1]
        with pytest.raises(PortInUseError) as error:
            check_port_is_free("127.0.0.1", port)
    assert error.value.port == port


def test_check_port_is_free_reports_permission_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def denied(self: socket.socket, address: Any) -> None:
        raise PermissionError("permission denied")

    monkeypatch.setattr(socket.socket, "bind", denied)
    with pytest.raises(PortPermissionError) as error:
        check_port_is_free("127.0.0.1", 80)
    assert error.value.port == 80


def test_run_server_turns_off_debug_and_reloader(
    service: WikiService, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = create_app(service, "test-secret")
    calls: list[dict[str, Any]] = []
    started: list[bool] = []

    def fake_run(self: Flask, **options: Any) -> None:
        calls.append(options)

    monkeypatch.setattr(Flask, "run", fake_run)
    monkeypatch.setattr(server, "check_port_is_free", lambda host, port: None)
    run_server(app, "127.0.0.1", 5000, False, lambda: started.append(True))
    assert calls == [
        {"host": "127.0.0.1", "port": 5000, "debug": False, "use_reloader": False}
    ]
    assert started == [True]


def test_run_server_does_not_start_when_port_is_busy(
    service: WikiService, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = create_app(service, "test-secret")
    started: list[bool] = []

    def busy(host: str, port: int) -> None:
        raise PortInUseError(port)

    monkeypatch.setattr(Flask, "run", lambda self, **options: started.append(True))
    monkeypatch.setattr(server, "check_port_is_free", busy)
    with pytest.raises(PortInUseError):
        run_server(app, "127.0.0.1", 5000, True, lambda: started.append(True))
    assert started == []
