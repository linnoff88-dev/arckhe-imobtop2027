"""Empresa de teste com um usuário por papel, e um operador global. Tudo apagado no fim."""
from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

from apps.api.main import app
from modulos.nucleo.auth import hash_senha
from tests.conftest import apagar_empresa, super_cx

SENHA = "senha-de-teste-123"
PAPEIS = ("dono", "gestor", "corretor", "leitura")


@pytest.fixture(scope="session")
def cliente():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def empresa_papeis():
    suf = uuid.uuid4().hex[:8]
    h = hash_senha(SENHA)
    emails = {}
    with super_cx() as cx:
        eid = cx.execute("insert into imob.empresa(slug,nome) values (%s,%s) returning id",
                         (f"tp-{suf}", "Empresa Papéis")).fetchone()["id"]
        cx.execute("insert into imob.empresa_modulo(empresa_id,modulo_id) select %s, id from imob.modulo", (eid,))
        for p in PAPEIS:
            emails[p] = f"{p}-{suf}@teste.local"
            cx.execute("insert into imob.usuario(empresa_id,email,nome,senha_hash,papel) values (%s,%s,%s,%s,%s)",
                       (eid, emails[p], p.title(), h, p))
        op_email = f"op-{suf}@teste.local"
        cx.execute("select imob.global_criar_operador(%s,'Operador',%s)", (op_email, h))
    yield {"id": eid, "emails": emails, "operador": op_email}
    with super_cx() as cx:
        apagar_empresa(cx, eid)
        cx.execute("delete from imob.operador where email = %s", (op_email,))


def token(cliente, email: str, rota: str = "/auth/entrar") -> str:
    r = cliente.post(rota, json={"email": email, "senha": SENHA})
    assert r.status_code == 200, r.text
    return r.json()["token"]


def h(tok: str) -> dict:
    return {"Authorization": f"Bearer {tok}"}
