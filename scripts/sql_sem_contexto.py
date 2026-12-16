"""Conta linhas visíveis ao papel imob_app SEM contexto de empresa, em toda tabela que ele pode ler.

Esperado: "0 linhas" no total (exceto o catálogo global `modulo`, que é público por desenho).
Antes de contar, confere que existe dado (pelo superusuário); tabela vazia não prova nada.
"""
from __future__ import annotations

import sys
from pathlib import Path

import psycopg
from psycopg import sql

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modulos.nucleo.config import dsn  # noqa: E402

PUBLICAS = {"modulo"}


def main() -> int:
    with psycopg.connect(dsn("app")) as app, psycopg.connect(dsn("super")) as su:
        tabelas = [r[0] for r in app.execute(
            "select table_name from information_schema.table_privileges "
            "where table_schema='imob' and grantee='imob_app' and privilege_type='SELECT' order by 1")]
        total = 0
        vazias = []
        for t in tabelas:
            if t in PUBLICAS:
                continue
            n_real = su.execute(sql.SQL("select count(*) from imob.{}").format(sql.Identifier(t))).fetchone()[0]
            n_app = app.execute(sql.SQL("select count(*) from imob.{}").format(sql.Identifier(t))).fetchone()[0]
            if n_real == 0:
                vazias.append(t)
            if n_app:
                print(f"VAZOU {t}: {n_app} linhas sem contexto")
            total += n_app
        if vazias:
            print(f"aviso: sem dados para provar ({len(vazias)}): {', '.join(vazias)} — rode make semear-demo")
        print(f"{total} linhas")
        return 0 if total == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
