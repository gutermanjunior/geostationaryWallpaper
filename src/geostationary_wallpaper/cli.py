"""Monta os adaptadores de produção e oferece uma demonstração offline."""

import argparse
import os
import sys
import tempfile
import tomllib
from contextlib import nullcontext
from datetime import datetime
from pathlib import Path

import requests

from .application import Update
from .domain import Blocked, candidates
from .noaa import NOAA
from .scheduler import Controls, schedule
from .storage import Files
from .terminal import Panel, interactive
from .windows import Windows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="GOES-19 • papel de parede do Windows")
    parser.add_argument("--plain", action="store_true", help="saída linear sem painel")
    parser.add_argument("--once", action="store_true", help="executa um ciclo e sai")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--dry-run", action="store_true", help="consulta e valida sem aplicar"
    )
    mode.add_argument(
        "--demo", action="store_true", help="painel offline com dados simulados"
    )
    parser.add_argument(
        "--interval", type=int, default=None, help="intervalo em segundos (60 a 86400)"
    )
    parser.add_argument("--config", type=Path, help="arquivo TOML opcional")
    args = parser.parse_args(argv)
    settings = {}
    if args.config:
        try:
            settings = tomllib.loads(args.config.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        if (
            settings.keys() - {"interval_seconds", "plain"}
            or type(settings.get("plain", False)) is not bool
            or type(settings.get("interval_seconds", 600)) is not int
        ):
            parser.error("Configuração inválida. Consulte config.example.toml.")
    if args.interval is None:
        args.interval = settings.get("interval_seconds", 600)
    args.plain = args.plain or settings.get("plain", False)
    if not 60 <= args.interval <= 86400:
        parser.error("Intervalo fora dos limites")
    if os.name != "nt" and not args.demo:
        parser.error("Requer Microsoft Windows")
    tui = not (args.plain or args.once) and sys.stdout.isatty() and sys.stdin.isatty()
    panel = Panel("DEMO" if args.demo else "SIMULAÇÃO" if args.dry_run else "AO VIVO")
    controls = Controls()

    def report(key: str, value: str):
        if controls.stop.is_set() and key in ("candidato", "download", "fase"):
            raise InterruptedError()
        if tui:
            panel.report(key, value)
        elif key not in ("download", "prazo"):
            print(f"{datetime.now():%H:%M:%S}  {key:10}  {value}", flush=True)

    def task() -> int:
        if args.demo:

            def demo(now: datetime) -> str:
                stamp = next(candidates(now))
                report("candidato", stamp)
                report("download", "14.72 MiB (simulado)")
                report("ativo", stamp)
                return "Demonstração offline • sem alterações"

            return schedule(demo, controls, report, args.interval, args.once)
        name = "geostationaryWallpaper"
        files = Files(
            Path(os.environ["LOCALAPPDATA"]) / name, Path(tempfile.gettempdir()) / name
        )
        with (
            nullcontext() if args.dry_run else files.lock(),
            requests.Session() as session,
        ):
            updater = Update(NOAA(session, report), files, Windows(), report)
            return schedule(
                lambda now: updater.run(now, args.dry_run),
                controls,
                report,
                args.interval,
                args.once,
            )

    try:
        return interactive(panel, controls, task) if tui else task()
    except KeyboardInterrupt:
        return 130
    except (Blocked, OSError, KeyError) as exc:
        print(f"Falha de inicialização • {exc}", file=sys.stderr)
        return 2
