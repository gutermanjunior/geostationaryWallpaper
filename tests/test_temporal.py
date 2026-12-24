from __future__ import annotations

import datetime

import pytest

import geostationary


@pytest.mark.parametrize(
    ("instant", "delay", "expected"),
    [
        (datetime.datetime(2026, 12, 24, 12, 37, 45, tzinfo=datetime.UTC), 0, "20263581230"),
        (datetime.datetime(2026, 12, 24, 12, 37, 45, tzinfo=datetime.UTC), 10, "20263581220"),
        (datetime.datetime(2026, 12, 24, 12, 37, 45, tzinfo=datetime.UTC), 20, "20263581210"),
        (datetime.datetime(2026, 12, 24, 12, 9, 59, tzinfo=datetime.UTC), 0, "20263581200"),
        (datetime.datetime(2026, 1, 1, 0, 4, 59, tzinfo=datetime.UTC), 0, "20260010000"),
        (datetime.datetime(2024, 3, 1, 0, 4, 59, tzinfo=datetime.UTC), 0, "20240610000"),
        (datetime.datetime(2024, 3, 1, 0, 4, 59, tzinfo=datetime.UTC), 10, "20240602350"),
    ],
)
def test_fdatahora_trunca_para_dez_minutos(
    frozen_datetime, instant, delay, expected
):
    frozen_datetime.current = instant
    assert geostationary.fdatahora(delay) == expected


def test_fdatahora_usa_atraso_padrao(frozen_datetime):
    frozen_datetime.current = datetime.datetime(
        2026, 12, 24, 12, 37, 45, tzinfo=datetime.UTC
    )
    assert geostationary.fdatahora() == "20263581210"


@pytest.mark.parametrize(
    ("horas", "expected"),
    [
        (2, list(range(140, 10, -10))),
        (1, list(range(80, 10, -10))),
        (1 / 3, [40, 30, 20]),
        (0, []),
    ],
)
def test_fdeltas_gera_intervalos(horas, expected):
    assert geostationary.fdeltas(horas) == expected


def test_entrada_horas_retorna_uma_hora():
    assert geostationary.entrada_horas() == 1
