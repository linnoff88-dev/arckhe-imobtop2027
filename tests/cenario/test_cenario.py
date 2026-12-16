"""T2.14: cenário completo do MVP (CRITERIOS_ACEITACAO §9) e cenários de falha.
make e2e-cenario → "10/10 passos"; make e2e-falhas → 0 failed."""
from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

from apps.api.main import app
from modulos.auditoria_comercial import regras
from modulos.nucleo import db
from modulos.nucleo.auth import hash_senha
from tests.atendimento.conftest import falar, processar, saidas
from tests.conftest import super_cx

SENHA = "senha-cenario-123"


def _q(sql, *a):
    with super_cx() as cx:
        return cx.execute(sql, a).fetchall()


@pytest.fixture
def equipe(imob):
    suf = uuid.uuid4().hex[:6]
    em = {}
    with db.empresa(imob["id"]) as cx:
        for papel, nome in (("gestor", "Gil"), ("corretor", "Ana"), ("corretor", "Bruno")):
            e = f"{nome.lower()}-{suf}@c.local"
            uid = cx.execute("insert into imob.usuario(empresa_id,email,nome,senha_hash,papel) values (%s,%s,%s,%s,%s) returning id",
                             (imob["id"], e, nome, hash_senha(SENHA), papel)).fetchone()["id"]
            cx.execute("update imob.corretor set usuario_id=%s where nome=%s", (uid, nome))
            em[nome] = e
    c = TestClient(app)
    h = {n: {"Authorization": "Bearer " + c.post("/auth/entrar", json={"email": e, "senha": SENHA}).json()["token"]} for n, e in em.items()}
    c.cookies.clear()
    return c, h


def test_cenario_10_passos(imob, equipe, capsys):
    cli, h = equipe
    passos = []
    # 1. cliente procura imóvel (widget do site)
    sessao = uuid.uuid4().hex
    r = falar(imob, "Olá! Quero comprar um apartamento de 2 quartos no Batel até 700 mil", tel=sessao, canal="site", nome="Paula")
    passos.append("1 cliente escreveu no widget")
    # 2. IA identifica finalidade, região, faixa de preço e quartos
    n = _q("select finalidade, bairros, preco_max, quartos_min from imob.necessidade where lead_id=%s", r["lead_id"])[0]
    assert (n["finalidade"], n["bairros"], int(n["preco_max"]), n["quartos_min"]) == ("venda", ["Batel"], 700000, 2)
    passos.append("2 requisitos identificados")
    # 3. consulta só imóveis disponíveis da empresa  4. recomenda até três, com link
    resp = saidas(imob, r["conversa_id"])[-1]["texto"]
    recs = _q("select i.codigo, i.status from imob.recomendacao x join imob.imovel i on i.id=x.imovel_id where x.lead_id=%s", r["lead_id"])
    assert recs and all(x["status"] == "disponivel" for x in recs) and len(recs) <= 3
    passos.append("3 consultou só disponíveis")
    assert all(f"cód. {x['codigo']}" in resp for x in recs) and "https://imob.teste/" in resp
    passos.append("4 recomendou com link")
    # 5. agenda visita num horário livre
    falar(imob, "Quero visitar o primeiro amanhã às 10h", tel=sessao, canal="site")
    v = _q("select id, corretor_id, estado from imob.visita where lead_id=%s", r["lead_id"])
    assert len(v) == 1 and v[0]["estado"] == "agendada"
    passos.append("5 visita agendada")
    # 6. corretor da vez recebe aviso no Telegram (simulado)
    assert any(k.startswith(f"tg:Lead novo:{r['lead_id']}") for k in imob["canais"]["telegram"].envios())
    passos.append("6 corretor avisado no Telegram")
    # 7. CRM tem contato, lead, necessidade, recomendação e visita
    corretor = _q("select co.nome from imob.lead l join imob.corretor co on co.id=l.corretor_id where l.id=%s", r["lead_id"])[0]["nome"]
    d = cli.get(f"/leads/{r['lead_id']}", headers=h[corretor]).json()
    assert d["lead"]["cliente"] == "Paula" and d["lead"]["etapa"] == "visita_agendada" and len(d["visitas"]) == 1
    passos.append("7 CRM completo")
    # 8. corretor muda a etapa e registra a negociação
    assert cli.post(f"/leads/{r['lead_id']}/eventos", json={"tipo": "negociacao", "texto": "contraproposta", "valor": 640000}, headers=h[corretor]).status_code == 201
    assert cli.patch(f"/leads/{r['lead_id']}", json={"etapa": "negociacao"}, headers=h[corretor]).status_code == 200
    passos.append("8 negociação registrada")
    # 9. auditoria do dia: sem achado; com atraso forçado, acha
    regras.auditar(imob["id"])
    assert not [a for a in _q("select referencia from imob.achado_auditoria where empresa_id=%s", imob["id"])
                if a["referencia"] in (f"conversa:{r['conversa_id']}", f"lead:{r['lead_id']}")]
    falar(imob, "E o condomínio desse?", tel=sessao, canal="site", processar_ja=False)
    with super_cx() as cx:
        cx.execute("update imob.conversa set ultima_saida_em = now() - interval '40 minutes', ultima_entrada_em = now() - interval '30 minutes' where id=%s", (r["conversa_id"],))
    regras.auditar(imob["id"])
    assert ("lead_sem_resposta", f"conversa:{r['conversa_id']}") in {(a["regra"], a["referencia"]) for a in
                                                                    _q("select regra, referencia from imob.achado_auditoria where empresa_id=%s", imob["id"])}
    passos.append("9 auditoria limpa e depois acha o atraso")
    # 10. painel mostra conversa, lead, visita, custo e achado
    res = cli.get("/painel/resumo", headers=h["Gil"]).json()
    assert res["conversas_hoje"] >= 1 and res["leads_abertos"] >= 1 and res["visitas_proximas"] == 1
    assert float(res["custo_hoje_centavos"]) > 0 and res["achados_hoje"] >= 1
    assert cli.get(f"/conversas/{r['conversa_id']}", headers=h["Gil"]).status_code == 200
    passos.append("10 painel mostra tudo com dados reais")
    with capsys.disabled():
        print("\n" + "\n".join(f"  ✓ {p}" for p in passos))
        print(f"{len(passos)}/10 passos")
    assert len(passos) == 10


