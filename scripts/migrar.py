"""Aplica migrações SQL numeradas (migracoes/NNNN_*.sql) e reaplica permissoes.sql.

Roda como superusuário só para: criar papéis, o esquema e transferir dono de funções.
Cada migração roda numa transação com `SET ROLE imob_dono`.
Uso: python scripts/migrar.py [--status]
"""
from __future__ import annotations

import sys
from pathlib import Path

import psycopg
from psycopg import sql

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modulos.nucleo.config import RAIZ, dsn, env  # noqa: E402
from modulos.nucleo.modulos import sincronizar_catalogo  # noqa: E402

PAPEIS = {
    # papel: (login, bypassrls, variável de senha)
    "imob_dono": (True, False, "PG_DONO_SENHA"),
    "imob_app": (True, False, "PG_APP_SENHA"),
    "imob_global": (True, False, "PG_GLOBAL_SENHA"),
    "imob_auditor": (True, False, "PG_AUDITOR_SENHA"),
    "imob_sistema": (False, True, None),
}


def garantir_papeis(cx: psycopg.Connection) -> None:
    for papel, (login, bypass, var) in PAPEIS.items():
        existe = cx.execute("select 1 from pg_roles where rolname = %s", (papel,)).fetchone()
        acao = "alter" if existe else "create"
        opcoes = sql.SQL(" ").join([
            sql.SQL("login") if login else sql.SQL("nologin"),
            sql.SQL("bypassrls") if bypass else sql.SQL("nobypassrls"),
            sql.SQL("nosuperuser nocreaterole nocreatedb"),
        ])
        cmd = sql.SQL("{} role {} with {}").format(sql.SQL(acao), sql.Identifier(papel), opcoes)
        if var:
            cmd = cmd + sql.SQL(" password {}").format(sql.Literal(env(var)))
        cx.execute(cmd)
    cx.execute("create schema if not exists imob authorization imob_dono")
    cx.execute("grant usage on schema imob to imob_sistema")
    cx.execute("create extension if not exists pgcrypto with schema imob")
    cx.execute("create extension if not exists btree_gist with schema imob")
    cx.execute("create extension if not exists unaccent with schema imob")
    cx.execute("""create table if not exists imob.schema_migracao(
        nome text primary key, aplicada_em timestamptz not null default now())""")
    cx.execute("alter table imob.schema_migracao owner to imob_dono")
    cx.execute("revoke all on imob.schema_migracao from public")


def pendentes(cx: psycopg.Connection) -> list[Path]:
    feitas = {r[0] for r in cx.execute("select nome from imob.schema_migracao")}
    return [p for p in sorted((RAIZ / "migracoes").glob("[0-9][0-9][0-9][0-9]_*.sql")) if p.name not in feitas]


def garantir_banco() -> None:
    """Cria o banco PG_BANCO se não existir (o de testes, imobtop_teste, nasce assim)."""
    banco = env("PG_BANCO")
    with psycopg.connect(dsn("super").replace(f"dbname={banco}", "dbname=postgres"), autocommit=True) as cx:
        if not cx.execute("select 1 from pg_database where datname=%s", (banco,)).fetchone():
            cx.execute(sql.SQL("create database {}").format(sql.Identifier(banco)))
            print(f"banco criado: {banco}")


def main() -> int:
    so_status = "--status" in sys.argv
    garantir_banco()
    with psycopg.connect(dsn("super"), autocommit=True) as cx:
        garantir_papeis(cx)
        faltam = pendentes(cx)
        if so_status:
            print(f"{len(faltam)} migrações pendentes")
            return 0
        for arq in faltam:
            with cx.transaction():
                cx.execute("set role imob_dono; set search_path = imob")
                cx.execute(arq.read_text(encoding="utf-8"))
                cx.execute("reset role")
                cx.execute("insert into imob.schema_migracao(nome) values (%s)", (arq.name,))
            print(f"aplicada: {arq.name}")
        cx.execute((RAIZ / "migracoes" / "permissoes.sql").read_text(encoding="utf-8"))
        print(f"catálogo: {sincronizar_catalogo(cx)} módulos")
        print(f"{len(pendentes(cx))} migrações pendentes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
