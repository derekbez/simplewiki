from collections.abc import Callable
from pathlib import Path

import pytest
from conftest import FakeClock, FakePageRepository
from flask import Flask
from typer.testing import CliRunner

from simplewiki.application.wiki_service import WikiService
from simplewiki.presentation.cli.app import create_cli
from simplewiki.presentation.web.app import create_app
from simplewiki.presentation.web.server import PortInUseError, PortPermissionError

runner = CliRunner()

LAN_WARNING = (
    "WARNING: Anyone on your network can read and change this wiki. "
    "There is no password.\n"
    "Only use --lan on a network you trust, such as your home network.\n"
    "Never forward this port to the internet.\n"
)


class FakeServer:
    def __init__(self, error: BaseException | None = None) -> None:
        self.error = error
        self.calls: list[tuple[str, int, bool]] = []

    def __call__(
        self,
        app: Flask,
        host: str,
        port: int,
        open_browser: bool,
        on_start: Callable[[], None],
    ) -> None:
        self.calls.append((host, port, open_browser))
        if isinstance(self.error, (PortInUseError, PortPermissionError)):
            raise self.error
        on_start()
        if self.error is not None:
            raise self.error


def serve(
    service: WikiService,
    args: list[str],
    server: FakeServer,
    address: str | None = "192.168.1.50",
    prepared: list[bool] | None = None,
) -> tuple[int, str, str]:
    if prepared is None:
        prepared = []
    calls = prepared
    cli = create_cli(
        service,
        prepare_wiki=lambda: calls.append(True),
        create_web_app=lambda: create_app(service, "test-secret"),
        run_web_server=server,
        find_lan_address=lambda: address,
    )
    result = runner.invoke(cli, ["serve", *args])
    return result.exit_code, result.stdout, result.stderr


def test_serve_listens_only_on_this_computer_by_default(service: WikiService) -> None:
    server = FakeServer()
    prepared: list[bool] = []
    exit_code, stdout, stderr = serve(service, [], server, prepared=prepared)
    assert (exit_code, stderr) == (0, "")
    assert server.calls == [("127.0.0.1", 5000, True)]
    assert prepared == [True]
    assert stdout == (
        "SimpleWiki is running.\n"
        "\n"
        "    On this computer: http://127.0.0.1:5000\n"
        "\n"
        "Press Ctrl+C to stop the server.\n"
        "Server stopped.\n"
    )


def test_serve_lan_listens_on_all_connections_and_warns(
    service: WikiService,
) -> None:
    server = FakeServer()
    exit_code, stdout, _ = serve(
        service, ["--lan", "--port", "5001", "--no-browser"], server
    )
    assert exit_code == 0
    assert server.calls == [("0.0.0.0", 5001, False)]
    assert stdout == (
        "SimpleWiki is running.\n"
        "\n"
        "    On this computer: http://127.0.0.1:5001\n"
        "    On your network:  http://192.168.1.50:5001\n"
        "\n" + LAN_WARNING + "\n"
        "Press Ctrl+C to stop the server.\n"
        "Server stopped.\n"
    )


def test_serve_lan_without_network_address(service: WikiService) -> None:
    _, stdout, _ = serve(service, ["--lan"], FakeServer(), address=None)
    assert "    On your network:  address not found\n" in stdout


def test_serve_reports_busy_port(service: WikiService) -> None:
    server = FakeServer(PortInUseError(5000))
    exit_code, stdout, stderr = serve(service, [], server)
    assert exit_code == 1
    assert stdout == ""
    assert stderr == "Port 5000 is already in use. Try: wiki serve --port 5001\n"


def test_serve_reports_busy_max_port_without_invalid_suggestion(
    service: WikiService,
) -> None:
    server = FakeServer(PortInUseError(65535))
    exit_code, stdout, stderr = serve(service, ["--port", "65535"], server)
    assert exit_code == 1
    assert stdout == ""
    assert stderr == (
        "Port 65535 is already in use. "
        "Try another port, for example: wiki serve --port 5000\n"
    )


def test_serve_reports_permission_error_for_port(service: WikiService) -> None:
    server = FakeServer(PortPermissionError(80))
    exit_code, stdout, stderr = serve(service, ["--port", "80"], server)
    assert exit_code == 1
    assert stdout == ""
    assert stderr == (
        "Permission denied for port 80. "
        "Try a port above 1023, for example: wiki serve --port 5000\n"
    )


def test_serve_stops_cleanly_on_ctrl_c(service: WikiService) -> None:
    exit_code, stdout, _ = serve(service, [], FakeServer(KeyboardInterrupt()))
    assert exit_code == 0
    assert stdout.endswith("Press Ctrl+C to stop the server.\nServer stopped.\n")


def test_serve_with_home_option_uses_chosen_folder(
    service: WikiService, tmp_path: Path
) -> None:
    chosen = tmp_path / "my-wiki"
    chosen_service = WikiService(FakePageRepository(), FakeClock())
    prepared: list[Path] = []
    web_homes: list[Path] = []
    server = FakeServer()

    def create_for_home(home: Path) -> Flask:
        web_homes.append(home)
        return create_app(chosen_service, "test-secret")

    cli = create_cli(
        service,
        prepare_wiki=lambda: pytest.fail("The default wiki should not be prepared."),
        service_for_home=lambda home: chosen_service,
        prepare_wiki_for_home=prepared.append,
        create_web_app=lambda: pytest.fail("The default web app should not be used."),
        create_web_app_for_home=create_for_home,
        run_web_server=server,
        find_lan_address=lambda: "192.168.1.50",
    )
    result = runner.invoke(cli, ["--home", str(chosen), "serve", "--no-browser"])
    assert result.exit_code == 0
    assert prepared == [chosen]
    assert web_homes == [chosen]
    assert server.calls == [("127.0.0.1", 5000, False)]


@pytest.mark.parametrize("port", ["0", "65536", "abc"])
def test_serve_rejects_invalid_port(service: WikiService, port: str) -> None:
    server = FakeServer()
    exit_code, _, _ = serve(service, ["--port", port], server)
    assert exit_code == 2
    assert server.calls == []
