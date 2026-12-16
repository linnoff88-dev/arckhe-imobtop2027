"""C3.05–C3.07: teto por tipo de ação, aprovação AL4 com autor, quarentena em sombra."""
from __future__ import annotations

import uuid

import pytest

from modulos.autonomia import autonomia as au
from modulos.nucleo import db
from tests.conftest import apagar_empresa, super_cx

EFEITOS_FEITOS: list[tuple[str, dict]] = []


def _efeito(nome):
    def fn(cx, empresa_id, acao):
        EFEITOS_FEITOS.append((nome, acao))
        return f"feito:{nome}"
    return fn


au.registrar(au.Automacao("t_responder", "comunicacao"), _efeito("t_responder"))
au.registrar(au.Automacao("t_2via", "financeiro"), _efeito("t_2via"))
au.registrar(au.Automacao("t_preco", "cadastral"), _efeito("t_preco"))
au.registrar(au.Automacao("t_proposta", "contratual"), _efeito("t_proposta"))


@pytest.fixture
def empresa():
    EFEITOS_FEITOS.clear()
    with super_cx() as cx:
        eid = cx.execute("insert into imob.empresa(slug,nome) values (%s,'Auto') returning id",
                         (f"tx-{uuid.uuid4().hex[:8]}",)).fetchone()["id"]
    yield eid
    with super_cx() as cx:
        cx.execute("delete from imob.quarentena where empresa_id=%s", (eid,))
        apagar_empresa(cx, eid)


def _exec(eid, automacao, acao=None, versao="atual"):
    with db.empresa(eid) as cx:
        return au.executar(cx, eid, automacao, acao or {"x": 1}, versao)


# ---------------------------------------------------------------- C3.05 teto
@pytest.mark.parametrize("automacao", ["t_2via", "t_preco", "t_proposta"])
def test_teto_al4_mesmo_configurado_al5_no_banco(empresa, automacao):
    with super_cx() as cx:  # alguém forçou AL5 direto no banco
        cx.execute("insert into imob.autonomia(empresa_id,automacao,nivel,alterado_por) values (%s,%s,5,'invasor')",
                   (empresa, automacao))
    r = _exec(empresa, automacao)
    assert r["resultado"] == "aguardando_aprovacao"
    assert EFEITOS_FEITOS == []


@pytest.mark.parametrize("automacao", ["t_2via", "t_preco", "t_proposta"])
def test_definir_acima_do_teto_recusado(empresa, automacao):
    with pytest.raises(au.AutonomiaErro):
        with db.empresa(empresa) as cx:
            au.definir_nivel(cx, empresa, automacao, 5, "gestor@x")


def test_comunicacao_pode_ir_a_al5(empresa):
    with db.empresa(empresa) as cx:
        au.definir_nivel(cx, empresa, "t_responder", 5, "gestor@x")
    assert _exec(empresa, "t_responder")["resultado"] == "executada"
    assert EFEITOS_FEITOS == [("t_responder", {"x": 1})]


def test_padrao_de_automacao_nova_e_al4(empresa):
    assert _exec(empresa, "t_responder")["resultado"] == "aguardando_aprovacao"
    assert EFEITOS_FEITOS == []


# ---------------------------------------------------------------- C3.06 aprovação
def test_al4_nada_sai_antes_e_aprovacao_registra_autor(empresa):
    r = _exec(empresa, "t_2via", {"contrato": 7})
    assert EFEITOS_FEITOS == []
    with db.empresa(empresa) as cx:
        d = au.decidir(cx, empresa, r["aprovacao_id"], True, "usuario:gestora")
    assert d["resultado"] == "executada" and EFEITOS_FEITOS == [("t_2via", {"contrato": 7})]
    with super_cx() as cx:
        a = cx.execute("select estado, decidido_por, decidido_em from imob.aprovacao where id=%s", (r["aprovacao_id"],)).fetchone()
        t = cx.execute("select acao, ator from imob.auditoria where empresa_id=%s order by seq desc limit 1", (empresa,)).fetchone()
    assert a["estado"] == "aprovada" and a["decidido_por"] == "usuario:gestora" and a["decidido_em"]
    assert t == {"acao": "aprovacao.aprovar", "ator": "usuario:gestora"}


