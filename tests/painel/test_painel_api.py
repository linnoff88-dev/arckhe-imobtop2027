"""T2.12 (API): rotas das telas, com escopo do corretor e números vindos do banco."""
from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

from apps.api.main import app
from modulos.nucleo import db
from modulos.nucleo.auth import hash_senha
from tests.atendimento.conftest import falar, processar
from tests.conftest import super_cx

SENHA = "senha-painel-123"


@pytest.fixture
def equipe(imob):
    suf = uuid.uuid4().hex[:6]
    h = hash_senha(SENHA)
    em = {}
    with db.empresa(imob["id"]) as cx:
        for papel, nome in (("gestor", "Gil"), ("corretor", "Ana"), ("corretor", "Bruno")):
            e = f"{nome.lower()}-{suf}@t.local"
            uid = cx.execute("insert into imob.usuario(empresa_id,email,nome,senha_hash,papel) values (%s,%s,%s,%s,%s) returning id",
                             (imob["id"], e, nome, h, papel)).fetchone()["id"]
            cx.execute("update imob.corretor set usuario_id=%s where nome=%s", (uid, nome))
            em[nome] = e
    c = TestClient(app)
    tok = {n: c.post("/auth/entrar", json={"email": e, "senha": SENHA}).json()["token"] for n, e in em.items()}
    c.cookies.clear()
    return c, {n: {"Authorization": f"Bearer {t}"} for n, t in tok.items()}


def test_corretor_so_ve_os_proprios_leads(imob, equipe):
    cli, h = equipe
    falar(imob, "quero comprar apartamento no Batel", tel="5541911110001")  # roleta: Ana
    falar(imob, "quero alugar apartamento", tel="5541911110002")            # roleta: Bruno
    todos = cli.get("/leads", headers=h["Gil"]).json()
    da_ana = cli.get("/leads", headers=h["Ana"]).json()
    assert len(todos) == 2 and len(da_ana) == 1 and da_ana[0]["corretor"] == "Ana"
    do_bruno = next(l for l in todos if l["corretor"] == "Bruno")
    assert cli.get(f"/leads/{do_bruno['id']}", headers=h["Ana"]).status_code == 404
    assert len(cli.get("/conversas", headers=h["Ana"]).json()) == 1


def test_assumir_responder_e_devolver(imob, equipe):
    cli, h = equipe
    r = falar(imob, "oi", tel="5541911110003")  # Ana
    cid = r["conversa_id"]
    assert cli.post(f"/conversas/{cid}/mensagens", json={"texto": "Oi!"}, headers=h["Ana"]).status_code == 409
    assert cli.post(f"/conversas/{cid}/assumir", headers=h["Ana"]).status_code == 200
    assert cli.post(f"/conversas/{cid}/mensagens", json={"texto": "Oi, sou a Ana, posso ajudar?"}, headers=h["Ana"]).status_code == 201
    falar(imob, "quero comprar apartamento no Batel", tel="5541911110003")
    det = cli.get(f"/conversas/{cid}", headers=h["Ana"]).json()
    assert [m["autor"] for m in det["mensagens"]][-2:] == ["humano", "cliente"], "IA respondeu com humano no controle"
    assert cli.post(f"/conversas/{cid}/devolver", headers=h["Ana"]).status_code == 200
    falar(imob, "quero comprar apartamento no Batel", tel="5541911110003")
    det = cli.get(f"/conversas/{cid}", headers=h["Ana"]).json()
    assert det["mensagens"][-1]["autor"] == "ia" and det["recomendacoes"]


def test_funil_notas_e_visita(imob, equipe):
    cli, h = equipe
    r = falar(imob, "quero comprar apartamento no Batel", tel="5541911110004")
    falar(imob, "quero visitar o primeiro amanhã às 10h", tel="5541911110004")
    lid = r["lead_id"]
    assert cli.patch(f"/leads/{lid}", json={"etapa": "perdido"}, headers=h["Ana"]).status_code == 422
    assert cli.post(f"/leads/{lid}/eventos", json={"tipo": "proposta", "texto": "proposta verbal", "valor": 630000}, headers=h["Ana"]).status_code == 201
    assert cli.patch(f"/leads/{lid}", json={"etapa": "negociacao"}, headers=h["Ana"]).status_code == 200
    d = cli.get(f"/leads/{lid}", headers=h["Ana"]).json()
    assert d["lead"]["etapa"] == "negociacao" and any(e["tipo"] == "proposta" for e in d["eventos"])
    ag = cli.get("/agenda", headers=h["Ana"]).json()
    assert len(ag) == 1 and ag[0]["codigo"] == "BT-101"
    assert cli.post(f"/visitas/{ag[0]['id']}/estado", json={"estado": "confirmada"}, headers=h["Ana"]).status_code == 200
    assert cli.get("/agenda", headers=h["Bruno"]).json() == []


def test_aprovacao_pela_api_e_autonomia(imob, equipe):
    cli, h = equipe
    assert cli.put("/autonomia/responder_cliente", json={"nivel": 4}, headers=h["Gil"]).status_code == 200
    falar(imob, "quero comprar apartamento no Batel", tel="5541911110005")
    pend = cli.get("/aprovacoes", headers=h["Gil"]).json()
    assert len(pend) == 1 and "BT-101" in pend[0]["acao"]["texto"]
    assert cli.post(f"/aprovacoes/{pend[0]['id']}", json={"aprovar": True}, headers=h["Gil"]).json()["resultado"] == "executada"
    assert cli.post(f"/aprovacoes/{pend[0]['id']}", json={"aprovar": True}, headers=h["Gil"]).status_code == 409
    processar()
    niveis = {a["automacao"]: a for a in cli.get("/autonomia", headers=h["Gil"]).json()}
    assert niveis["responder_cliente"]["nivel"] == 4 and niveis["responder_cliente"]["teto"] == 5


def test_resumo_consumo_e_auditoria_com_numeros_do_banco(imob, equipe):
    cli, h = equipe
    falar(imob, "quero comprar apartamento no Batel", tel="5541911110006")
    res = cli.get("/painel/resumo", headers=h["Ana"]).json()
    with super_cx() as cx:
        n_conv = cx.execute("select count(*) as n from imob.conversa where empresa_id=%s", (imob["id"],)).fetchone()["n"]
        custo = cx.execute("select sum(custo_centavos) as s from imob.uso_modelo where empresa_id=%s", (imob["id"],)).fetchone()["s"]
    assert res["conversas_hoje"] == n_conv == 1 and res["imoveis_disponiveis"] == 5
    cons = cli.get("/consumo", headers=h["Gil"]).json()
    assert float(cons["totais"]["hoje_centavos"]) == float(custo) and cons["por_agente"][0]["agente"] == "atendimento"
    rod = cli.post("/achados/rodar", headers=h["Gil"]).json()
    assert set(rod["por_regra"]) and rod["relatorio"].startswith("# Auditoria comercial")
    assert cli.get("/consumo", headers=h["Ana"]).status_code == 403