# ---------------------------------------------------------------- falhas (as demais estão nas suítes de cada módulo)
def test_falha_imovel_fica_indisponivel_entre_recomendacao_e_agendamento(imob):
    r = falar(imob, "quero comprar apartamento de 2 quartos no Batel até 700 mil", tel="5541933330001")
    with super_cx() as cx:
        cx.execute("update imob.imovel set status='vendido' where empresa_id=%s and codigo='BT-101'", (imob["id"],))
    falar(imob, "Quero visitar o primeiro amanhã às 10h", tel="5541933330001")
    assert _q("select count(*) as n from imob.visita where lead_id=%s", r["lead_id"])[0]["n"] == 0
    ultima = saidas(imob, r["conversa_id"])[-1]["texto"]
    assert "BT-101" not in ultima or "não" in ultima.lower(), ultima


def test_falha_cliente_cancela_visita_e_horario_volta(imob, equipe):
    cli, h = equipe
    r = falar(imob, "quero comprar apartamento no Batel até 700 mil", tel="5541933330002")
    falar(imob, "Quero visitar o primeiro amanhã às 10h", tel="5541933330002")
    corretor = _q("select co.nome from imob.lead l join imob.corretor co on co.id=l.corretor_id where l.id=%s", r["lead_id"])[0]["nome"]
    vid = cli.get("/agenda", headers=h[corretor]).json()[0]["id"]
    assert cli.post(f"/visitas/{vid}/estado", json={"estado": "cancelada"}, headers=h[corretor]).status_code == 200
    r2 = falar(imob, "quero comprar apartamento no Batel até 700 mil", tel="5541933330003")
    with super_cx() as cx:
        cx.execute("update imob.lead set corretor_id=(select corretor_id from imob.lead where id=%s) where id=%s", (r["lead_id"], r2["lead_id"]))
    falar(imob, "Quero visitar o primeiro amanhã às 10h", tel="5541933330003")
    assert _q("select count(*) as n from imob.visita where lead_id=%s and estado='agendada'", r2["lead_id"])[0]["n"] == 1


def test_falha_lembrete_de_visita_cancelada_nao_sai(imob):
    from modulos.vigia.fila import processar_uma
    r = falar(imob, "quero comprar apartamento no Batel até 700 mil", tel="5541933330004")
    falar(imob, "Quero visitar o primeiro amanhã às 10h", tel="5541933330004")
    with super_cx() as cx:
        cx.execute("update imob.visita set estado='cancelada' where lead_id=%s", (r["lead_id"],))
        cx.execute("update imob.tarefa set proxima_em=now() where empresa_id=%s and tipo='agenda.lembrete'", (imob["id"],))
    antes = len(imob["canais"]["whatsapp_cloud"].envios())
    while processar_uma(["agenda.lembrete", "saida.enviar"]) is not None:
        pass
    processar()
    assert len(imob["canais"]["whatsapp_cloud"].envios()) == antes
