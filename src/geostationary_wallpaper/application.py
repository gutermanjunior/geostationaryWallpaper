"""Coordena seleção, aplicação e recuperação sem depender do terminal."""

from dataclasses import replace
from datetime import datetime, timedelta
from hashlib import sha256

from .domain import (
    Desktop,
    InvalidImage,
    Record,
    Report,
    Retry,
    Source,
    State,
    Storage,
    candidates,
    parse,
)


class Update:
    def __init__(
        self, source: Source, files: Storage, desktop: Desktop, report: Report
    ):
        self.source = source
        self.files = files
        self.desktop = desktop
        self.report = report
        self.applied: Record | None = None

    def finish(self, record: Record) -> str:
        self.applied = record
        self.files.save(State(record, record.stamp))
        self.applied = None
        self.report("ativo", record.stamp)
        try:
            self.files.cleanup(record)
        except OSError as exc:
            self.report("aviso", f"Limpeza adiada • {exc}")
        return "Wallpaper atualizado"

    def apply(self, record: Record) -> str:
        self.report("fase", "Aplicando no Windows")
        self.desktop.apply(self.files.path(record))
        return self.finish(record)

    def run(self, now: datetime, dry: bool = False) -> str:
        state = self.files.load()
        if state.active:
            self.report("ativo", state.active.stamp)
        if state.seen:
            self.report("visto", state.seen)
        if state.pending and not dry:
            item = state.pending
            path = self.files.path(item)
            if self.files.valid(item):
                if self.applied == item or self.desktop.current() == path:
                    return self.finish(item)
                # Descarta tentativas que saíram da janela temporal.
                if now - parse(item.stamp) <= timedelta(minutes=180):
                    return self.apply(item)
            # Uma interrupção pode ter ocorrido depois da chamada Win32.
            # Na dúvida, conserva o limite temporal e ambas as imagens.
            state = replace(state, seen=item.stamp, pending=None)
            self.files.save(state)
            self.report(
                "aviso", "Pendência expirada ou sem JPEG válido • limite preservado"
            )

        invalid = False
        for stamp in candidates(now, state.seen):
            self.report("candidato", stamp)
            try:
                data = self.source.fetch(stamp)
            except InvalidImage as exc:
                invalid = True
                self.report("aviso", str(exc))
                continue
            if data is None:
                self.report("fase", "404 • próximo horário")
                continue
            item = Record(stamp, sha256(data).hexdigest())
            self.report("hash", item.digest)
            if dry:
                return "JPEG validado • simulação"
            if (
                state.active
                and state.active.digest == item.digest
                and self.files.valid(state.active)
            ):
                self.files.save(replace(state, seen=stamp))
                self.report("visto", stamp)
                return "Conteúdo idêntico • mantido"
            self.files.stage(item, data)
            self.files.save(replace(state, pending=item))
            return self.apply(item)
        if invalid:
            raise Retry("Nenhum JPEG válido recebido")
        return "Sem imagem mais recente"