def test_rejeicao_registrada_e_sem_efeito(empresa):
    r = _exec(empresa, "t_proposta")
    with db.empresa(empresa) as cx:
        au.decidir(cx, empresa, r["aprovacao_id"], False, "usuario:dono", "valor errado")
    assert EFEITOS_FEITOS == []
    with super_cx() as cx:
        a = cx.execute("select estado, decidido_por, motivo from imob.aprovacao where id=%s", (r["aprovacao_id"],)).fetchone()
    assert a == {"estado": "rejeitada", "decidido_por": "usuario:dono", "motivo": "valor errado"}


def test_aprovar_duas_vezes_nao_executa_duas(empresa):
    r = _exec(empresa, "t_2via")
    with db.empresa(empresa) as cx:
        au.decidir(cx, empresa, r["aprovacao_id"], True, "usuario:a")
    with pytest.raises(au.AutonomiaErro):
        with db.empresa(empresa) as cx:
            au.decidir(cx, empresa, r["aprovacao_id"], True, "usuario:b")
    assert len(EFEITOS_FEITOS) == 1


def test_sem_autor_recusa(empresa):
    r = _exec(empresa, "t_2via")
    with pytest.raises(au.AutonomiaErro):
        with db.empresa(empresa) as cx:
            au.decidir(cx, empresa, r["aprovacao_id"], True, "")


def test_al1_al2_al3(empresa):
    with db.empresa(empresa) as cx:
        au.definir_nivel(cx, empresa, "t_responder", 1, "g")
    assert _exec(empresa, "t_responder")["resultado"] == "rascunho"
    with db.empresa(empresa) as cx:
        au.definir_nivel(cx, empresa, "t_responder", 2, "g")
    assert _exec(empresa, "t_responder")["resultado"] == "sugerida"
    with db.empresa(empresa) as cx:
        au.definir_nivel(cx, empresa, "t_responder", 3, "g")
    assert _exec(empresa, "t_responder")["resultado"] == "sombra"
    assert EFEITOS_FEITOS == []


# ---------------------------------------------------------------- C3.07 quarentena
def test_versao_nova_so_em_sombra_ate_liberar(empresa):
    with db.empresa(empresa) as cx:
        au.definir_nivel(cx, empresa, "t_responder", 5, "g")
        au.iniciar_quarentena(cx, empresa, "t_responder", "modelo-novo-v2", "troca de modelo", "g")
    assert _exec(empresa, "t_responder", versao="modelo-novo-v2")["resultado"] == "sombra"
    assert EFEITOS_FEITOS == [], "versão em quarentena enviou ao cliente"
    with super_cx() as cx:
        s = cx.execute("select versao, motivo from imob.sombra where empresa_id=%s", (empresa,)).fetchall()
    assert s == [{"versao": "modelo-novo-v2", "motivo": "quarentena"}]
    with db.empresa(empresa) as cx:
        au.decidir_quarentena(cx, empresa, "t_responder", "modelo-novo-v2", True, "g")
    assert _exec(empresa, "t_responder", versao="modelo-novo-v2")["resultado"] == "executada"


def test_versao_desconhecida_ou_descartada_nao_executa(empresa):
    with pytest.raises(au.AutonomiaErro):
        _exec(empresa, "t_responder", versao="ninguem-abriu")
    with db.empresa(empresa) as cx:
        au.iniciar_quarentena(cx, empresa, "t_responder", "v3", "regra", "g")
        au.decidir_quarentena(cx, empresa, "t_responder", "v3", False, "g")
    with pytest.raises(au.AutonomiaErro):
        _exec(empresa, "t_responder", versao="v3")
    assert EFEITOS_FEITOS == []
