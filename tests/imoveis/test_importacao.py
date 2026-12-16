"""T2.02: C4.02 (reimportar não duplica), C4.03 (linha inválida rejeitada com motivo), C4.05 (sumiu do XML → inativo)."""
from __future__ import annotations

from pathlib import Path

import pytest

from modulos.imoveis import importacao as imp
from modulos.imoveis import servicos as im
from modulos.nucleo import db
from tests.conftest import super_cx
from tests.imoveis.test_imoveis import empresa  # noqa: F401 (fixture)

DADOS = Path(__file__).parent / "dados"


def _importar(eid, nome, conteudo=None):
    with db.empresa(eid) as cx:
        return imp.importar(cx, eid, nome, conteudo if conteudo is not None else (DADOS / nome).read_bytes(), "usuario:t")


def test_planilha_relatorio_e_reimportacao(empresa):  # noqa: F811
    r = _importar(empresa, "planilha.csv")
    assert (r["novos"], r["rejeitados"], r["duplicados"]) == (3, 2, 1)
    motivos = {x["codigo"]: x["motivo"] for x in r["relatorio"] if x["resultado"] == "rejeitado"}
    assert "tipo" in motivos["P3"] and "preco_venda" in motivos["P4"]
    r2 = _importar(empresa, "planilha.csv")
    assert (r2["novos"], r2["atualizados"], r2["sem_mudanca"]) == (0, 0, 3)
    with db.empresa(empresa) as cx:
        p1 = im.buscar(cx, texto="sacada") + im.buscar(cx, bairros=["batel"])
        assert p1[0]["preco_venda"] == 650000 and p1[0]["foto"] == "https://f/p1a.jpg"
        assert cx.execute("select count(*) as n from imob.imovel").fetchone()["n"] == 3


def test_xml_vrsync_e_sincronia(empresa):  # noqa: F811
    r = _importar(empresa, "feed.xml")
    assert (r["novos"], r["rejeitados"]) == (2, 1)
    with db.empresa(empresa) as cx:
        x1 = cx.execute("select * from imob.imovel where codigo='X1'").fetchone()
    assert (x1["tipo"], x1["quartos"], x1["vagas"], x1["condominio"], x1["origem"]) == ("apartamento", 3, 2, 650, "xml")
    # novo feed: X1 mudou de preço, X2 sumiu
    feed = (DADOS / "feed.xml").read_text().replace("720000", "699000")
    ini, fim = feed.index("<Listing>\n      <ListingID>X2"), feed.index("</Listing>", feed.index("<ListingID>X2")) + 10
    r2 = _importar(empresa, "feed.xml", (feed[:ini] + feed[fim:]).encode())
    assert (r2["novos"], r2["atualizados"], r2["indisponibilizados"]) == (0, 1, 1)
    with db.empresa(empresa) as cx:
        x2 = cx.execute("select status from imob.imovel where codigo='X2'").fetchone()
        assert x2 == {"status": "inativo"}, "sumiu do XML e foi apagado ou continuou disponível"
        assert [x["codigo"] for x in im.buscar(cx, incluir_indisponiveis=False)] == ["X1"]
        hist = cx.execute("""select h.campo, h.para, h.autor from imob.imovel_historico h join imob.imovel i on i.id=h.imovel_id
                             order by h.id""").fetchall()
    autor = f"importacao:{r2['importacao_id']}"
    assert {"campo": "preco_venda", "para": "699000.00", "autor": autor} in hist
    assert {"campo": "status", "para": "inativo", "autor": autor} in hist


def test_xml_hostil_recusado(empresa):  # noqa: F811
    bomba = b'<?xml version="1.0"?><!DOCTYPE l [<!ENTITY a "aaaa">]><ListingDataFeed>&a;</ListingDataFeed>'
    with pytest.raises(ValueError):
        _importar(empresa, "x.xml", bomba)
    with pytest.raises(ValueError):
        _importar(empresa, "x.xml", b"isto nao e xml")


def test_planilha_nao_inativa_o_resto(empresa):  # noqa: F811
    """Planilha é carga parcial: o que não veio NÃO é inativado (só o XML é catálogo completo)."""
    _importar(empresa, "planilha.csv")
    _importar(empresa, "x.csv", "codigo;finalidade;tipo;titulo;cidade;bairro;preco_venda\nZ9;venda;casa;Casa Z;Curitiba;Centro;1\n".encode())
    with super_cx() as cx:
        n = cx.execute("select count(*) as n from imob.imovel where empresa_id=%s and status='disponivel'", (empresa,)).fetchone()["n"]
    assert n == 4
