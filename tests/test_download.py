"""Respostas HTTP locais com JPEG sintético."""

from io import BytesIO
from unittest.mock import MagicMock, Mock

import pytest
import requests
from PIL import Image

from geostationary_wallpaper import noaa
from geostationary_wallpaper.domain import Blocked, InvalidImage, Retry


def picture(fmt="JPEG", size=(64, 64)):
    buf = BytesIO()
    Image.new("RGB", size, "blue").save(buf, fmt)
    return buf.getvalue()


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(noaa, "SIZE", (64, 64))
    session = MagicMock()
    reply = MagicMock(status_code=200, headers={})
    session.get.return_value.__enter__.return_value = reply
    return noaa.NOAA(session, Mock()), reply


stamp = "20263581230"


@pytest.mark.parametrize("status", [429, 500, 502, 503, 504, 408])
def test_retry(status, client):
    source, reply = client
    reply.status_code = status
    reply.headers["Retry-After"] = "45"
    with pytest.raises(Retry) as error:
        source.fetch(stamp)
    assert error.value.after == 45


@pytest.mark.parametrize("status", [304, 403, 401, 302, 206])
def test_blocked(client, status):
    source, reply = client
    reply.status_code = status
    with pytest.raises(Blocked):
        source.fetch(stamp)


def test_404(client):
    source, reply = client
    reply.status_code = 404
    assert source.fetch(stamp) is None
    reply.iter_content.assert_not_called()


def test_timeout(client):
    source, reply = client
    reply.iter_content.side_effect = requests.Timeout()
    with pytest.raises(Retry):
        source.fetch(stamp)


@pytest.mark.parametrize(
    "data", [b"", b"HTML", picture("PNG"), picture(size=(4, 4)), picture()[:-20]]
)
def test_bad_image(client, data):
    with pytest.raises(InvalidImage):
        noaa.validate(data)


def test_stream(client, tmp_path, monkeypatch):
    source, reply = client
    data = picture()
    reply.iter_content.return_value = [data[:30], b"", data[30:]]
    monkeypatch.setattr(noaa, "LIMIT", len(data))
    assert source.fetch(stamp) == data
    assert not list(tmp_path.iterdir())
    monkeypatch.setattr(noaa, "LIMIT", len(data) - 1)
    with pytest.raises(InvalidImage):
        source.fetch(stamp)


def test_declared_length(client):
    source, reply = client
    reply.headers["Content-Length"] = str(noaa.LIMIT + 1)
    with pytest.raises(InvalidImage):
        source.fetch(stamp)
    reply.iter_content.assert_not_called()
