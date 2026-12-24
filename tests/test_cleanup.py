from __future__ import annotations

import geostationary


def test_fremove_old_files_preserva_recentes_e_wallpaper(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    names = ["old.jpg", "recent.jpg", "wallpaper.jpg"]
    for name in names:
        (tmp_path / name).write_bytes(b"x")

    monkeypatch.setattr(geostationary, "flistapasta_Filter", lambda: names)
    monkeypatch.setattr(geostationary, "fdeltas", lambda hours: [20, 30])
    monkeypatch.setattr(geostationary, "entrada_horas", lambda: 1)
    monkeypatch.setattr(
        geostationary, "fdownload_file",
        lambda delta: {20: "recent.jpg", 30: "another-recent.jpg"}[delta],
    )

    geostationary.fremove_old_files("wallpaper.jpg")

    assert not (tmp_path / "old.jpg").exists()
    assert (tmp_path / "recent.jpg").exists()
    assert (tmp_path / "wallpaper.jpg").exists()


def test_fremove_old_files_suspende_sem_wallpaper_confirmado(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "old.jpg").write_bytes(b"x")
    monkeypatch.setattr(
        geostationary, "flistapasta_Filter", lambda: ["old.jpg"]
    )
    geostationary.fremove_old_files(None)
    assert (tmp_path / "old.jpg").exists()
