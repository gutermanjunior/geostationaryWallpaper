from __future__ import annotations

import geostationary


def test_main_executa_ciclo_e_trata_keyboardinterrupt(monkeypatch):
    calls = []

    monkeypatch.setattr(geostationary, "entrada_horas", lambda: 1)
    monkeypatch.setattr(geostationary, "fdeltas", lambda hours: [20])
    monkeypatch.setattr(geostationary, "fdownload_file", lambda delta: "image.jpg")
    monkeypatch.setattr(
        geostationary, "furl", lambda name: "https://example.test/" + name
    )
    monkeypatch.setattr(geostationary, "fexiste", lambda name: False)
    monkeypatch.setattr(
        geostationary, "fdownload",
        lambda *args: calls.append(("download", args)) or True,
    )
    monkeypatch.setattr(geostationary, "mudar_Wallpaper", lambda: "image.jpg")
    monkeypatch.setattr(
        geostationary, "fremove_old_files",
        lambda name: calls.append(("cleanup", name)),
    )

    values = iter([100.0, 101.0])
    monkeypatch.setattr(geostationary.time, "monotonic", lambda: next(values))

    def stop(_seconds):
        raise KeyboardInterrupt

    monkeypatch.setattr(geostationary.time, "sleep", stop)
    geostationary.main()

    assert calls[0][0] == "download"
    assert calls[1] == ("cleanup", "image.jpg")


def test_main_define_espera_zero_quando_ciclo_excede_intervalo(monkeypatch):
    sleeps = []
    monkeypatch.setattr(geostationary, "entrada_horas", lambda: 1)
    monkeypatch.setattr(geostationary, "fdeltas", lambda hours: [])
    monkeypatch.setattr(geostationary, "mudar_Wallpaper", lambda: "image.jpg")
    monkeypatch.setattr(geostationary, "fremove_old_files", lambda name: None)

    values = iter([100.0, 800.0])
    monkeypatch.setattr(geostationary.time, "monotonic", lambda: next(values))

    def stop(seconds):
        sleeps.append(seconds)
        raise KeyboardInterrupt

    monkeypatch.setattr(geostationary.time, "sleep", stop)
    geostationary.main()
    assert sleeps == [0]
