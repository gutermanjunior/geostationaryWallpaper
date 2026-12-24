from __future__ import annotations

from PIL import Image

import geostationary


def test_change_wallpaper_rejeita_caminho_inexistente(tmp_path, monkeypatch):
    assert not geostationary.change_wallpaper(str(tmp_path / "inexistente.jpg"))


def test_change_wallpaper_chama_api_win32(tmp_path, monkeypatch):
    image_path = tmp_path / "imagem.jpg"
    Image.new("RGB", (2, 2), "red").save(image_path)

    class FakeFunction:
        argtypes = None
        restype = None

        def __call__(self, action, param, path, flags):
            assert action == 0x0014
            assert param == 0
            assert path == str(image_path.resolve())
            assert flags == 0x0003
            return 1

    class FakeUser32:
        SystemParametersInfoW = FakeFunction()

    monkeypatch.setattr(
        geostationary.ctypes, "WinDLL",
        lambda *a, **k: FakeUser32(),
        raising=False,
    )
    assert geostationary.change_wallpaper(str(image_path))


def test_mudar_wallpaper_retorna_none_sem_imagens(monkeypatch):
    monkeypatch.setattr(geostationary, "flistapasta_Filter", lambda: [])
    assert geostationary.mudar_Wallpaper() is None


def test_mudar_wallpaper_aplica_imagem_valida_mais_recente(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    older = "20263581200_GOES19-ABI-FD-GEOCOLOR-5424x5424.jpg"
    newer = "20263581210_GOES19-ABI-FD-GEOCOLOR-5424x5424.jpg"
    for name in (older, newer):
        Image.new("RGB", (2, 2), "green").save(name, format="JPEG")

    applied = []
    monkeypatch.setattr(
        geostationary, "change_wallpaper",
        lambda path: applied.append(path) or True,
    )
    monkeypatch.setattr(geostationary, "fdatahora", lambda: "20263581210")

    assert geostationary.mudar_Wallpaper() == newer
    assert applied == [str((tmp_path / newer).resolve())]


def test_mudar_wallpaper_pula_imagem_corrompida_e_tenta_anterior(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    older = "20263581200_GOES19-ABI-FD-GEOCOLOR-5424x5424.jpg"
    newer = "20263581210_GOES19-ABI-FD-GEOCOLOR-5424x5424.jpg"
    Image.new("RGB", (2, 2), "green").save(older, format="JPEG")
    (tmp_path / newer).write_bytes(b"arquivo corrompido")

    applied = []
    monkeypatch.setattr(
        geostationary, "change_wallpaper",
        lambda path: applied.append(path) or True,
    )
    monkeypatch.setattr(geostationary, "fdatahora", lambda: "20263581210")

    assert geostationary.mudar_Wallpaper() == older
    assert applied == [str((tmp_path / older).resolve())]
