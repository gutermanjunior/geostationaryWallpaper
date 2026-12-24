"""Modelo temporal do ABI e contratos dos adaptadores externos."""

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Protocol

FORMAT = "%Y%j%H%M"
Report = Callable[[str, str], None]


class Retry(Exception):
    """Falha transitória com espera mínima opcional em segundos."""

    def __init__(self, message: str, after: float = 0):
        super().__init__(message)
        self.after = after


class InvalidImage(Exception):
    """Candidato sem imagem utilizável."""


class Blocked(Exception):
    """Falha que requer diagnóstico antes de nova tentativa rápida."""


def parse(stamp: str) -> datetime:
    """Rejeita datas normalizadas implicitamente e intervalos fora da grade."""
    if not isinstance(stamp, str) or not re.fullmatch("[0-9]{10}0", stamp):
        raise ValueError("Identificador GOES inválido")
    instant = datetime.strptime(stamp, FORMAT).replace(tzinfo=UTC)
    if instant.strftime(FORMAT) != stamp:
        raise ValueError("Dia ordinal inválido")
    return instant


def candidates(now: datetime, floor: str = "", minutes: int = 180) -> Iterator[str]:
    """Começa na grade UTC atual e respeita a idade máxima real."""
    if now.utcoffset() is None or minutes < 0:
        raise ValueError("Fuso ou janela inválidos")
    if floor:
        parse(floor)
    now = now.astimezone(UTC)
    tick = now.replace(minute=now.minute // 10 * 10, second=0, microsecond=0)
    while now - tick <= timedelta(minutes=minutes):
        stamp = tick.strftime(FORMAT)
        if stamp <= floor:
            break
        yield stamp
        tick -= timedelta(minutes=10)


@dataclass(frozen=True)
class Record:
    stamp: str
    digest: str

    def __post_init__(self):
        parse(self.stamp)
        if not isinstance(self.digest, str) or not re.fullmatch(
            "[0-9a-f]{64}", self.digest
        ):
            raise ValueError("SHA-256 inválido")

    @property
    def name(self) -> str:
        return f"wallpaper_{self.stamp}_{self.digest[:12]}.jpg"


@dataclass(frozen=True)
class State:
    active: Record | None = None
    seen: str = ""
    pending: Record | None = None

    def __post_init__(self):
        if self.seen:
            parse(self.seen)
        if self.active and self.active.stamp > self.seen:
            raise ValueError("Estado temporal inconsistente")
        if self.pending and self.pending.stamp <= self.seen:
            raise ValueError("Pendência antiga")


class Source(Protocol):
    def fetch(self, stamp: str) -> bytes | None: ...


class Desktop(Protocol):
    def apply(self, path: Path) -> None: ...
    def current(self) -> Path | None: ...


class Storage(Protocol):
    def load(self) -> State: ...
    def save(self, state: State) -> None: ...
    def stage(self, record: Record, data: bytes) -> Path: ...
    def path(self, record: Record) -> Path: ...
    def valid(self, record: Record) -> bool: ...
    def cleanup(self, active: Record) -> None: ...
