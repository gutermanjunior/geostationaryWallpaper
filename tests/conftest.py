"""Isola a rede, o desktop e o diretório da aplicação."""

from datetime import UTC, datetime
from unittest.mock import Mock

import pytest
import requests

from geostationary_wallpaper.application import Update
from geostationary_wallpaper.storage import Files
from geostationary_wallpaper.windows import Windows


@pytest.fixture(autouse=True)
def isolate(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)

    def fail(*args, **kwargs):
        pytest.fail("Acesso externo inesperado")

    monkeypatch.setattr(requests.Session, "request", fail)
    monkeypatch.setattr(Windows, "__init__", fail)


@pytest.fixture
def now():
    return datetime(2026, 12, 24, 12, 37, tzinfo=UTC)


@pytest.fixture
def app(tmp_path):
    files = Files(tmp_path / "local", tmp_path / "cache")
    source = Mock()
    source.fetch.return_value = b"JPEG"
    desktop = Mock()
    desktop.current.return_value = None
    return Update(source, files, desktop, Mock())
