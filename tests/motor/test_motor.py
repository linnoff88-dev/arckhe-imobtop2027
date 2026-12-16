"""C3.02–C3.04: orçamento, registro de uso, alternativa só declarada, assinatura proibida."""
from __future__ import annotations

from decimal import Decimal

import pytest

from modulos.motor import motor
from modulos.motor.motor import (Indisponivel, MotorFalso, OrcamentoEstourado, Perfil, ProvedorProibido,
                                 registrar_perfil, registrar_provedor)
from tests.conftest import super_cx
from tests.motor.conftest import chamar


def _usos(eid):
    with super_cx() as cx:
        return cx.execute("select * from imob.uso_modelo where empresa_id=%s order by id", (eid,)).fetchall()


# ---------------------------------------------------------------- C3.03 uso
def test_cada_chamada_grava_uso(empresa):
    r, p = chamar(empresa)
    u = _usos(empresa)
    assert len(u) == 1
    x = u[0]
    assert (x["agente"], x["perfil"], x["provedor"], x["modelo"]) == ("atendimento", "falso", "falso", "falso-1")
    assert x["tokens_entrada"] == r.tokens_entrada > 0 and x["tokens_saida"] == r.tokens_saida > 0
    esperado = (Decimal(r.tokens_entrada) * 100 + Decimal(r.tokens_saida) * 400) / Decimal(1_000_000)
    assert x["custo_centavos"] == esperado.quantize(Decimal("0.0001"))
    assert x["config_hash"] == p.hash()


# ---------------------------------------------------------------- C3.02 orçamento
def test_orcamento_estourado_bloqueia_e_alerta(empresa):
    with super_cx() as cx:
        cx.execute("""insert into imob.uso_modelo(empresa_id,agente,perfil,provedor,modelo,config_hash,tokens_entrada,
                      tokens_saida,custo_centavos) values (%s,'atendimento','falso','falso','falso-1','h',0,0,1000)""", (empresa,))
    falso = motor.PROVEDORES["falso"]
    n_antes = len(falso.chamadas)
    with pytest.raises(OrcamentoEstourado):
        chamar(empresa)
    assert len(falso.chamadas) == n_antes, "chamou o provedor mesmo com orçamento estourado"
    with super_cx() as cx:
        a = cx.execute("select * from imob.alerta where empresa_id=%s and origem='motor'", (empresa,)).fetchall()
    assert len(a) == 1


def test_orcamento_por_agente(empresa):
    with super_cx() as cx:
        cx.execute("insert into imob.orcamento(empresa_id,agente,limite_dia_centavos,limite_mes_centavos) values (%s,'marketing',5,50)", (empresa,))
        cx.execute("""insert into imob.uso_modelo(empresa_id,agente,perfil,provedor,modelo,config_hash,tokens_entrada,
                      tokens_saida,custo_centavos) values (%s,'marketing','falso','falso','falso-1','h',0,0,5)""", (empresa,))
    with pytest.raises(OrcamentoEstourado):
        chamar(empresa, agente="marketing")
    chamar(empresa, agente="atendimento")  # outro agente segue


def test_sem_orcamento_cadastrado_bloqueia(empresa):
    with super_cx() as cx:
        cx.execute("delete from imob.orcamento where empresa_id=%s", (empresa,))
    with pytest.raises(OrcamentoEstourado):
        chamar(empresa)


# ---------------------------------------------------------------- C3.04 alternativa e assinatura
def test_sem_alternativa_declarada_nao_troca(empresa):
    registrar_provedor(MotorFalso("principal", fora_do_ar=True))
    reserva = MotorFalso("reserva")
    registrar_provedor(reserva)
    registrar_perfil(Perfil("p1", "principal", "m1"))
    registrar_perfil(Perfil("p2", "reserva", "m2"))
    with pytest.raises(Indisponivel):
        chamar(empresa, perfil=motor.PERFIS["p1"])
    assert reserva.chamadas == [], "trocou de provedor sem alternativa declarada"
    assert _usos(empresa) == []


def test_alternativa_declarada_entra_e_fica_registrada(empresa):
    registrar_provedor(MotorFalso("principal", fora_do_ar=True))
    registrar_provedor(MotorFalso("reserva"))
    registrar_perfil(Perfil("p2", "reserva", "m2"))
    registrar_perfil(Perfil("p1", "principal", "m1", alternativa="p2"))
    _, usado = chamar(empresa, perfil=motor.PERFIS["p1"])
    assert usado.nome == "p2"
    assert [u["perfil"] for u in _usos(empresa)] == ["p2"]


def test_ciclo_de_alternativas_nao_trava(empresa):
    registrar_provedor(MotorFalso("a", fora_do_ar=True))
    registrar_perfil(Perfil("x", "a", "m", alternativa="y"))
    registrar_perfil(Perfil("y", "a", "m", alternativa="x"))
    with pytest.raises(motor.MotorErro):
        chamar(empresa, perfil=motor.PERFIS["x"])


def test_assinatura_nunca_registra():
    class Assinatura:
        nome, tipo = "claude-code-assinatura", "assinatura"

        def gerar(self, *a):
            raise AssertionError("não devia ser chamado")

    with pytest.raises(ProvedorProibido):
        registrar_provedor(Assinatura())
    assert "claude-code-assinatura" not in motor.PROVEDORES


def test_resolucao_chamada_agente_empresa_global():
    registrar_perfil(Perfil("pa", "falso", "a"))
    registrar_perfil(Perfil("pe", "falso", "e"))
    registrar_perfil(Perfil("pc", "falso", "c"))
    assert motor.resolver("atd").nome == "falso"  # global (MOTOR_PADRAO)
    assert motor.resolver("atd", por_empresa="pe").nome == "pe"
    assert motor.resolver("atd", por_agente={"atd": "pa"}, por_empresa="pe").nome == "pa"
    assert motor.resolver("atd", chamada="pc", por_agente={"atd": "pa"}, por_empresa="pe").nome == "pc"
