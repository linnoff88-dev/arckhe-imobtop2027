"""Telegram da equipe (Bot API): avisa o corretor de lead novo e de conversa passada a humano, com botão
"Assumir". Um bot por empresa (canal_config canal='telegram': identificador = nome do bot, segredo = token).
Estado: IMPLEMENTADO e TESTADO contra servidor simulado; validação real precisa de um bot criado pela imobiliária."""
from __future__ import annotations

import hashlib
import hmac

import httpx

from modulos.nucleo import db
from modulos.vigia.saida import NaoEnviado

from . import credenciais

API = "https://api.telegram.org"


class Telegram:
    nome = "telegram"

    def __init__(self, transporte: httpx.BaseTransport | None = None, base: str = API):
        self.transporte, self.base = transporte, base

    def enviar(self, destino: str, conteudo: dict, chave: str, empresa_id=None) -> str:
        with db.empresa(empresa_id) as cx:
            cred = credenciais.ler(cx, self.nome)
        if not cred or not cred[0]:
            raise NaoEnviado("Telegram sem bot configurado")
        token = cred[0]
        corpo = {"chat_id": destino, "text": conteudo["texto"][:4000], "disable_web_page_preview": True}
        if conteudo.get("conversa_id"):
            corpo["reply_markup"] = {"inline_keyboard": [[{"text": "Assumir conversa",
                                                           "callback_data": f"assumir:{conteudo['conversa_id']}"}]]}
        try:
            with httpx.Client(transport=self.transporte, timeout=15) as cli:
                r = cli.post(f"{self.base}/bot{token}/sendMessage", json=corpo)
        except (httpx.ConnectError, httpx.ConnectTimeout) as e:  # não chegou a conectar: não saiu
            raise NaoEnviado(f"conexão recusada: {type(e).__name__}")
        if r.status_code in (400, 401, 403, 404):
            raise NaoEnviado(f"recusado pelo Telegram: HTTP {r.status_code}")
        if r.status_code == 429 or r.status_code >= 500:  # o servidor respondeu que falhou: reenviar é seguro (revisão T1.13)
            raise NaoEnviado(f"Telegram HTTP {r.status_code}")
        if r.status_code >= 400:
            raise RuntimeError(f"Telegram HTTP {r.status_code}")
        return str(r.json().get("result", {}).get("message_id", "sem-id"))

    def ja_enviado(self, chave: str):
        return None


def segredo_webhook(bot: str) -> str:
    """Segredo do webhook (X-Telegram-Bot-Api-Secret-Token) derivado da CHAVE_CREDENCIAIS e do nome do bot.
    Não é guardado em lugar nenhum: quem registra o webhook (setWebhook secret_token) calcula com esta função."""
    from modulos.nucleo.config import env
    return hmac.new(env("CHAVE_CREDENCIAIS").encode(), f"tg-webhook:{bot}".encode(), hashlib.sha256).hexdigest()[:48]


def segredo_webhook_ok(recebido: str | None, bot: str) -> bool:
    return bool(recebido) and hmac.compare_digest(recebido, segredo_webhook(bot))
