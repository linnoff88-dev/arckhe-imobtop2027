"""Acesso ao Postgres com contexto de empresa obrigatório.

Regra: todo acesso a dado de negócio passa por `empresa(empresa_id)`, que abre uma transação e faz
`set_config('app.empresa_id', ..., true)` (= SET LOCAL). Ao fim da transação o contexto some, então
uma conexão devolvida ao pool nunca carrega a empresa anterior.
`sistema()` abre transação SEM contexto: só enxerga o que as funções security definer devolvem.
"""
from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from .config import dsn

_pools: dict[str, ConnectionPool] = {}


def pool(papel: str = "app") -> ConnectionPool:
    if papel not in _pools:
        _pools[papel] = ConnectionPool(dsn(papel), min_size=1, max_size=10, open=True,
                                       kwargs={"row_factory": dict_row})
    return _pools[papel]


def fechar_pools() -> None:
    for p in _pools.values():
        p.close()
    _pools.clear()


@contextmanager
def empresa(empresa_id: UUID | str, papel: str = "app") -> Iterator[psycopg.Connection]:
    if not empresa_id:
        raise ValueError("empresa_id obrigatório")
    with pool(papel).connection() as cx:
        with cx.transaction():
            cx.execute("select set_config('app.empresa_id', %s, true)", (str(empresa_id),))
            yield cx


@contextmanager
def sistema(papel: str = "app") -> Iterator[psycopg.Connection]:
    with pool(papel).connection() as cx:
        with cx.transaction():
            yield cx
