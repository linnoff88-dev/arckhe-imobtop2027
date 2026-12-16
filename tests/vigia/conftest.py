from __future__ import annotations

import uuid

import pytest

from modulos.nucleo import db
from tests.conftest import apagar_empresa, super_cx


@pytest.fixture
def empresa():
    with super_cx() as cx:
        eid = cx.execute("insert into imob.empresa(slug,nome) values (%s,'Vigia') returning id",
                         (f"tv-{uuid.uuid4().hex[:8]}",)).fetchone()["id"]
    yield eid
    db.fechar_pools()
    with super_cx() as cx:
        apagar_empresa(cx, eid)


def tarefa(tid: int) -> dict:
    with super_cx() as cx:
        return cx.execute("select * from imob.tarefa where id=%s", (tid,)).fetchone()


def liberar_agora(tid: int, tempo_limite_s: int | None = None) -> None:
    """Pula a espera de retentativa (teste não dorme o backoff)."""
    with super_cx() as cx:
        cx.execute("update imob.tarefa set proxima_em = now(), tempo_limite_s = coalesce(%s, tempo_limite_s) where id=%s",
                   (tempo_limite_s, tid))
