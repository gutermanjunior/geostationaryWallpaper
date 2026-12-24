"""Fluxos completos em diretórios temporários sem tocar no desktop."""

import json
from datetime import timedelta
from unittest.mock import Mock, call

import pytest

from geostationary_wallpaper.application import Update
from geostationary_wallpaper.domain import Blocked, InvalidImage, Retry, State


def test_latest(app, now):
    app.source.fetch.side_effect = [None, InvalidImage(), b"ok"]
    app.run(now)
    assert app.source.fetch.call_args_list == [
        call("20263581230"),
        call("20263581220"),
        call("20263581210"),
    ]
    state = app.files.load()
    assert state.seen == "20263581210"
    assert app.files.valid(state.active)
    app.desktop.apply.assert_called_once_with(app.files.path(state.active))


def test_transient(app, now):
    app.source.fetch.side_effect = Retry("503")
    with pytest.raises(Retry):
        app.run(now)
    app.source.fetch.assert_called_once()
    assert app.files.load() == State()


def test_dry(app, now, tmp_path):
    app.run(now, True)
    assert not list(tmp_path.iterdir())
    app.desktop.apply.assert_not_called()


def test_same_bytes_new_time(app, now):
    app.run(now)
    first = app.files.load()
    app.run(now + timedelta(minutes=10))
    assert app.files.load().active == first.active
    assert app.files.load().seen == "20263581240"
    assert app.desktop.apply.call_count == 1


def test_no_regression_even_missing(app, now):
    app.run(now)
    app.files.path(app.files.load().active).unlink()
    app.run(now)
    app.run(now - timedelta(minutes=20))
    app.source.fetch.assert_called_once()


def test_windows_retry(app, now):
    app.desktop.apply.side_effect = [OSError(), None]
    with pytest.raises(OSError):
        app.run(now)
    assert app.files.load().active is None
    assert app.files.load().pending
    app.run(now)
    assert app.files.load().pending is None
    app.source.fetch.assert_called_once()
    assert app.desktop.apply.call_count == 2


def test_state_failure_after_apply(app, now, monkeypatch):
    save = app.files.save

    def fail(state):
        if state.active:
            raise OSError
        save(state)

    with monkeypatch.context() as m:
        m.setattr(app.files, "save", fail)
        with pytest.raises(OSError):
            app.run(now)
    pending = app.files.load().pending
    app.desktop.current.return_value = app.files.path(pending)
    Update(app.source, app.files, app.desktop, Mock()).run(now)
    assert app.files.load().active == pending
    app.desktop.apply.assert_called_once()
    app.source.fetch.assert_called_once()


def test_cleanup(app, now):
    app.run(now)
    old = app.files.load().active
    foreign = [
        "notes.part",
        "wallpaper_photo.jpg",
        "wallpaper_20263581200_aaaaaaaaaaaa.jpg",
    ]
    for name in foreign:
        (app.files.cache / name).write_bytes(b"mine")
    app.source.fetch.return_value = b"new"
    app.desktop.apply.side_effect = [OSError(), None]
    later = now + timedelta(minutes=10)
    with pytest.raises(OSError):
        app.run(later)
    assert app.files.valid(old)
    app.run(later)
    assert not app.files.path(old).exists()
    assert all((app.files.cache / name).exists() for name in foreign)


def test_corrupt(app, now):
    app.files.root.mkdir()
    app.files.state.write_text("{")
    with pytest.raises(Blocked):
        app.run(now)
    app.source.fetch.assert_not_called()


def test_migration(app, now):
    app.run(now)
    record = app.files.load().active
    app.files.state.unlink()
    path = app.files.cache / "state.json"
    info = dict(timestamp=record.stamp, filename=record.name, sha256=record.digest)
    path.write_text(json.dumps(info))
    assert app.files.load().active == record
    info["filename"] = "../other.jpg"
    path.write_text(json.dumps(info))
    with pytest.raises(Blocked):
        app.files.load()


def test_instance(app):
    with app.files.lock(), pytest.raises(Blocked), app.files.lock():
        pytest.fail("Segunda instância aceita")
