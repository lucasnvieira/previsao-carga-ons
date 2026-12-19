"""Testes de src/download.py com um urlopen falso (nenhum acesso à rede)."""
import pytest

import download

URL = "https://exemplo.invalid/dataset/CURVA_CARGA_2024.parquet"


class Resposta:
    def __init__(self, dados=b"", erro=None):
        self.dados, self.erro = dados, erro

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        if self.erro:
            raise self.erro
        return self.dados


@pytest.fixture
def raw(tmp_path, monkeypatch):
    pasta = tmp_path / "raw"
    monkeypatch.setattr(download, "RAW", pasta)
    return pasta


def servidor(monkeypatch, *respostas):
    fila = list(respostas)
    chamadas = []

    def urlopen(url, timeout):
        chamadas.append(url)
        return fila.pop(0)

    monkeypatch.setattr(download.urllib.request, "urlopen", urlopen)
    return chamadas


def test_salva_e_depois_usa_o_cache(raw, monkeypatch):
    chamadas = servidor(monkeypatch, Resposta(b"abc"))
    download.fetch(URL)
    download.fetch(URL)
    assert (raw / "CURVA_CARGA_2024.parquet").read_bytes() == b"abc"
    assert len(chamadas) == 1


def test_forcado_baixa_de_novo(raw, monkeypatch):
    chamadas = servidor(monkeypatch, Resposta(b"v1"), Resposta(b"v2"))
    download.fetch(URL)
    download.fetch(URL, force=True)
    assert (raw / "CURVA_CARGA_2024.parquet").read_bytes() == b"v2"
    assert len(chamadas) == 2


def test_download_interrompido_nao_vira_cache(raw, monkeypatch):
    chamadas = servidor(monkeypatch, Resposta(erro=ConnectionResetError("caiu")), Resposta(b"completo"))
    with pytest.raises(ConnectionResetError):
        download.fetch(URL)
    assert list(raw.iterdir()) == []  # nem o arquivo final nem sobras
    download.fetch(URL)  # a execução seguinte baixa de novo, sem usar um arquivo vazio como cache
    assert (raw / "CURVA_CARGA_2024.parquet").read_bytes() == b"completo"
    assert len(chamadas) == 2


def test_download_forcado_que_falha_mantem_o_arquivo_anterior(raw, monkeypatch):
    raw.mkdir()
    (raw / "CURVA_CARGA_2024.parquet").write_bytes(b"anterior")
    servidor(monkeypatch, Resposta(erro=TimeoutError("lento")))
    with pytest.raises(TimeoutError):
        download.fetch(URL, force=True)
    assert (raw / "CURVA_CARGA_2024.parquet").read_bytes() == b"anterior"
