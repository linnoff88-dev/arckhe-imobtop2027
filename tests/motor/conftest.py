from __future__ import annotations

import uuid

import pytest

from modulos.motor import motor
from modulos.nucleo import db
from tests.conftest import apagar_empresa, super_cx


@pytest.fixture
def empresa():
    with super_cx() as cx:
        eid = cx.execute("insert into imob.empresa(slug,nome) values (%s,'Motor') returning id",
                         (f"tm-{uuid.uuid4().hex[:8]}",)).fetchone()["id"]
        cx.execute("insert into imob.orcamento(empresa_id,agente,limite_dia_centavos,limite_mes_centavos) values (%s,'*',1000,10000)", (eid,))
    yield eid
    with super_cx() as cx:
        apagar_empresa(cx, eid)


@pytest.fixture(autouse=True)
def _restaura_registro():
    prov, perf = dict(motor.PROVEDORES), dict(motor.PERFIS)
    yield
    motor.PROVEDORES.clear(); motor.PROVEDORES.update(prov)
    motor.PERFIS.clear(); motor.PERFIS.update(perf)


def chamar(empresa, **kw):
    with db.empresa(empresa) as cx:
        return motor.chamar(cx, empresa, kw.pop("agente", "atendimento"), "instruções de teste",
                            [{"papel": "cliente", "conteudo": "quero um apartamento"}], **kw)
