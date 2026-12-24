"""Agenda ciclos sem sobreposição e atende comandos entre operações."""

import random
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from threading import Event

from .domain import Blocked, Report, Retry


@dataclass
class Controls:
    stop: Event = field(default_factory=Event)
    pause: Event = field(default_factory=Event)
    refresh: Event = field(default_factory=Event)


def backoff(attempt: int) -> float:
    base = (10, 20, 40, 80, 160, 300)[min(5, max(attempt, 0))]
    return min(300, base + random.uniform(0, base / 10))


def schedule(
    run: Callable[[datetime], str],
    controls: Controls,
    report: Report,
    interval: int,
    once: bool,
) -> int:
    attempts = 0
    deadline = minimum = 0.0
    while not controls.stop.is_set():
        start = time.monotonic()
        if (
            controls.pause.is_set()
            or start < minimum
            or (start < deadline and not controls.refresh.is_set())
        ):
            controls.stop.wait(0.15)
            continue
        controls.refresh.clear()
        report("fase", "Consultando NOAA")
        status = 0
        try:
            message = run(datetime.now(UTC))
        except (Retry, OSError) as exc:
            delay = max(backoff(attempts), exc.after if isinstance(exc, Retry) else 0)
            attempts += 1
            minimum = time.monotonic() + delay
            deadline = minimum
            message = f"Tentativa {attempts} • {exc}"
            status = 1
        except Blocked as exc:
            message = f"Atenção • {exc}"
            deadline = time.monotonic() + interval
            status = 2
        else:
            attempts = 0
            deadline = start + interval
            if deadline <= time.monotonic():
                deadline = time.monotonic() + interval
        report("resultado", message)
        report("prazo", str(deadline))
        if once:
            return status
    return 0
