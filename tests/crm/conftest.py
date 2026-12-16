"""Empresa com 3 corretores (disponíveis todos os dias, 8h–20h) e 3 imóveis."""
from __future__ import annotations

import uuid

import pytest

from modulos.nucleo import db
from tests.conftest import apagar_empresa, super_cx


@pytest.fixture
def emp():
    with super_cx() as cx:
        eid = cx.execute("insert into imob.empresa(slug,nome) values (%s,'CRM') returning id",
                         (f"tc-{uuid.uuid4().hex[:8]}",)).fetchone()["id"]
    with db.empresa(eid) as cx:
        cor = []
        for i, nome in enumerate(("Ana", "Bruno", "Carla")):
            c = cx.execute("insert into imob.corretor(empresa_id,nome,telefone,criado_em) values (%s,%s,%s, now() + make_interval(secs => %s)) returning id",
                           (eid, nome, f"55419990000{i}", i)).fetchone()["id"]
            for d in range(7):
                cx.execute("insert into imob.disponibilidade(empresa_id,corretor_id,dia_semana,inicio,fim) values (%s,%s,%s,'08:00','20:00')",
                           (eid, c, d))
            cor.append(c)
        ims = [cx.execute("""insert into imob.imovel(empresa_id,codigo,finalidade,tipo,titulo,cidade,bairro,preco_venda,quartos)
                             values (%s,%s,'venda','apartamento',%s,'Curitiba','Batel',500000,2) returning id""",
                          (eid, f"I{i}", f"Apto {i}")).fetchone()["id"] for i in range(3)]
    yield {"id": eid, "corretores": cor, "imoveis": ims}
    with super_cx() as cx:
        apagar_empresa(cx, eid)
