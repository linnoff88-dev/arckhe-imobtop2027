"""T2.13: C7.01 (cada regra acha o caso semeado), C7.02 (evidência navegável), C7.03 (auditor não altera dado)."""
from __future__ import annotations

import psycopg
import pytest

from modulos.auditoria_comercial import regras
from modulos.nucleo.config import dsn
from tests.atendimento.conftest import falar
from tests.conftest import super_cx


def _semear_casos(imob) -> dict:
    """Um caso por regra, com datas recuadas pelo superusuário."""
    eid = imob["id"]
    a = falar(imob, "quero comprar apartamento no Batel", tel="5541900000001")         # respondida normal
    c = falar(imob, "quero falar com um corretor", tel="5541900000003")                 # vai a humano
    b = falar(imob, "oi", tel="5541900000002", processar_ja=False)                      # sem resposta (por último)
    with super_cx() as cx:
        cx.execute("update imob.conversa set ultima_entrada_em = now() - interval '40 minutes', iniciada_em = now() - interval '41 minutes' where id=%s", (b["conversa_id"],))
        cx.execute("update imob.conversa set primeira_resposta_em = iniciada_em + interval '9 minutes' where id=%s", (a["conversa_id"],))
        cx.execute("update imob.conversa set ultima_entrada_em = now() - interval '45 minutes', ultima_saida_em = now() - interval '50 minutes' where id=%s", (c["conversa_id"],))
        cx.execute("update imob.lead set atualizado_em = now() - interval '10 days' where id=%s", (a["lead_id"],))
        im = cx.execute("select id from imob.imovel where empresa_id=%s limit 1", (eid,)).fetchone()["id"]
        v = cx.execute("""insert into imob.visita(empresa_id,lead_id,imovel_id,corretor_id,inicio,fim)
                          values (%s,%s,%s,%s, now() + interval '3 hours', now() + interval '4 hours') returning id""",
                       (eid, a["lead_id"], im, imob["corretores"][0])).fetchone()["id"]
        t = cx.execute("insert into imob.tarefa(empresa_id,tipo,chave,estado) values (%s,'x','morta1','morta') returning id", (eid,)).fetchone()["id"]
        cx.execute("insert into imob.tarefa_morta(empresa_id,tarefa_id,tipo,erro,tentativas) values (%s,%s,'saida.enviar','canal fora',6)", (eid, t))
        d = cx.execute("insert into imob.duvida(empresa_id,conversa_id,pergunta,motivo,em) values (%s,%s,'aceita permuta?','sem dado', now() - interval '30 hours') returning id",
                       (eid, a["conversa_id"])).fetchone()["id"]
    return {"lead_sem_resposta": f"conversa:{b['conversa_id']}", "primeira_resposta_lenta": f"conversa:{a['conversa_id']}",
            "visita_sem_confirmacao": f"visita:{v}", "oportunidade_parada": f"lead:{a['lead_id']}",
            "tarefa_morta": f"tarefa:{t}", "duvida_sem_resposta": f"duvida:{d}", "humano_sem_resposta": f"conversa:{c['conversa_id']}"}


def test_cada_regra_acha_o_caso_semeado(imob):
    esperado = _semear_casos(imob)
    cont = regras.auditar(imob["id"])
    assert set(cont) == set(regras.REGRAS)
    with super_cx() as cx:
        achados = {(r["regra"], r["referencia"]) for r in cx.execute(
            "select regra, referencia from imob.achado_auditoria where empresa_id=%s", (imob["id"],))}
    for regra, ref in esperado.items():
        assert (regra, ref) in achados, f"regra {regra} não achou {ref}"


def test_sem_problema_sem_achado(imob):
    falar(imob, "quero comprar apartamento no Batel")
    regras.auditar(imob["id"])
    with super_cx() as cx:
        assert cx.execute("select count(*) as n from imob.achado_auditoria where empresa_id=%s", (imob["id"],)).fetchone()["n"] == 0


def test_evidencia_navegavel_e_rodar_de_novo_nao_duplica(imob):
    _semear_casos(imob)
    regras.auditar(imob["id"])
    regras.auditar(imob["id"])
    with super_cx() as cx:
        ach = cx.execute("select regra, referencia, evidencia from imob.achado_auditoria where empresa_id=%s", (imob["id"],)).fetchall()
        assert len(ach) == len({(a["regra"], a["referencia"]) for a in ach})
        tabela = {"conversa": "conversa", "lead": "lead", "visita": "visita", "tarefa": "tarefa", "duvida": "duvida"}
        for a in ach:
            tipo, ident = a["referencia"].split(":", 1)
            assert cx.execute(f"select 1 from imob.{tabela[tipo]} where id=%s", (ident,)).fetchone(), a
            assert a["evidencia"].strip()
    rel = regras.relatorio(imob["id"])
    assert rel.startswith("# Auditoria comercial") and "[alta] lead_sem_resposta" in rel


def test_auditor_nao_altera_dado_nem_regra(imob):
    falar(imob, "oi")
    with psycopg.connect(dsn("auditor")) as cx:
        cx.execute("select set_config('app.empresa_id', %s, false)", (str(imob["id"]),))
        assert cx.execute("select count(*) from imob.conversa").fetchone()[0] == 1
        for sql in ("update imob.conversa set estado='encerrada'", "delete from imob.mensagem",
                    "update imob.autonomia set nivel=5", "insert into imob.alerta(empresa_id,nivel,origem,mensagem) values (imob.app_empresa(),'info','x','x')",
                    "select * from imob.canal_config"):
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                with cx.transaction():
                    cx.execute(sql)
