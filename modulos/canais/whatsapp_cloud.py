"""WhatsApp oficial (Cloud API da Meta). Estado: IMPLEMENTADO e TESTADO contra servidor simulado.
Validação real depende de conta Meta verificada, número e app (P-02, P-06, P-12).

- Webhook: assinatura X-Hub-Signature-256 (HMAC-SHA256 do corpo com o segredo do app) obrigatória.
- Empresa identificada pelo phone_number_id do webhook (canal_config.identificador).
- Janela de 24 h: fora dela, mensagem livre é recusada antes de sair (só modelo aprovado pela Meta — F3).
"""
from __future__ import annotations

import hashlib
import hmac
from typing import Iterable

import httpx

from modulos.nucleo import db
from modulos.nucleo.config import env
from modulos.vigia.saida import NaoEnviado

from . import credenciais


def assinatura_valida(corpo: bytes, cabecalho: str | None, segredo: str | None = None) -> bool:
    segredo = segredo if segredo is not None else env("WHATSAPP_APP_SECRET", "")
    if not segredo or not cabecalho or not cabecalho.startswith("sha256="):
        return False
    esperado = hmac.new(segredo.encode(), corpo, hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperado, cabecalho[7:])


def extrair(payload: dict) -> Iterable[dict]:
    """Mensagens recebidas do payload da Meta → dicts normalizados. Ignora status de entrega."""
    for entry in payload.get("entry") or []:
        for ch in entry.get("changes") or []:
            v = ch.get("value") or {}
            pn = (v.get("metadata") or {}).get("phone_number_id")
            nomes = {c.get("wa_id"): (c.get("profile") or {}).get("name") for c in v.get("contacts") or []}
            for m in v.get("messages") or []:
                tipo = m.get("type")
                texto = (m.get("text") or {}).get("body") if tipo == "text" else \
                    ((m.get("button") or {}).get("text") or (m.get("interactive") or {}).get("button_reply", {}).get("title")
                     or f"[mensagem do tipo {tipo}]")
                yield {"identificador": pn, "ref": m.get("from"), "canal_msg_id": m.get("id"),
                       "texto": texto or "", "nome": nomes.get(m.get("from"))}


class WhatsAppCloud:
    nome = "whatsapp_cloud"

    def __init__(self, transporte: httpx.BaseTransport | None = None, base: str | None = None):
        self.transporte, self.base = transporte, base

    def pode_enviar(self, cx, destino: str, conteudo: dict) -> str | None:
        if conteudo.get("modelo"):
            return None  # modelo aprovado pela Meta pode sair fora da janela
        r = cx.execute("""select max(m.em) as ultima from imob.mensagem m join imob.conversa c on c.id = m.conversa_id
                          join imob.contato k on k.id = c.contato_id
                          where k.telefone = %s and m.direcao = 'entrada' and c.canal = 'whatsapp_cloud'""",
                       (destino,)).fetchone()
        dentro = cx.execute("select %s::timestamptz > now() - interval '24 hours' as ok", (r["ultima"],)).fetchone()["ok"] \
            if r["ultima"] else False
        return None if dentro else "fora_da_janela_24h"

    def enviar(self, destino: str, conteudo: dict, chave: str, empresa_id=None) -> str:
        with db.empresa(empresa_id) as cx:
            cred = credenciais.ler(cx, self.nome)
        if not cred or not cred[0]:
            raise NaoEnviado("WhatsApp oficial sem credencial configurada")
        token, _cfg, phone_number_id = cred
        base = self.base or env("WHATSAPP_API_BASE")
        corpo = {"messaging_product": "whatsapp", "to": destino, "type": "text",
                 "text": {"preview_url": True, "body": conteudo["texto"][:4096]}}
        try:
            with httpx.Client(transport=self.transporte, timeout=15) as cli:
                r = cli.post(f"{base}/{phone_number_id}/messages", json=corpo,
                             headers={"Authorization": f"Bearer {token}"})
        except (httpx.ConnectError, httpx.ConnectTimeout) as e:  # não chegou a conectar: não saiu
            raise NaoEnviado(f"conexão recusada: {type(e).__name__}")
        if r.status_code in (400, 401, 403, 404):
            raise NaoEnviado(f"recusado pela Meta: HTTP {r.status_code}")  # não saiu; repetir não ajuda, mas não duplica
        if r.status_code == 429 or r.status_code >= 500:  # o servidor respondeu que falhou: reenviar é seguro (revisão T1.13)
            raise NaoEnviado(f"Meta HTTP {r.status_code}")
        if r.status_code >= 400:
            raise RuntimeError(f"Meta HTTP {r.status_code}")
        return (r.json().get("messages") or [{}])[0].get("id", "sem-id")

    def ja_enviado(self, chave: str):
        return None  # a Cloud API não permite consultar por chave nossa
