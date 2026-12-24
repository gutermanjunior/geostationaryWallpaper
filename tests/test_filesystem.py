from __future__ import annotations

import geostationary


def test_flistapasta_lista_arquivos_ordenados_e_ignora_diretorios(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "b.jpg").write_bytes(b"")
    (tmp_path / "a.jpg").write_bytes(b"")
    (tmp_path / "diretorio").mkdir()
    assert geostationary.flistapasta() == ["a.jpg", "b.jpg"]


def test_flistapasta_exclui_proprio_script_por_nome(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "geostationary.py").write_text("# teste", encoding="utf-8")
    (tmp_path / "imagem.jpg").write_bytes(b"")
    assert geostationary.flistapasta() == ["imagem.jpg"]


def test_fexiste_retorna_true_quando_encontra_arquivo(monkeypatch):
    monkeypatch.setattr(geostationary, "flistapasta", lambda: ["imagem.jpg"])
    assert geostationary.fexiste("imagem.jpg") is True


def test_fexiste_retorna_false_quando_nao_encontra_arquivo(monkeypatch):
    monkeypatch.setattr(geostationary, "flistapasta", lambda: [])
    assert geostationary.fexiste("imagem.jpg") is False
