from __future__ import annotations

import datetime

import geostationary


def test_fdownload_file_usa_padrao_goes_atual(frozen_datetime):
    frozen_datetime.current = datetime.datetime(
        2026, 12, 24, 12, 37, 45, tzinfo=datetime.UTC
    )
    assert geostationary.fdownload_file() == (
        "20263581210_GOES19-ABI-FD-GEOCOLOR-5424x5424.jpg"
    )


def test_furl_monta_url_completa():
    nome = "20263581210_GOES19-ABI-FD-GEOCOLOR-5424x5424.jpg"
    assert geostationary.furl(nome) == (
        "https://cdn.star.nesdis.noaa.gov/GOES19/ABI/FD/GEOCOLOR/" + nome
    )


def test_furl_parametro_delay_nao_altera_url():
    assert geostationary.furl("imagem.jpg", delay=5) == (
        geostationary.furl("imagem.jpg", delay=120)
    )


def test_flistapasta_filter_seleciona_somente_produto_atual(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    valid = "20263581210_GOES19-ABI-FD-GEOCOLOR-5424x5424.jpg"
    invalid = [
        "2026358121X_GOES19-ABI-FD-GEOCOLOR-5424x5424.jpg",
        "20263581210_GOES16-ABI-FD-GEOCOLOR-5424x5424.jpg",
        "20263581210_GOES19-ABI-FD-GEOCOLOR-5424x5424.png",
        "20263581210_GOES19-ABI-FD-GEOCOLOR-5424x5424.jpg.part",
        "123_GOES19-ABI-FD-GEOCOLOR-5424x5424.jpg",
    ]
    for name in [valid, *invalid]:
        (tmp_path / name).write_bytes(b"")
    (tmp_path / "diretorio").mkdir()
    assert geostationary.flistapasta_Filter() == [valid]


def test_fdownload_file_e_filtro_sao_consistentes(
    frozen_datetime, tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    frozen_datetime.current = datetime.datetime(
        2026, 12, 24, 12, 37, 45, tzinfo=datetime.UTC
    )
    name = geostationary.fdownload_file()
    (tmp_path / name).write_bytes(b"")
    assert geostationary.flistapasta_Filter() == [name]
