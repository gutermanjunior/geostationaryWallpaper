"""Estado persistente, migração da V2 e arquivos temporários controlados."""

import hashlib
import json
import os
import re
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path

from .domain import Blocked, Record, State


def atomic(path: Path, data: bytes) -> None:
    """Publica no mesmo volume, sem expor uma gravação parcial."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=path.parent, delete=False, suffix=".part"
        ) as file:
            temp = Path(file.name)
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def regular(path: Path) -> bool:
    return path.is_file() and not path.is_symlink() and not path.is_junction()


def digest(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


class Files:
    def __init__(self, root: Path, cache: Path):
        self.root = root
        self.cache = cache
        self.state = root / "state.json"

    @contextmanager
    def lock(self) -> Iterator[None]:
        """O Windows libera o bloqueio também quando o processo termina."""
        import msvcrt

        self.root.mkdir(parents=True, exist_ok=True)
        with (self.root / "instance.lock").open("a+b") as handle:
            handle.seek(0)
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                raise Blocked("Outra instância ativa ou bloqueio indisponível") from exc
            yield

    def path(self, record: Record) -> Path:
        return self.cache / record.name

    def valid(self, record: Record) -> bool:
        path = self.path(record)
        return regular(path) and digest(path) == record.digest

    def load(self) -> State:
        legacy = self.cache / "state.json"
        path = self.state if self.state.exists() else legacy
        if not path.exists():
            return State()
        try:
            if not regular(path) or path.stat().st_size > 16384:
                raise ValueError("Arquivo de estado inválido")
            data = json.loads(path.read_text(encoding="utf8"))
            if path == legacy:
                active = Record(data["timestamp"], data["sha256"])
                if active.name != data["filename"]:
                    raise ValueError("Nome legado inconsistente")
                return State(active, active.stamp)
            if data["schema"] != 1 or not isinstance(data["seen"], str):
                raise ValueError("Esquema inválido")
            return State(
                Record(**data["active"]) if data["active"] is not None else None,
                data["seen"],
                Record(**data["pending"]) if data["pending"] is not None else None,
            )
        except (ValueError, TypeError, KeyError, RecursionError) as exc:
            raise Blocked(f"Estado inconsistente em {path}") from exc

    def save(self, state: State) -> None:
        atomic(
            self.state, json.dumps({"schema": 1, **asdict(state)}, indent=2).encode()
        )

    def stage(self, record: Record, data: bytes) -> Path:
        if hashlib.sha256(data).hexdigest() != record.digest:
            raise ValueError("Conteúdo divergente")
        path = self.path(record)
        if path.is_symlink() or path.is_junction():
            raise Blocked("Destino redirecionado")
        if not self.valid(record):
            atomic(path, data)
        return path

    def cleanup(self, active: Record) -> None:
        """Só remove JPEGs do produto com nome e conteúdo coerentes."""
        if not self.valid(active):
            raise Blocked("Imagem ativa indisponível")
        for path in self.cache.iterdir():
            match = re.fullmatch(
                r"wallpaper_([0-9]{11})_([a-f0-9]{12})\.jpg", path.name
            )
            if match and path.name != active.name and regular(path):
                checksum = digest(path)
                try:
                    owned = Record(match[1], checksum)
                except ValueError:
                    continue
                if owned.name == path.name and owned.stamp < active.stamp:
                    path.unlink()
