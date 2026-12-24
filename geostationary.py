"""Inicia a aplicação diretamente na árvore de fontes."""

if __name__ == "__main__":
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
    from geostationary_wallpaper.cli import main

    raise SystemExit(main())
