"""Fila persistente no Postgres e worker.

- `enfileirar`: idempotente por (empresa, tipo, chave). Repetir não cria segunda tarefa.
- `processar_uma`: pega a próxima tarefa de qualquer empresa (fila_pegar, SKIP LOCKED) e roda o
  manipulador DENTRO do contexto da empresa da tarefa. Erro → nova tentativa com espera crescente;
  passou do teto → fila morta + alerta. Nunca há ciclo infinito: o teto vem da própria tarefa.
- O varredor (`modulos.vigia.vigia`) devolve à fila tarefas cujo worker morreu.
"""
from __future__ import annotations

import json
import re
import logging
import os
import socket
import traceback
from dataclasses import dataclass
from typing import Any, Callable
from uuid import UUID

import psycopg

from modulos.nucleo import db

log = logging.getLogger("fila")
MANIPULADORES: dict[str, Callable[[psycopg.Connection, "Tarefa"], Any]] = {}
ESPERA_MAX_S = 15 * 60


_SEGREDOS = [
    (re.compile(r"bot\d+:[A-Za-z0-9_-]+"), "bot***"),                                  # token do Telegram na URL
    (re.compile(r"(?i)((?:token|secret|senha|password|api[_-]?key|access_token)=)[^&\s'\"]+"), r"\1***"),
    (re.compile(r"(?i)(authorization:?\s*bearer\s+)\S+"), r"\1***"),
]


def limpar(txt: str) -> str:
    """Tira credenciais conhecidas de texto de erro antes de ir para log ou banco."""
    for padrao, troca in _SEGREDOS:
        txt = padrao.sub(troca, txt)
    return txt


@dataclass
class Tarefa:
    id: int
    empresa_id: UUID
    tipo: str
    chave: str
    payload: dict
    tentativas: int


def manipulador(tipo: str):
    def reg(fn):
        MANIPULADORES[tipo] = fn
        return fn
    return reg


def enfileirar(cx: psycopg.Connection, empresa_id, tipo: str, chave: str, payload: dict | None = None,
               max_tentativas: int = 5, tempo_limite_s: int = 60, atraso_s: int = 0) -> int:
    """Precisa de conexão já no contexto da empresa (db.empresa). Devolve o id (novo ou existente)."""
    r = cx.execute("""insert into imob.tarefa(empresa_id,tipo,chave,payload,max_tentativas,tempo_limite_s,proxima_em)
                      values (%s,%s,%s,%s,%s,%s, now() + make_interval(secs => %s))
                      on conflict (empresa_id,tipo,chave) do nothing returning id""",
                   (empresa_id, tipo, chave, json.dumps(payload or {}), max_tentativas, tempo_limite_s, atraso_s)).fetchone()
    if r:
        return r["id"]
    return cx.execute("select id from imob.tarefa where empresa_id=%s and tipo=%s and chave=%s",
                      (empresa_id, tipo, chave)).fetchone()["id"]


def espera_s(tentativas: int) -> int:
    return min(2 ** tentativas, ESPERA_MAX_S)


def nome_worker() -> str:
    return f"{socket.gethostname()}:{os.getpid()}"


def bater(cx: psycopg.Connection, tarefa_id: int) -> None:
    """Manipulador longo chama isto para provar que está vivo."""
    cx.execute("update imob.tarefa set batimento_em = now() where id = %s", (tarefa_id,))


def processar_uma(tipos: list[str] | None = None, worker: str | None = None) -> str | None:
    """Processa no máximo uma tarefa. Devolve 'feita' | 'retentar' | 'morta' | None (fila vazia)."""
    with db.sistema() as cx:
        r = cx.execute("select * from imob.fila_pegar(%s, %s)", (worker or nome_worker(), tipos)).fetchone()
    if not r:
        return None
    t = Tarefa(r["id"], r["empresa_id"], r["tipo"], r["chave"], r["payload"] or {}, r["tentativas"])
    fn = MANIPULADORES.get(t.tipo)
    try:
        if fn is None:
            raise LookupError(f"sem manipulador para {t.tipo}")
        with db.empresa(t.empresa_id) as cx:
            fn(cx, t)
            cx.execute("update imob.tarefa set estado='feita', feita_em=now(), erro=null where id=%s", (t.id,))
        return "feita"
    except Exception as e:  # noqa: BLE001 — qualquer erro do manipulador vira retentativa controlada
        erro = limpar(f"{type(e).__name__}: {e}")[:1000]
        log.warning("tarefa %s (%s) falhou: %s", t.id, t.tipo, erro)
        with db.empresa(t.empresa_id) as cx:
            lim = cx.execute("select max_tentativas from imob.tarefa where id=%s", (t.id,)).fetchone()["max_tentativas"]
            if t.tentativas >= lim:
                cx.execute("update imob.tarefa set estado='morta', erro=%s where id=%s", (erro, t.id))
                cx.execute("""insert into imob.tarefa_morta(empresa_id,tarefa_id,tipo,erro,tentativas)
                              values (%s,%s,%s,%s,%s)""", (t.empresa_id, t.id, t.tipo, erro, t.tentativas))
                cx.execute("""insert into imob.alerta(empresa_id,nivel,origem,mensagem,referencia)
                              values (%s,'critico','fila',%s,%s)""",
                           (t.empresa_id, f"tarefa morta: {t.tipo}", f"tarefa:{t.id}"))
                return "morta"
            cx.execute("""update imob.tarefa set estado='pendente', worker=null, erro=%s,
                          proxima_em = now() + make_interval(secs => %s) where id=%s""",
                       (erro + "\n" + limpar(traceback.format_exc())[-500:], espera_s(t.tentativas), t.id))
        return "retentar"


def rodar(tipos: list[str] | None = None, parar: Callable[[], bool] = lambda: False, ocioso_s: float = 0.5) -> None:
    import time
    w = nome_worker()
    while not parar():
        if processar_uma(tipos, w) is None:
            time.sleep(ocioso_s)
