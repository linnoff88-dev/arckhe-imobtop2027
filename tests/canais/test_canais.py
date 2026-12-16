"""T2.05–T2.08: WhatsApp oficial (assinatura, idempotência, janela de 24 h, envio), Evolution, widget e Telegram.
Servidores externos são simulados por httpx.MockTransport (nenhuma rede)."""
from __future__ import annotations

import hashlib
import hmac
import json
import uuid

import httpx
import pytest
from fastapi.testclient import TestClient

from apps.api.main import app
from modulos.canais import credenciais, evolution, telegram, whatsapp_cloud
from modulos.nucleo import db
from modulos.nucleo.config import env
from modulos.vigia import saida
from tests.atendimento.conftest import processar, saidas
from tests.conftest import super_cx

cli = TestClient(app)


class ServidorSimulado:
    def __init__(self, status=200, resposta=None):
        self.pedidos, self.status, self.resposta = [], status, resposta or {}

    def __call__(self, req: httpx.Request) -> httpx.Response:
        self.pedidos.append({"url": str(req.url), "headers": dict(req.headers), "json": json.loads(req.content or b"{}")})
        return httpx.Response(self.status, json=self.resposta)


def _assinar(corpo: bytes) -> str:
    return "sha256=" + hmac.new(env("WHATSAPP_APP_SECRET").encode(), corpo, hashlib.sha256).hexdigest()


def _payload_wa(pn, de, wamid, texto):
    return {"object": "whatsapp_business_account", "entry": [{"changes": [{"value": {
        "metadata": {"phone_number_id": pn}, "contacts": [{"wa_id": de, "profile": {"name": "Maria"}}],
        "messages": [{"from": de, "id": wamid, "type": "text", "text": {"body": texto}}]}}]}]}


@pytest.fixture
def wa(imob):
    srv = ServidorSimulado(resposta={"messages": [{"id": "wamid.SAIDA"}]})
    saida.registrar_canal(whatsapp_cloud.WhatsAppCloud(transporte=httpx.MockTransport(srv), base="https://graph.simulado/v21.0"))
    with db.empresa(imob["id"]) as cx:
        credenciais.salvar(cx, imob["id"], "whatsapp_cloud", imob["pn"], "TOKEN-SECRETO-WA-123")
    return srv


def _post_wa(pn, de, wamid, texto, assinatura=True):
    corpo = json.dumps(_payload_wa(pn, de, wamid, texto)).encode()
    h = {"content-type": "application/json"}
    if assinatura:
        h["x-hub-signature-256"] = _assinar(corpo)
    return cli.post("/canal/whatsapp_cloud/webhook", content=corpo, headers=h)


# ---------------------------------------------------------------- WhatsApp oficial
def test_assinatura_obrigatoria(imob, wa):
    assert _post_wa(imob["pn"], "5541977770001", "w1", "oi", assinatura=False).status_code == 401
    corpo = json.dumps(_payload_wa(imob["pn"], "5541977770001", "w1", "oi")).encode()
    r = cli.post("/canal/whatsapp_cloud/webhook", content=corpo, headers={"x-hub-signature-256": "sha256=" + "0" * 64})
    assert r.status_code == 401
    assert saidas(imob) == [] and not wa.pedidos


def test_verificacao_do_webhook():
    ok = cli.get("/canal/whatsapp_cloud/webhook", params={"hub.mode": "subscribe", "hub.verify_token": env("WHATSAPP_VERIFY_TOKEN"),
                                                          "hub.challenge": "123"})
    assert ok.status_code == 200 and ok.text == "123"
    assert cli.get("/canal/whatsapp_cloud/webhook", params={"hub.mode": "subscribe", "hub.verify_token": "x",
                                                            "hub.challenge": "1"}).status_code == 403


def test_mensagem_entra_responde_e_sai_pela_cloud_api(imob, wa):
    r = _post_wa(imob["pn"], "5541977770002", "wamid.A1", "quero comprar apartamento no Batel até 700 mil")
    assert r.status_code == 200 and r.json()["recebidas"] == 1
    processar()
    assert len(wa.pedidos) == 1
    p = wa.pedidos[0]
    assert p["url"] == f"https://graph.simulado/v21.0/{imob['pn']}/messages"
    assert p["headers"]["authorization"] == "Bearer TOKEN-SECRETO-WA-123"
    assert p["json"]["to"] == "5541977770002" and "BT-101" in p["json"]["text"]["body"]
    with super_cx() as cx:
        assert cx.execute("select recibo from imob.saida where empresa_id=%s and canal='whatsapp_cloud'", (imob["id"],)).fetchone()["recibo"] == "wamid.SAIDA"


