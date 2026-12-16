"""C1.02–C1.04: empresa A não lê nem escreve dado da empresa B; sem contexto, nada é lido.

Cobertura automática: a lista de tabelas vem do catálogo do banco. Tabela nova com empresa_id que não
estiver semeada em conftest.TABELAS_EMPRESA quebra `test_toda_tabela_esta_coberta`.
"""
from __future__ import annotations

import psycopg
import pytest
from psycopg import sql

from modulos.nucleo import db
from modulos.nucleo.config import dsn
from tests.conftest import TABELAS_EMPRESA


def tabelas_com_empresa() -> list[str]:
    with psycopg.connect(dsn("super")) as cx:
        return [r[0] for r in cx.execute(
            "select table_name from information_schema.columns "
            "where table_schema='imob' and column_name='empresa_id' order by 1")]


def test_toda_tabela_esta_coberta():
    faltam = set(tabelas_com_empresa()) - set(TABELAS_EMPRESA)
    assert not faltam, f"tabelas sem semente de teste de isolamento: {sorted(faltam)}"


def _ctx(cx, eid):
    cx.execute("select set_config('app.empresa_id', %s, true)", (str(eid),))


@pytest.mark.parametrize("tabela", TABELAS_EMPRESA)
def test_leitura_so_da_propria_empresa(tabela, duas_empresas, app_cx):
    a, b = duas_empresas
    q = sql.SQL("select empresa_id from imob.{}").format(sql.Identifier(tabela))
    with app_cx.transaction():
        _ctx(app_cx, a)
        donos = {r["empresa_id"] for r in app_cx.execute(q)}
    assert a in donos, f"{tabela}: empresa A não vê o próprio dado"
    assert donos == {a}, f"{tabela}: empresa A viu dado de outra empresa"


@pytest.mark.parametrize("tabela", TABELAS_EMPRESA)
def test_sem_contexto_nada(tabela, duas_empresas, app_cx):
    q = sql.SQL("select count(*) as n from imob.{}").format(sql.Identifier(tabela))
    assert app_cx.execute(q).fetchone()["n"] == 0
    app_cx.rollback()


@pytest.mark.parametrize("tabela", TABELAS_EMPRESA)
def test_nao_move_dado_para_outra_empresa(tabela, duas_empresas, app_cx):
    """Escrita: A tenta gravar linha com empresa_id de B → violação da política (ou sem permissão)."""
    a, b = duas_empresas
    q = sql.SQL("update imob.{} set empresa_id = %s where empresa_id = %s").format(sql.Identifier(tabela))
    with pytest.raises((psycopg.errors.InsufficientPrivilege, psycopg.errors.CheckViolation)):
        with app_cx.transaction():
            _ctx(app_cx, a)
            app_cx.execute(q, (b, a))


@pytest.mark.parametrize("tabela", TABELAS_EMPRESA)
def test_nao_altera_nem_apaga_dado_de_outra(tabela, duas_empresas, app_cx):
    a, b = duas_empresas
    upd = sql.SQL("update imob.{} set empresa_id = empresa_id where empresa_id = %s").format(sql.Identifier(tabela))
    dele = sql.SQL("delete from imob.{} where empresa_id = %s").format(sql.Identifier(tabela))
    for q in (upd, dele):
        try:
            with app_cx.transaction():
                _ctx(app_cx, a)
                cur = app_cx.execute(q, (b,))
                assert cur.rowcount == 0, f"{tabela}: A alterou {cur.rowcount} linhas de B"
                raise _Desfaz()
        except _Desfaz:
            pass
        except psycopg.errors.InsufficientPrivilege:
            pass  # tabela somente leitura para o app (ex.: auditoria)


class _Desfaz(Exception):
    pass


def test_empresa_so_ve_a_si(duas_empresas, app_cx):
    a, b = duas_empresas
    with app_cx.transaction():
        _ctx(app_cx, a)
        ids = {r["id"] for r in app_cx.execute("select id from imob.empresa")}
    assert ids == {a}


def test_conexao_reaproveitada_do_pool_nao_carrega_empresa(duas_empresas):
    """SET LOCAL morre com a transação: a mesma conexão, depois, não vê nada."""
    a, _ = duas_empresas
    p = db.pool("app")
    with p.connection() as cx:
        with cx.transaction():
            cx.execute("select set_config('app.empresa_id', %s, true)", (str(a),))
            assert cx.execute("select count(*) as n from imob.usuario").fetchone()["n"] >= 1
        assert cx.execute("select count(*) as n from imob.usuario").fetchone()["n"] == 0
    with db.sistema() as cx:
        assert cx.execute("select count(*) as n from imob.usuario").fetchone()["n"] == 0


def test_papel_app_nao_tem_bypass():
    with psycopg.connect(dsn("super")) as cx:
        r = cx.execute("select rolsuper, rolbypassrls from pg_roles where rolname='imob_app'").fetchone()
    assert r == (False, False)


def test_app_nao_le_operadores_nem_migracoes(app_cx):
    for t in ("operador", "schema_migracao", "vigia_batimento"):
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with app_cx.transaction():
                app_cx.execute(sql.SQL("select 1 from imob.{}").format(sql.Identifier(t)))


def test_auditoria_so_por_funcao(duas_empresas, app_cx):
    a, _ = duas_empresas
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        with app_cx.transaction():
            _ctx(app_cx, a)
            app_cx.execute("insert into imob.auditoria(empresa_id,seq,ator,acao,hash) values (%s,999,'x','x','x')", (a,))
    with app_cx.transaction():
        _ctx(app_cx, a)
        app_cx.execute("select imob.auditar(%s,'teste','acao','alvo')", (a,))
        seqs = [r["seq"] for r in app_cx.execute("select seq from imob.auditoria order by seq")]
    assert seqs == list(range(1, len(seqs) + 1)), "sequência da trilha com buraco"


def test_auditar_nao_escreve_em_outra_empresa(duas_empresas, app_cx):
    a, b = duas_empresas
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        with app_cx.transaction():
            _ctx(app_cx, a)
            app_cx.execute("select imob.auditar(%s,'intruso','acao','alvo')", (b,))
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        with app_cx.transaction():
            app_cx.execute("select imob.auditar(%s,'intruso','acao','alvo')", (b,))


def test_app_nao_executa_funcoes_do_painel_global(app_cx):
    for chamada in ("select * from imob.global_empresas()",
                    "select imob.global_ativar_empresa('x', gen_random_uuid(), false)",
                    "select * from imob.global_usuarios('x', gen_random_uuid())"):
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with app_cx.transaction():
                app_cx.execute(chamada)
