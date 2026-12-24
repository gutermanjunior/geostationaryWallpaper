from __future__ import annotations

import datetime
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import geostationary  # noqa: E402


class FrozenDateTime(datetime.datetime):
    current = datetime.datetime(2026, 12, 24, 12, 37, 45, tzinfo=datetime.UTC)

    @classmethod
    def now(cls, tz=None):
        if tz is None:
            return cls.current.replace(tzinfo=None)
        return cls.current.astimezone(tz)


@pytest.fixture
def frozen_datetime(monkeypatch):
    monkeypatch.setattr(geostationary.datetime, "datetime", FrozenDateTime)
    return FrozenDateTime
