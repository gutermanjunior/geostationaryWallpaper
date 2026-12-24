"""Grade UTC, limites e identificação do produto."""

from datetime import UTC, datetime, timedelta, timezone

import pytest

from geostationary_wallpaper.domain import candidates, parse
from geostationary_wallpaper.noaa import url


@pytest.mark.parametrize(
    "bad",
    [
        "20263660000",
        "20260000000",
        "20263672410",
        "20260012061",
        "20260011201",
        "2026001000",
        "202600100000",
        "abcdefghijk",
        None,
        "２０２６００１００００",
    ],
)
def test_invalid(bad):
    with pytest.raises(ValueError):
        parse(bad)


@pytest.mark.parametrize(
    ("when", "expected"),
    [
        ("2024-03-01T00:04:59+00:00", "20240602350"),
        ("2025-01-01T00:00:00+00:00", "20243662350"),
        ("2026-01-01T00:00:00+00:00", "20253652350"),
    ],
)
def test_boundaries(when, expected):
    assert list(candidates(datetime.fromisoformat(when)))[1] == expected


def test_grid(now):
    stamps = list(candidates(now))
    assert len(stamps) == 18
    assert stamps[0] == "20263581230"
    assert stamps[-1] == "20263580940"
    assert stamps == list(candidates(now.astimezone(timezone(timedelta(hours=-3)))))
    assert len(list(candidates(now.replace(minute=30)))) == 19
    assert list(candidates(now, stamps[1])) == stamps[:1]
    assert parse(stamps[0]).tzinfo == UTC


def test_naive(now):
    with pytest.raises(ValueError):
        list(candidates(now.replace(tzinfo=None)))


def test_product():
    assert url("20263581230") == (
        "https://cdn.star.nesdis.noaa.gov/GOES19/ABI/FD/GEOCOLOR/"
        "20263581230_GOES19-ABI-FD-GEOCOLOR-5424x5424.jpg"
    )
