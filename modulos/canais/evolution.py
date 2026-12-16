"""WhatsApp não oficial via Evolution API (conector Baileys). OPCIONAL: risco de bloqueio do número e fora
das regras do WhatsApp; só para desenvolvimento ou piloto que aceite o risco por escrito (RISCOS.md).
Adaptador multiempresa (instância = canal_config.identificador)."""
from __future__ import annotations

import hmac
import re

import httpx

from modulos.nucleo import db
from modulos.vigia.saida import NaoEnviado

from . import credenciais


def autorizado(apikey_recebida: str | None, apikey_config: str | None) -> bool:
    return bool(apikey_config) and bool(apikey_recebida) and hmac.compare_digest(apikey_recebida, apikey_config)


def extrair(payload: dict) -> dict | None:
    """messages.upsert → mensagem normalizada, ou None (grupo, broadcast, enviada por nós, sem texto)."""
    if not isinstance(payload, dict) or payload.get("event") not in ("messages.upsert", "MESSAGES_UPSERT"):
        return None
    data = payload.get("data") or {}
    key = data.get("key") or {}
    jid = str(key.get("remoteJid") or "")
    if key.get("fromMe") or jid.endswith("@g.us") or "@broadcast" in jid or not jid:
        return None
    if jid.endswith("@lid"):  # identificador oculto: o número real vem em remoteJidAlt/senderPn (Evolution 2.3+)
        jid = next((str(v) for v in (key.get("remoteJidAlt"), key.get("senderPn"), key.get("senderPN")) if v), "")
    numero = re.sub(r"\D", "", jid.split("@")[0])
    if not 12 <= len(numero) <= 15:
        return None
    msg = data.get("message") or {}
    texto = msg.get("conversation") or (msg.get("extendedTextMessage") or {}).get("text")
    if not texto:
        texto = "[mensagem sem texto]"
    return {"identificador": payload.get("instance"), "ref": numero, "canal_msg_id": key.get("id"),
            "texto": texto, "nome": data.get("pushName")}


class Evolution:
    nome = "evolution"

    def __init__(self, transporte: httpx.BaseTransport | None = None):
        self.transporte = transporte

    def enviar(self, destino: str, conteudo: dict, chave: str, empresa_id=None) -> str:
        with db.empresa(empresa_id) as cx:
            cred = credenciais.ler(cx, self.nome)
        if not cred or not cred[0] or not cred[1].get("base"):
            raise NaoEnviado("Evolution sem credencial/base configurada")
        apikey, cfg, instancia = cred
        try:
            with httpx.Client(transport=self.transporte, timeout=15) as cli:
                r = cli.post(f"{cfg['base'].rstrip('/')}/message/sendText/{instancia}",
                             json={"number": destino, "text": conteudo["texto"][:4096]}, headers={"apikey": apikey})
        except (httpx.ConnectError, httpx.ConnectTimeout) as e:  # não chegou a conectar: não saiu
            raise NaoEnviado(f"conexão recusada: {type(e).__name__}")
        if r.status_code in (400, 401, 403, 404):
            raise NaoEnviado(f"recusado pela Evolution: HTTP {r.status_code}")
        if r.status_code == 429 or r.status_code >= 500:  # o servidor respondeu que falhou: reenviar é seguro (revisão T1.13)
            raise NaoEnviado(f"Evolution HTTP {r.status_code}")
        if r.status_code >= 400:
            raise RuntimeError(f"Evolution HTTP {r.status_code}")
        return str(((r.json() or {}).get("key") or {}).get("id", "sem-id"))

    def ja_enviado(self, chave: str):
        return None
