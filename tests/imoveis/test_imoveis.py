"""T2.01: C4.01 (indisponível nunca volta na busca) e C4.04 (histórico de preço/status com autor e data)."""
from __future__ import annotations

import uuid
from decimal import Decimal

import pytest
from pydantic import ValidationError

from modulos.imoveis import servicos as im
from modulos.nucleo import db
from tests.conftest import apagar_empresa, super_cx


@pytest.fixture
def empresa():
    with super_cx() as cx:
        eid = cx.execute("insert into imob.empresa(slug,nome) values (%s,'Imóveis') returning id",
                         (f"ti-{uuid.uuid4().hex[:8]}",)).fetchone()["id"]
    yield eid
    with super_cx() as cx:
        apagar_empresa(cx, eid)


def novo(cx, eid, codigo, **kw):
    base = dict(codigo=codigo, finalidade="venda", tipo="apartamento", titulo=f"Apto {codigo}",
                cidade="Curitiba", bairro="Água Verde", preco_venda=Decimal("500000"), quartos=2, vagas=1)
    base.update(kw)
    return im.criar(cx, eid, im.Imovel(**base))


def test_indisponivel_nunca_volta_na_busca(empresa):
    with db.empresa(empresa) as cx:
        ids = {s: novo(cx, empresa, f"C-{s}", status=s) for s in im.STATUS}
        achados = {x["id"] for x in im.buscar(cx, finalidade="venda", limite=100)}
        assert achados == {ids["disponivel"]}
        assert im.obter(cx, ids["vendido"], so_disponivel=True) is None
        assert im.obter(cx, ids["disponivel"], so_disponivel=True)["codigo"] == "C-disponivel"
        # painel de gestão pode ver todos, mas só pedindo explicitamente
        assert len(im.buscar(cx, incluir_indisponiveis=True, limite=100)) == len(im.STATUS)


def test_ficar_indisponivel_tira_da_busca_na_hora(empresa):
    with db.empresa(empresa) as cx:
        iid = novo(cx, empresa, "X1")
        assert [x["id"] for x in im.buscar(cx)] == [iid]
        im.alterar(cx, iid, {"status": "reservado"}, "usuario:gestor")
        assert im.buscar(cx) == []


def test_historico_de_preco_e_status_com_autor(empresa):
    with db.empresa(empresa) as cx:
        iid = novo(cx, empresa, "H1")
    with db.empresa(empresa) as cx:
        im.alterar(cx, iid, {"preco_venda": Decimal("480000")}, "usuario:ana")
    with db.empresa(empresa) as cx:
        im.alterar(cx, iid, {"status": "vendido", "titulo": "novo título"}, "usuario:bia")
        h = im.historico(cx, iid)
    assert [(x["campo"], x["de"], x["para"], x["autor"]) for x in h] == [
        ("preco_venda", "500000.00", "480000.00", "usuario:ana"),
        ("status", "disponivel", "vendido", "usuario:bia"),
    ]
    assert all(x["em"] for x in h)


def test_alteracao_sem_mudanca_nao_gera_historico(empresa):
    with db.empresa(empresa) as cx:
        iid = novo(cx, empresa, "H2")
        im.alterar(cx, iid, {"preco_venda": Decimal("500000")}, "u")
        assert im.historico(cx, iid) == []


def test_filtros_e_bairro_sem_acento(empresa):
    with db.empresa(empresa) as cx:
        a = novo(cx, empresa, "F1", quartos=3, preco_venda=Decimal("700000"))
        b = novo(cx, empresa, "F2", quartos=1, preco_venda=Decimal("300000"), bairro="Batel")
        c = novo(cx, empresa, "F3", finalidade="locacao", preco_venda=None, preco_aluguel=Decimal("2500"))
        assert [x["id"] for x in im.buscar(cx, finalidade="venda", bairros=["agua verde"])] == [a]
        assert [x["id"] for x in im.buscar(cx, finalidade="venda", preco_max=Decimal("400000"))] == [b]
        assert [x["id"] for x in im.buscar(cx, finalidade="venda", quartos_min=2)] == [a]
        assert [x["id"] for x in im.buscar(cx, finalidade="locacao")] == [c]


def test_validacao_de_preco_por_finalidade():
    with pytest.raises(ValidationError):
        im.Imovel(codigo="v", finalidade="locacao", tipo="casa", titulo="Casa", cidade="X", bairro="Y")
    with pytest.raises(ValidationError):
        im.Imovel(codigo="v", finalidade="venda", tipo="casa", titulo="Casa", cidade="X", bairro="Y",
                  preco_venda=Decimal("-1"))


def test_api_cria_e_busca_com_modulo_e_papel(cliente, empresa_papeis):
    from tests.nucleo.conftest import h, token
    g = token(cliente, empresa_papeis["emails"]["gestor"])
    c = token(cliente, empresa_papeis["emails"]["corretor"])
    cliente.cookies.clear()
    corpo = {"codigo": f"API-{uuid.uuid4().hex[:5]}", "finalidade": "venda", "tipo": "casa", "titulo": "Casa API",
             "cidade": "Curitiba", "bairro": "Batel", "preco_venda": 900000, "fotos": ["https://x/a.jpg"]}
    r = cliente.post("/imoveis", json=corpo, headers=h(g))
    assert r.status_code == 201, r.text
    assert cliente.post("/imoveis", json=corpo, headers=h(g)).status_code == 409
    assert cliente.post("/imoveis", json=corpo, headers=h(c)).status_code == 403
    iid = r.json()["id"]
    det = cliente.get(f"/imoveis/{iid}", headers=h(c)).json()
    assert det["fotos"] == ["https://x/a.jpg"] and "busca" not in det
    assert cliente.patch(f"/imoveis/{iid}", json={"status": "vendido"}, headers=h(g)).status_code == 200
    assert iid not in [x["id"] for x in cliente.get("/imoveis", headers=h(c)).json()]
    hist = cliente.get(f"/imoveis/{iid}/historico", headers=h(c)).json()
    assert hist[0]["autor"].startswith("usuario:")
