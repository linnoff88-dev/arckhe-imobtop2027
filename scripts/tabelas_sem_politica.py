"""Lista tabelas do esquema imob que violam a regra de isolamento. Saída vazia = tudo certo.

Regra: toda tabela tem RLS ligado E forçado, e pelo menos uma política; tabela de negócio tem empresa_id.
Exceções declaradas aqui, com motivo (adicionar exceção exige revisão).
"""
from __future__ import annotations

import sys
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modulos.nucleo.config import dsn  # noqa: E402

FORA = {"schema_migracao": "controle de migrações; app sem acesso (permissoes.sql)"}
SEM_EMPRESA_ID = {
    "empresa": "a própria tabela de empresas; política por id",
    "modulo": "catálogo global somente leitura",
    "operador": "operadores da plataforma; sem política = invisível ao app",
    "vigia_batimento": "batimento global do vigia; só por funções",
}
SEM_POLITICA = {"operador", "vigia_batimento"}


def problemas() -> list[str]:
    q = """
    select c.relname, c.relrowsecurity, c.relforcerowsecurity,
           (select count(*) from pg_policies p where p.schemaname='imob' and p.tablename=c.relname) as pols,
           exists(select 1 from information_schema.columns k
                   where k.table_schema='imob' and k.table_name=c.relname and k.column_name='empresa_id') as tem_emp
      from pg_class c join pg_namespace n on n.oid=c.relnamespace
     where n.nspname='imob' and c.relkind in ('r','p') order by 1"""
    saida = []
    with psycopg.connect(dsn("super")) as cx:
        for nome, rls, forc, pols, tem_emp in cx.execute(q):
            if nome in FORA:
                continue
            if not rls:
                saida.append(f"{nome}: RLS desligado")
            if not forc:
                saida.append(f"{nome}: RLS não forçado")
            if pols == 0 and nome not in SEM_POLITICA:
                saida.append(f"{nome}: sem política")
            if not tem_emp and nome not in SEM_EMPRESA_ID:
                saida.append(f"{nome}: sem coluna empresa_id")
    return saida


if __name__ == "__main__":
    p = problemas()
    print("\n".join(p))
    raise SystemExit(1 if p else 0)
