from __future__ import annotations

from io import BytesIO

import requests
from PIL import Image

import geostationary


class FakeResponse:
    def __init__(self, status_code=200, payload=b""):
        self.status_code = status_code
        self.payload = payload
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.closed = True

    def raise_for_status(self):
        if self.status_code >= 400 and self.status_code != 404:
            raise requests.HTTPError(f"HTTP {self.status_code}")

    def iter_content(self, chunk_size):
        yield self.payload


def jpeg_bytes():
    buffer = BytesIO()
    Image.new("RGB", (2, 2), "blue").save(buffer, format="JPEG")
    return buffer.getvalue()


def test_fdownload_baixa_e_valida_jpeg(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    response = FakeResponse(payload=jpeg_bytes())
    monkeypatch.setattr(geostationary.requests, "get", lambda *a, **k: response)
    assert geostationary.fdownload(
        "imagem.jpg", "https://example.test/imagem.jpg", False
    )
    assert (tmp_path / "imagem.jpg").is_file()
    assert not (tmp_path / "imagem.jpg.part").exists()
    assert response.closed


def test_fdownload_nao_faz_http_quando_existe_true(monkeypatch):
    def unexpected(*args, **kwargs):
        raise AssertionError("A chamada HTTP não era esperada")

    monkeypatch.setattr(geostationary.requests, "get", unexpected)
    assert geostationary.fdownload(
        "imagem.jpg", "https://example.test/imagem.jpg", True
    )


def test_fdownload_trata_http_404(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        geostationary.requests, "get",
        lambda *a, **k: FakeResponse(status_code=404),
    )
    assert not geostationary.fdownload(
        "imagem.jpg", "https://example.test/imagem.jpg", False
    )
    assert not (tmp_path / "imagem.jpg").exists()


def test_fdownload_trata_erro_http(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        geostationary.requests, "get",
        lambda *a, **k: FakeResponse(status_code=500),
    )
    assert not geostationary.fdownload(
        "imagem.jpg", "https://example.test/imagem.jpg", False
    )
    assert not (tmp_path / "imagem.jpg.part").exists()


def test_fdownload_rejeita_conteudo_que_nao_e_imagem(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        geostationary.requests, "get",
        lambda *a, **k: FakeResponse(payload=b"nao e uma imagem"),
    )
    assert not geostationary.fdownload(
        "imagem.jpg", "https://example.test/imagem.jpg", False
    )
    assert not (tmp_path / "imagem.jpg").exists()
    assert not (tmp_path / "imagem.jpg.part").exists()


def test_fdownload_trata_timeout(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    def fail(*args, **kwargs):
        raise requests.Timeout("tempo esgotado")

    monkeypatch.setattr(geostationary.requests, "get", fail)
    assert not geostationary.fdownload(
        "imagem.jpg", "https://example.test/imagem.jpg", False
    )
    assert not (tmp_path / "imagem.jpg.part").exists()
