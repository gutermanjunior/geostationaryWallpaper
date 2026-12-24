"""Painel interativo Win32. Somente a thread principal escreve no console."""

import ctypes
import shutil
import sys
import time
from collections import deque
from collections.abc import Callable
from ctypes import wintypes
from datetime import datetime
from threading import Lock, Thread

from .domain import parse
from .scheduler import Controls

ESC = "\x1b["
TEAL = "38;5;80"
BLUE = "38;5;111"
DIM = "38;5;246"
GOLD = "38;5;222"


def observation(stamp: str) -> str:
    if not stamp:
        return "—"
    dt = parse(stamp)
    return f"{dt:%d/%m/%Y  %H:%M} UTC   /   {dt.astimezone():%H:%M} local"


class Panel:
    def __init__(self, mode: str):
        self.mode = mode
        self.lock = Lock()
        self.values = {}
        self.history = deque(maxlen=8)
        self.detail = False

    def report(self, key: str, value: str) -> None:
        value = "".join(c if c.isprintable() else " " for c in value)
        with self.lock:
            if key == "download":
                self.values["fase"] = "Recebendo imagem em RAM"
            if key == "candidato":
                self.values.update(download="—", hash="—", fase="Consultando NOAA")
            if key == "ativo":
                self.values["visto"] = value
            self.values[key] = value
            if key in ("resultado", "aviso"):
                self.history.appendleft(f"{datetime.now():%H:%M:%S}   {value}")
                self.values["fase"] = value

    def render(self, controls: Controls, width: int, height: int) -> str:
        with self.lock:
            v = self.values.copy()
            history = list(self.history)
        w = max(1, min(width - 1, 100))
        rows = []

        def line(text="", color="0"):
            rows.append(f"{ESC}{color}m{text[:w]}{ESC}0m{ESC}K")

        paused = controls.pause.is_set()
        remaining = max(0, int(float(v.get("prazo", 0)) - time.monotonic() + 0.99))
        timer = "PAUSA" if paused else f"{remaining // 60:02}:{remaining % 60:02}"
        line(
            f"  GOES  /  19     GEOSTATIONARY WALLPAPER     {self.mode}     {datetime.now():%H:%M:%S}",
            TEAL,
        )
        line(
            "  ABI   •   FULL DISK   /   GeoColor   /   5424 × 5424 px   /   NOAA", DIM
        )
        line("─" * w, DIM)
        line("  " + v.get("fase", "Iniciando…"), GOLD)
        line(
            f"  Próximo ciclo   {timer}    {'• atualização solicitada' if controls.refresh.is_set() else ''}",
            TEAL,
        )
        line("  Aplicada        " + observation(v.get("ativo", "")))
        line("  Candidata       " + observation(v.get("candidato", "")))
        line("  Recebido        " + v.get("download", "—"))
        if self.detail:
            line("  Última vista    " + observation(v.get("visto", "")))
            checksum = v.get("hash", "—")
            line("  SHA-256         " + checksum[:32], BLUE)
            if len(checksum) > 32:
                line("                  " + checksum[32:], BLUE)
            line("  Armazenamento   RAM → JPEG temporário   /   HTTPS", DIM)
        line("─" * w, DIM)
        line("  EVENTOS   /   hora local", BLUE)
        for log in history:
            line("  " + log)
        rows = rows[: max(0, height - 2)]
        line("  [R] Atualizar   [P] Pausa   [D] Detalhes   [Q] Sair", TEAL)
        return ESC + "H" + "\r\n".join(rows) + ESC + "J"


def command(key: str, controls: Controls, panel: Panel) -> None:
    match key.lower():
        case "q":
            controls.stop.set()
        case "r":
            controls.refresh.set()
        case "p":
            if controls.pause.is_set():
                controls.pause.clear()
            else:
                controls.pause.set()
        case "d":
            panel.detail = not panel.detail


def interactive(panel: Panel, controls: Controls, task: Callable[[], int]) -> int:
    import msvcrt

    kernel = ctypes.WinDLL("kernel32")
    handle = wintypes.HANDLE(msvcrt.get_osfhandle(sys.stdout.fileno()))
    old = wintypes.DWORD()
    if not kernel.GetConsoleMode(
        handle, ctypes.byref(old)
    ) or not kernel.SetConsoleMode(handle, old.value | 4):
        raise OSError("Console incompatível. Use --plain.")
    result = []

    def work():
        try:
            result.append(task())
        except InterruptedError:
            result.append(0)
        except Exception as exc:
            result.append(exc)

    thread = Thread(target=work)
    try:
        sys.stdout.write(ESC + "?1049h" + ESC + "?25l")
        thread.start()
        previous = ""
        while thread.is_alive():
            if msvcrt.kbhit():
                key = msvcrt.getwch()
                if key in ("\x00", "\xe0"):
                    msvcrt.getwch()
                else:
                    command(key, controls, panel)
            if controls.stop.is_set():
                panel.report("fase", "Encerrando • aguardando operação atual")
            frame = panel.render(controls, *shutil.get_terminal_size())
            if frame != previous:
                sys.stdout.write(frame)
                sys.stdout.flush()
                previous = frame
            thread.join(0.12)
    finally:
        controls.stop.set()
        sys.stdout.write(ESC + "0m" + ESC + "?25h" + ESC + "?1049l")
        sys.stdout.flush()
        if thread.ident is not None:
            thread.join()
        kernel.SetConsoleMode(handle, old.value)
    if isinstance(result[0], Exception):
        raise result[0]
    return result[0]