def test_webhook_repetido_nao_duplica_mensagem_nem_lead(imob, wa):
    for _ in range(3):
        assert _post_wa(imob["pn"], "5541977770003", "wamid.REPETIDO", "oi").status_code == 200
    processar()
    with super_cx() as cx:
        n_msg = cx.execute("select count(*) as n from imob.mensagem where empresa_id=%s and direcao='entrada'", (imob["id"],)).fetchone()["n"]
        n_lead = cx.execute("select count(*) as n from imob.lead where empresa_id=%s", (imob["id"],)).fetchone()["n"]
    assert (n_msg, n_lead, len(wa.pedidos)) == (1, 1, 1)


def test_fora_da_janela_de_24h_nao_envia(imob, wa):
    _post_wa(imob["pn"], "5541977770004", "wamid.J1", "oi")
    with super_cx() as cx:
        cx.execute("update imob.mensagem set em = now() - interval '25 hours' where empresa_id=%s", (imob["id"],))
    processar()
    assert wa.pedidos == []
    with super_cx() as cx:
        s = cx.execute("select estado, recibo from imob.saida where empresa_id=%s and canal='whatsapp_cloud'", (imob["id"],)).fetchone()
        a = cx.execute("select mensagem from imob.alerta where empresa_id=%s and origem='saida'", (imob["id"],)).fetchone()
    assert s == {"estado": "bloqueada", "recibo": "fora_da_janela_24h"} and "fora_da_janela_24h" in a["mensagem"]


def test_meta_recusa_nao_duplica(imob):
    srv = ServidorSimulado(status=400, resposta={"error": {"message": "invalid"}})
    saida.registrar_canal(whatsapp_cloud.WhatsAppCloud(transporte=httpx.MockTransport(srv), base="https://graph.simulado/v21.0"))
    with db.empresa(imob["id"]) as cx:
        credenciais.salvar(cx, imob["id"], "whatsapp_cloud", imob["pn"], "T")
    _post_wa(imob["pn"], "5541977770005", "wamid.R1", "oi")
    processar()
    with super_cx() as cx:
        s = cx.execute("select estado from imob.saida where empresa_id=%s and canal='whatsapp_cloud'", (imob["id"],)).fetchone()
    assert s["estado"] == "pendente" and len(srv.pedidos) == 1  # volta à fila com espera; nunca 'enviada'


# ---------------------------------------------------------------- credenciais
def test_credencial_cifrada_no_banco(imob, wa):
    with super_cx() as cx:
        bruto = cx.execute("select credencial_cifrada from imob.canal_config where identificador=%s", (imob["pn"],)).fetchone()
    assert b"TOKEN-SECRETO-WA-123" not in bytes(bruto["credencial_cifrada"])


# ---------------------------------------------------------------- Evolution
def test_evolution_extrai_lid_e_ignora_grupo():
    base = {"event": "messages.upsert", "instance": "inst1",
            "data": {"key": {"remoteJid": "123@lid", "remoteJidAlt": "5541999990001@s.whatsapp.net", "id": "E1"},
                     "message": {"conversation": "oi"}, "pushName": "Zé"}}
    m = evolution.extrair(base)
    assert m["ref"] == "5541999990001" and m["texto"] == "oi" and m["nome"] == "Zé"
    grupo = json.loads(json.dumps(base)); grupo["data"]["key"]["remoteJid"] = "1203@g.us"
    eu = json.loads(json.dumps(base)); eu["data"]["key"]["fromMe"] = True
    assert evolution.extrair(grupo) is None and evolution.extrair(eu) is None


def test_evolution_webhook_exige_apikey_e_envia(imob):
    srv = ServidorSimulado(resposta={"key": {"id": "EVO-1"}})
    saida.registrar_canal(evolution.Evolution(transporte=httpx.MockTransport(srv)))
    inst = f"inst-{uuid.uuid4().hex[:6]}"
    with db.empresa(imob["id"]) as cx:
        credenciais.salvar(cx, imob["id"], "evolution", inst, "APIKEY-EVO", {"base": "http://evolution.simulada"})
    corpo = {"event": "messages.upsert", "instance": inst,
             "data": {"key": {"remoteJid": "5541966660001@s.whatsapp.net", "id": "EV1"}, "message": {"conversation": "quero alugar apartamento no Bigorrilho"}}}
    assert cli.post(f"/canal/evolution/{inst}", json=corpo, headers={"apikey": "errada"}).status_code == 401
    assert cli.post(f"/canal/evolution/{inst}", json=corpo, headers={"apikey": "APIKEY-EVO"}).status_code == 200
    processar()
    assert srv.pedidos[0]["url"] == f"http://evolution.simulada/message/sendText/{inst}"
    assert srv.pedidos[0]["headers"]["apikey"] == "APIKEY-EVO" and "BG-301" in srv.pedidos[0]["json"]["text"]


