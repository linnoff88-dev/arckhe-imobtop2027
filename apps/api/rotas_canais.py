"""Entradas dos canais: WhatsApp oficial, Evolution, widget do site e Telegram da equipe.
Webhooks respondem 200 rápido; o trabalho pesado vai para a fila (turno do atendimento)."""
from __future__ import annotations

import json
import logging
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse

from modulos.atendimento import orquestrador as orq
from modulos.canais import credenciais, evolution, telegram, whatsapp_cloud
from modulos.nucleo import db
from modulos.nucleo.config import RAIZ, env

r = APIRouter(prefix="/canal", tags=["canais"])
demo = APIRouter(tags=["demonstração"])
log = logging.getLogger("canais")
_janela: dict[str, deque] = defaultdict(deque)


def limitar(chave: str, maximo: int = 20, janela_s: int = 60) -> None:
    """Limite de taxa simples em memória (por processo). Suficiente para o piloto; Redis se a F7 medir necessidade."""
    agora, q = time.monotonic(), _janela[chave]
    while q and agora - q[0] > janela_s:
        q.popleft()
    if len(q) >= maximo:
        raise HTTPException(429, "muitas_mensagens")
    q.append(agora)


# ------------------------------------------------------------------ WhatsApp oficial
@r.get("/whatsapp_cloud/webhook", response_class=PlainTextResponse)
def wa_verificar(req: Request):
    p = req.query_params
    if p.get("hub.mode") == "subscribe" and p.get("hub.verify_token") and \
            p.get("hub.verify_token") == env("WHATSAPP_VERIFY_TOKEN", ""):
        return p.get("hub.challenge", "")
    raise HTTPException(403, "verificacao_recusada")


@r.post("/whatsapp_cloud/webhook")
async def wa_receber(req: Request):
    corpo = await req.body()
    if not whatsapp_cloud.assinatura_valida(corpo, req.headers.get("x-hub-signature-256")):
        raise HTTPException(401, "assinatura_invalida")
    recebidas = 0
    for m in whatsapp_cloud.extrair(json.loads(corpo or b"{}")):
        try:
            orq.receber(orq.Entrada("whatsapp_cloud", m["identificador"], m["ref"], m["canal_msg_id"], m["texto"], m["nome"]))
            recebidas += 1
        except orq.CanalDesconhecido:
            log.warning("whatsapp_cloud: phone_number_id sem empresa")
    return {"ok": True, "recebidas": recebidas}


# ------------------------------------------------------------------ Evolution (opcional)
@r.post("/evolution/{instancia}")
async def evo_receber(instancia: str, req: Request):
    with db.sistema() as cx:
        alvo = cx.execute("select * from imob.canal_resolver('evolution', %s)", (instancia,)).fetchone()
    if not alvo:
        raise HTTPException(404, "instancia_desconhecida")
    with db.empresa(alvo["empresa_id"]) as cx:
        cred = credenciais.ler(cx, "evolution")
    if not evolution.autorizado(req.headers.get("apikey"), cred[0] if cred else None):
        raise HTTPException(401, "apikey_invalida")
    m = evolution.extrair(await req.json())
    if not m:
        return {"ok": True, "ignorada": True}
    orq.receber(orq.Entrada("evolution", instancia, m["ref"], m["canal_msg_id"], m["texto"], m["nome"]))
    return {"ok": True}


# ------------------------------------------------------------------ widget do site
def _cors(resp: Response, req: Request, cfg: dict) -> None:
    origem = req.headers.get("origin")
    permitidas = cfg.get("origens") or []
    if origem and (not permitidas or origem in permitidas):
        resp.headers["Access-Control-Allow-Origin"] = origem
        resp.headers["Vary"] = "Origin"


def _site(chave: str):
    with db.sistema() as cx:
        alvo = cx.execute("select * from imob.canal_resolver('site', %s)", (chave,)).fetchone()
    if not alvo:
        raise HTTPException(404, "widget_desconhecido")
    return alvo


@r.get("/site/widget.js")
def widget_js():
    return FileResponse(Path(RAIZ) / "apps" / "widget" / "widget.js", media_type="application/javascript")


