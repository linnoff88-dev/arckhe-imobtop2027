"""Saída para o mundo (outbox) com efeito único.

Fluxo: quem decide enviar grava em `saida` (chave única por empresa) e enfileira `saida.enviar`.
O manipulador marca 'enviando' ANTES de chamar o canal e 'enviada' depois. Se o worker morrer entre os
dois, a retentativa encontra 'enviando' (resultado incerto) e:
  - pergunta ao canal se aquela chave já saiu (`ja_enviado`) → se sim, só marca 'enviada';
  - se o canal não sabe dizer (None) → NÃO reenvia: marca 'falhou' com 'resultado_incerto' e alerta humano.
Preferimos não duplicar mensagem ao cliente a arriscar spam.
"""
from __future__ import annotations

import json
from typing import Protocol

import psycopg

from .fila import Tarefa, enfileirar, manipulador


class Canal(Protocol):
    nome: str

    def enviar(self, destino: str, conteudo: dict, chave: str, empresa_id=None) -> str: ...  # devolve recibo
    def ja_enviado(self, chave: str) -> bool | None: ...


class NaoEnviado(Exception):
    """O canal garante que a mensagem NÃO saiu (ex.: conexão recusada): pode reenviar sem risco."""


CANAIS: dict[str, Canal] = {}


def registrar_canal(c: Canal) -> None:
    CANAIS[c.nome] = c


def agendar_envio(cx: psycopg.Connection, empresa_id, chave: str, canal: str, destino: str, conteudo: dict) -> int:
    """Grava a saída (idempotente pela chave) e enfileira o envio. Conexão no contexto da empresa."""
    cx.execute("""insert into imob.saida(empresa_id,chave,canal,destino,conteudo) values (%s,%s,%s,%s,%s)
                  on conflict (empresa_id,chave) do nothing""",
               (empresa_id, chave, canal, destino, json.dumps(conteudo)))
    sid = cx.execute("select id from imob.saida where chave=%s", (chave,)).fetchone()["id"]
    enfileirar(cx, empresa_id, "saida.enviar", chave, {"saida_id": sid}, max_tentativas=6, tempo_limite_s=30)
    return sid


@manipulador("saida.enviar")
def enviar(cx: psycopg.Connection, t: Tarefa) -> None:
    from modulos.nucleo import db

    # 1) Decide e marca 'enviando' numa transação própria, já gravada: sobrevive à morte do worker.
    with db.empresa(t.empresa_id) as c1:
        s = c1.execute("select * from imob.saida where id=%s for update", (t.payload["saida_id"],)).fetchone()
        if s is None or s["estado"] in ("enviada", "bloqueada"):
            return
        canal = CANAIS.get(s["canal"])
        if canal is None:
            raise LookupError(f"canal não registrado: {s['canal']}")
        incerto = s["estado"] == "enviando"
        # O canal pode recusar ANTES de enviar (ex.: WhatsApp oficial fora da janela de 24 h): bloqueia, sem retentar.
        recusa = canal.pode_enviar(c1, s["destino"], s["conteudo"]) if hasattr(canal, "pode_enviar") and not incerto else None
        if recusa:
            c1.execute("update imob.saida set estado='bloqueada', recibo=%s where id=%s", (recusa, s["id"]))
            c1.execute("""insert into imob.alerta(empresa_id,nivel,origem,mensagem,referencia)
                          values (%s,'aviso','saida',%s,%s)""", (t.empresa_id, f"envio bloqueado: {recusa}", f"saida:{s['id']}"))
            return
        if not incerto:
            c1.execute("update imob.saida set estado='enviando' where id=%s", (s["id"],))
    if incerto:
        saiu = canal.ja_enviado(s["chave"])
        if saiu:
            cx.execute("update imob.saida set estado='enviada', enviada_em=now(), recibo=coalesce(recibo,'confirmado') where id=%s", (s["id"],))
        elif saiu is None:
            cx.execute("update imob.saida set estado='falhou', recibo='resultado_incerto' where id=%s", (s["id"],))
            cx.execute("""insert into imob.alerta(empresa_id,nivel,origem,mensagem,referencia)
                          values (%s,'aviso','saida','envio com resultado incerto: conferir antes de reenviar',%s)""",
                       (t.empresa_id, f"saida:{s['id']}"))
            return
        if saiu:
            return
    # 2) Envia e 3) confirma.
    try:
        recibo = canal.enviar(s["destino"], s["conteudo"], s["chave"], empresa_id=t.empresa_id)
    except NaoEnviado:
        with db.empresa(t.empresa_id) as c2:
            c2.execute("update imob.saida set estado='pendente' where id=%s", (s["id"],))
        raise
    cx.execute("update imob.saida set estado='enviada', enviada_em=now(), recibo=%s where id=%s", (recibo, s["id"]))