# ---------------------------------------------------------------- widget do site
def test_widget_envia_e_busca_respostas(imob):
    sessao = uuid.uuid4().hex
    r = cli.post(f"/canal/site/{imob['widget']}/mensagens", content=json.dumps({"sessao": sessao, "texto": "quero comprar casa na Água Verde", "id": "1"}),
                 headers={"content-type": "text/plain", "origin": "https://imob.exemplo"})
    assert r.status_code == 200 and r.headers.get("access-control-allow-origin") == "https://imob.exemplo"
    processar()
    l = cli.get(f"/canal/site/{imob['widget']}/mensagens", params={"sessao": sessao}).json()
    assert [m["direcao"] for m in l] == ["entrada", "saida"] and "AV-201" in l[1]["texto"]
    assert cli.get(f"/canal/site/{imob['widget']}/mensagens", params={"sessao": sessao, "depois": l[-1]["id"]}).json() == []
    assert cli.get(f"/canal/site/{imob['widget']}/mensagens", params={"sessao": uuid.uuid4().hex}).json() == []


def test_widget_limite_de_taxa_e_chave_desconhecida(imob):
    sessao = uuid.uuid4().hex
    codigos = [cli.post(f"/canal/site/{imob['widget']}/mensagens", content=json.dumps({"sessao": sessao, "texto": f"oi {i}", "id": str(i)}),
                        headers={"content-type": "text/plain"}).status_code for i in range(22)]
    assert codigos.count(200) == 20 and codigos[-1] == 429
    assert cli.post("/canal/site/nao-existe/mensagens", content="{}").status_code == 404


def test_pagina_demo_so_existe_com_a_empresa_de_demonstracao(imob, monkeypatch):
    from apps.api import rotas_canais
    assert cli.get("/demo").status_code == 404
    monkeypatch.setattr(rotas_canais, "_site", lambda chave: {"config": {}})
    r = cli.get("/demo")
    assert r.status_code == 200 and 'data-chave="demo-widget"' in r.text


def test_widget_js_servido():
    r = cli.get("/canal/site/widget.js")
    assert r.status_code == 200 and "textContent" in r.text and "innerHTML = '" in r.text


# ---------------------------------------------------------------- Telegram da equipe
def test_telegram_envia_aviso_com_botao_e_assumir(imob):
    srv = ServidorSimulado(resposta={"ok": True, "result": {"message_id": 77}})
    saida.registrar_canal(telegram.Telegram(transporte=httpx.MockTransport(srv), base="https://tg.simulado"))
    bot = f"bot_{uuid.uuid4().hex[:6]}"
    with db.empresa(imob["id"]) as cx:
        credenciais.salvar(cx, imob["id"], "telegram", bot, "123:TOKEN-TG", {})
        uid = cx.execute("insert into imob.usuario(empresa_id,email,nome,senha_hash,papel) values (%s,%s,'Ana','x','corretor') returning id",
                         (imob["id"], f"ana-{bot}@t.local")).fetchone()["id"]
        cx.execute("update imob.corretor set usuario_id=%s where nome='Ana'", (uid,))
    _ = cli  # webhook do WhatsApp não é necessário: entrada direta pelo orquestrador
    from tests.atendimento.conftest import falar
    r = falar(imob, "oi, quero comprar")
    p = srv.pedidos[0]
    assert p["url"] == "https://tg.simulado/bot123:TOKEN-TG/sendMessage" and p["json"]["chat_id"] == "tg-Ana"
    assert p["json"]["text"].startswith("Lead novo") and f"/conversas/{r['conversa_id']}" in p["json"]["text"]
    assert p["json"]["reply_markup"]["inline_keyboard"][0][0]["callback_data"] == f"assumir:{r['conversa_id']}"
    upd = {"callback_query": {"data": f"assumir:{r['conversa_id']}", "from": {"id": "tg-Ana"}}}
    assert cli.post(f"/canal/telegram/{bot}", json=upd).status_code == 401
    res = cli.post(f"/canal/telegram/{bot}", json=upd, headers={"x-telegram-bot-api-secret-token": telegram.segredo_webhook(bot)})
    assert res.json() == {"ok": True, "assumida_por": "Ana"}
    with super_cx() as cx:
        assert cx.execute("select estado from imob.conversa where id=%s", (r["conversa_id"],)).fetchone()["estado"] == "humano"


