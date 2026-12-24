"""Integração offline do lançador, transporte, armazenamento e painel."""

import json
import msvcrt
from io import BytesIO
from unittest.mock import MagicMock, Mock

import pytest
from PIL import Image

from geostationary_wallpaper import cli, noaa, terminal
from geostationary_wallpaper.scheduler import Controls


@pytest.mark.integration
def test_cycle(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    monkeypatch.setattr(cli.tempfile, "gettempdir", lambda: str(tmp_path / "temp"))
    windows = Mock()
    monkeypatch.setattr(cli, "Windows", lambda: windows)
    monkeypatch.setattr(noaa, "SIZE", (8, 8))
    data = BytesIO()
    Image.new("RGB", (8, 8), "blue").save(data, "JPEG")
    response = MagicMock(status_code=200, headers={})
    response.iter_content.return_value = [data.getvalue()]
    session = MagicMock()
    session.__enter__.return_value.get.return_value.__enter__.return_value = response
    monkeypatch.setattr(cli.requests, "Session", lambda: session)
    assert cli.main(["--once", "--dry-run"]) == 0
    assert not list(tmp_path.iterdir())
    windows.apply.assert_not_called()
    assert cli.main(["--once"]) == 0
    windows.apply.assert_called_once()
    file = windows.apply.call_args.args[0]
    assert file.read_bytes() == data.getvalue()
    state = json.loads(next(tmp_path.rglob("state.json")).read_text())
    assert state["pending"] is None
    assert state["active"]["stamp"] in file.name
    assert not list(tmp_path.rglob("*.part"))


def test_console(monkeypatch):
    console = Mock()
    output = Mock()
    output.fileno.return_value = 1
    monkeypatch.setattr(terminal.ctypes, "WinDLL", lambda name: console)
    monkeypatch.setattr(terminal.sys, "stdout", output)
    monkeypatch.setattr(msvcrt, "get_osfhandle", lambda fd: 1)
    monkeypatch.setattr(msvcrt, "kbhit", lambda: True)
    monkeypatch.setattr(msvcrt, "getwch", lambda: "q")
    controls = Controls()

    def run():
        assert controls.stop.wait(3)
        return 0

    assert terminal.interactive(terminal.Panel("DEMO"), controls, run) == 0
    assert console.SetConsoleMode.call_count == 2
    assert "?1049l" in output.write.call_args.args[0]


def test_invalid_batch(app, now):
    from geostationary_wallpaper.domain import InvalidImage, Retry

    app.source.fetch.side_effect = InvalidImage("truncado")
    with pytest.raises(Retry):
        app.run(now)
    app.desktop.apply.assert_not_called()


def test_retry_without_download(app, now):
    app.desktop.apply.side_effect = OSError()
    with pytest.raises(OSError):
        app.run(now)
    pending = app.files.load().pending
    app.files.path(pending).unlink()
    app.run(now)
    assert app.files.load().seen == pending.stamp
    app.source.fetch.assert_called_once()