@demo.get("/demo", response_class=HTMLResponse)
def pagina_demo() -> str:
    """Página para conversar com o atendente na imobiliária de demonstração (404 sem `make semear-demo`)."""
    _site("demo-widget")
    return """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Imobiliária de demonstração</title>
<style>body{font:17px/1.6 system-ui,sans-serif;max-width:640px;margin:8vh auto;padding:0 20px;color:#18181b}</style></head>
<body><h1>Imobiliária de demonstração</h1>
<p>Clique em <b>Fale com a imobiliária</b>, no canto da tela, e escreva como um cliente. Por exemplo:</p>
<p><b>Quero alugar um apartamento de 2 quartos</b></p>
<p>A IA, os imóveis e os corretores são fictícios. A conversa aparece no painel, em Conversas.</p>
<script src="/canal/site/widget.js" data-chave="demo-widget" data-api="" defer></script></body></html>"""


@r.post("/site/{chave}/mensagens")
async def site_receber(chave: str, req: Request, resp: Response):
    alvo = _site(chave)
    try:
        dados = json.loads(await req.body())  # text/plain: requisição simples, sem preflight
        sessao, texto = str(dados["sessao"])[:64], str(dados["texto"]).strip()[:2000]
    except (ValueError, KeyError, TypeError):
        raise HTTPException(422, "corpo_invalido")
    if len(sessao) < 16 or not texto:
        raise HTTPException(422, "corpo_invalido")
    limitar(f"site:{chave}:{sessao}")
    limitar(f"ip:{req.client.host if req.client else '?'}", maximo=60)
    _cors(resp, req, alvo["config"] or {})
    res = orq.receber(orq.Entrada("site", chave, sessao, f"site:{sessao}:{dados.get('id') or time.time_ns()}",
                                  texto, (dados.get("nome") or None)))
    return {"ok": True, "duplicado": res["duplicado"]}


@r.get("/site/{chave}/mensagens")
def site_listar(chave: str, sessao: str, req: Request, resp: Response, depois: int = 0):
    alvo = _site(chave)
    _cors(resp, req, alvo["config"] or {})
    with db.empresa(alvo["empresa_id"]) as cx:
        return cx.execute("""select m.id, m.direcao, m.autor, m.texto, m.em from imob.mensagem m
                             join imob.conversa c on c.id = m.conversa_id join imob.contato k on k.id = c.contato_id
                             where k.ref_externa = %s and c.canal = 'site' and m.id > %s order by m.id limit 100""",
                          (sessao[:64], depois)).fetchall()


# ------------------------------------------------------------------ Telegram da equipe
@r.post("/telegram/{bot}")
async def tg_receber(bot: str, req: Request):
    with db.sistema() as cx:
        alvo = cx.execute("select * from imob.canal_resolver('telegram', %s)", (bot,)).fetchone()
    if not alvo:
        raise HTTPException(404, "bot_desconhecido")
    if not telegram.segredo_webhook_ok(req.headers.get("x-telegram-bot-api-secret-token"), bot):
        raise HTTPException(401, "segredo_invalido")
    upd = await req.json()
    cb = upd.get("callback_query") or {}
    dados, chat = str(cb.get("data") or ""), str(((cb.get("from") or {}).get("id")) or "")
    if not dados.startswith("assumir:") or not chat:
        return {"ok": True, "ignorado": True}
    eid = alvo["empresa_id"]
    with db.empresa(eid) as cx:
        cor = cx.execute("select usuario_id, nome from imob.corretor where telegram_chat_id=%s and ativo", (chat,)).fetchone()
        if not cor or not cor["usuario_id"]:
            return {"ok": False, "motivo": "corretor_sem_usuario"}
        orq.assumir(cx, eid, dados.split(":", 1)[1], cor["usuario_id"])
        cx.execute("select imob.auditar(%s,%s,'conversa.assumir',%s)", (eid, f"telegram:{chat}", dados.split(":", 1)[1]))
    return {"ok": True, "assumida_por": cor["nome"]}