def test_telegram_5xx_nao_vaza_token(imob):
    """Revisão T1.13: HTTPStatusError trazia a URL com o token e ia para o log e para imob.tarefa.erro."""
    from modulos.vigia.fila import limpar
    bot = f"bot_{uuid.uuid4().hex[:6]}"
    with db.empresa(imob["id"]) as cx:
        credenciais.salvar(cx, imob["id"], "telegram", bot, "123456:TOKEN-SECRETO", {})
    tg = telegram.Telegram(transporte=httpx.MockTransport(lambda req: httpx.Response(502)), base="https://tg.simulado")
    with pytest.raises(Exception) as e:
        tg.enviar("chat", {"texto": "oi"}, "k", empresa_id=imob["id"])
    assert "TOKEN-SECRETO" not in str(e.value)
    assert "TOKEN" not in limpar("HTTPStatusError: https://api.telegram.org/bot123456:TOKEN-SECRETO/sendMessage")
    assert "abc" not in limpar("GET /x?access_token=abc&y=1")


def test_segredo_do_webhook_nao_fica_no_banco(imob):
    bot = f"bot_{uuid.uuid4().hex[:6]}"
    with db.empresa(imob["id"]) as cx:
        credenciais.salvar(cx, imob["id"], "telegram", bot, "123:TOKEN-TG", {})
        cfg = cx.execute("select config::text as c from imob.canal_config where identificador=%s", (bot,)).fetchone()["c"]
    assert telegram.segredo_webhook(bot) not in cfg
    assert cli.post(f"/canal/telegram/{bot}", json={}, headers={"x-telegram-bot-api-secret-token": "chute"}).status_code == 401


def test_meta_5xx_reenvia_e_entrega_uma_vez(imob):
    """Revisão T1.13: um 502 transitório deixava a saída em 'enviando' e a resposta nunca saía."""
    respostas = iter([502, 200])
    pedidos = []

    def srv(req):
        pedidos.append(1)
        st = next(respostas, 200)
        return httpx.Response(st, json={"messages": [{"id": "wamid.OK"}]} if st == 200 else {})
    saida.registrar_canal(whatsapp_cloud.WhatsAppCloud(transporte=httpx.MockTransport(srv), base="https://graph.simulado/v21.0"))
    with db.empresa(imob["id"]) as cx:
        credenciais.salvar(cx, imob["id"], "whatsapp_cloud", imob["pn"], "T")
    _post_wa(imob["pn"], "5541977770006", "wamid.R5", "oi")
    processar()
    processar()
    with super_cx() as cx:
        s = cx.execute("select estado from imob.saida where empresa_id=%s and canal='whatsapp_cloud'", (imob["id"],)).fetchone()
    assert s["estado"] == "enviada" and len(pedidos) == 2


def test_saida_incerta_pode_ser_reenviada_pelo_gestor(imob, wa):
    from modulos.nucleo.auth import emitir_token
    _post_wa(imob["pn"], "5541977770007", "wamid.R6", "oi")
    processar()
    with super_cx() as cx:
        s = cx.execute("select id from imob.saida where empresa_id=%s and canal='whatsapp_cloud'", (imob["id"],)).fetchone()
        cx.execute("update imob.saida set estado='falhou', recibo='resultado_incerto' where id=%s", (s["id"],))
        cx.execute("delete from imob.tarefa where empresa_id=%s and tipo='saida.enviar'", (imob["id"],))
        gestor = cx.execute("""insert into imob.usuario(empresa_id,email,nome,senha_hash,papel)
                               values (%s,%s,'G','x','gestor') returning id""", (imob["id"], f"g-{uuid.uuid4().hex[:6]}@t.local")).fetchone()["id"]
    tok = emitir_token({"t": "u", "u": str(gestor), "e": str(imob["id"]), "p": "gestor"})
    h = {"authorization": f"Bearer {tok}"}
    lista = cli.get("/saidas/incertas", headers=h).json()
    assert [x["id"] for x in lista] == [s["id"]]
    assert cli.post(f"/saidas/{s['id']}/reenviar", headers=h).status_code == 200
    processar()
    with super_cx() as cx:
        assert cx.execute("select estado from imob.saida where id=%s", (s["id"],)).fetchone()["estado"] == "enviada"
    assert cli.post(f"/saidas/{s['id']}/reenviar", headers=h).status_code == 404
