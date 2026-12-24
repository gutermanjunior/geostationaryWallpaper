"""Exercita o painel, o agendador e a fronteira Win32 isoladamente."""

from unittest.mock import Mock

import pytest

from geostationary_wallpaper import cli, scheduler, windows
from geostationary_wallpaper.domain import Blocked, Retry
from geostationary_wallpaper.terminal import Panel, command


@pytest.mark.parametrize(
    "attempt,base", [(0, 10), (1, 20), (2, 40), (3, 80), (4, 160), (5, 300), (300, 300)]
)
def test_delay(attempt, base):
    assert base <= scheduler.backoff(attempt) <= min(300, base * 1.1)


@pytest.mark.parametrize(
    "error,status", [(OSError(), 1), (Retry("429", 55), 1), (Blocked("401"), 2)]
)
def test_exit(error, status):
    run = Mock(side_effect=error)
    assert scheduler.schedule(run, scheduler.Controls(), Mock(), 600, True) == status
    run.assert_called_once()


def test_schedule(monkeypatch):
    clock = Mock()
    clock.monotonic.side_effect = [1, 710, 720]
    monkeypatch.setattr(scheduler, "time", clock)
    report = Mock()
    assert (
        scheduler.schedule(lambda now: "ok", scheduler.Controls(), report, 600, True)
        == 0
    )
    report.assert_called_with("prazo", "1320")


def test_keys():
    c = scheduler.Controls()
    p = Panel("DEMO")
    p.report("ativo", "20263581230")
    p.report("resultado", "Imagem atualizada")
    command("D", c, p)
    command("p", c, p)
    frame = p.render(c, 95, 22)
    assert all(
        word in frame
        for word in ["DEMO", "PAUSA", "SHA-256", "12:30 UTC", "Imagem atualizada"]
    )
    command("P", c, p)
    command("r", c, p)
    assert not c.pause.is_set() and c.refresh.is_set()
    command("q", c, p)
    assert c.stop.is_set()


def test_demo(capsys):
    assert cli.main(["--once", "--demo"]) == 0
    assert "offline" in capsys.readouterr().out


def test_config(tmp_path):
    config = tmp_path / "config.toml"
    config.write_text("interval_seconds=300")
    assert cli.main(["--demo", "--once", "--config", str(config)]) == 0
    config.write_text("interval_seconds=-1")
    with pytest.raises(SystemExit):
        cli.main(["--demo", "--once", "--config", str(config)])


def test_interval():
    with pytest.raises(SystemExit):
        cli.main(["--demo", "--interval", "0"])


def test_windows(tmp_path):
    desktop = object.__new__(windows.Windows)
    desktop.spi = Mock(return_value=1)
    path = tmp_path / "órbita.jpg"
    path.touch()
    desktop.apply(path)
    action, zero, buffer, flags = desktop.spi.call_args.args
    assert (action, zero, buffer.value, flags) == (20, 0, str(path), 3)

    def read(action, count, buffer, flags):
        assert action == 115
        buffer.value = str(path)
        return 1

    desktop.spi.side_effect = read
    assert desktop.current() == path
    desktop.spi = Mock(return_value=0)
    with pytest.raises(OSError):
        desktop.apply(path)
    assert desktop.current() is None


def test_fresh_after_failure(app, now, monkeypatch):
    monkeypatch.setattr(app.files, "save", Mock(side_effect=OSError()))
    with pytest.raises(OSError):
        app.run(now)
    app.desktop.apply.assert_not_called()
