"""Autonomia AL1–AL5 por empresa × automação, com teto por tipo de ação definido no CÓDIGO.

AL1 rascunho (não executa) · AL2 sugere ao humano · AL3 sombra (registra, não executa) ·
AL4 executa após aprovação humana · AL5 executa sozinha, auditada.

Regras duras:
- Ação financeira, contratual, de crédito ou alteração cadastral nunca passa de AL4, mesmo que o banco
  diga 5 (o teto é aplicado na execução, não só na configuração).
- Versão nova (modelo, instruções, regra) só roda em sombra enquanto estiver em quarentena.
- Toda decisão (aprovar/rejeitar) registra autor e fica na trilha.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Callable

import psycopg


class AutonomiaErro(Exception):
    pass


TETO_POR_TIPO = {"comunicacao": 5, "agenda": 5, "financeiro": 4, "contratual": 4, "credito": 4, "cadastral": 4}


@dataclass(frozen=True)
class Automacao:
    id: str
    tipo: str
    padrao: int = 4  # toda automação nova começa com validação humana

    @property
    def teto(self) -> int:
        return TETO_POR_TIPO[self.tipo]


AUTOMACOES: dict[str, Automacao] = {}
EFEITOS: dict[str, Callable[[psycopg.Connection, Any, dict], Any]] = {}


def registrar(a: Automacao, efeito: Callable[[psycopg.Connection, Any, dict], Any]) -> None:
    if a.tipo not in TETO_POR_TIPO:
        raise AutonomiaErro(f"tipo de ação desconhecido: {a.tipo}")
    AUTOMACOES[a.id] = a
    EFEITOS[a.id] = efeito


def _auto(automacao: str) -> Automacao:
    if automacao not in AUTOMACOES:
        raise AutonomiaErro(f"automação não registrada: {automacao}")
    return AUTOMACOES[automacao]


def nivel_efetivo(cx: psycopg.Connection, automacao: str) -> int:
    a = _auto(automacao)
    r = cx.execute("select nivel from imob.autonomia where automacao=%s", (automacao,)).fetchone()
    return min(r["nivel"] if r else a.padrao, a.teto)


def definir_nivel(cx: psycopg.Connection, empresa_id, automacao: str, nivel: int, autor: str) -> None:
    a = _auto(automacao)
    if not 1 <= nivel <= 5:
        raise AutonomiaErro("nível fora de 1..5")
    if nivel > a.teto:
        raise AutonomiaErro(f"{automacao} ({a.tipo}) tem teto AL{a.teto}")
    cx.execute("""insert into imob.autonomia(empresa_id,automacao,nivel,alterado_por) values (%s,%s,%s,%s)
                  on conflict (empresa_id,automacao) do update set nivel=excluded.nivel, versao=imob.autonomia.versao+1,
                  alterado_por=excluded.alterado_por, alterado_em=now()""", (empresa_id, automacao, nivel, autor))
    cx.execute("select imob.auditar(%s,%s,'autonomia.definir',%s,%s::jsonb)",
               (empresa_id, autor, automacao, json.dumps({"nivel": nivel})))


def iniciar_quarentena(cx: psycopg.Connection, empresa_id, automacao: str, versao: str, motivo: str, autor: str) -> None:
    _auto(automacao)
    cx.execute("""insert into imob.quarentena(empresa_id,automacao,versao,motivo,iniciada_por) values (%s,%s,%s,%s,%s)""",
               (empresa_id, automacao, versao, motivo, autor))
    cx.execute("select imob.auditar(%s,%s,'quarentena.iniciar',%s,%s::jsonb)",
               (empresa_id, autor, automacao, json.dumps({"versao": versao, "motivo": motivo})))


def decidir_quarentena(cx: psycopg.Connection, empresa_id, automacao: str, versao: str, liberar: bool, autor: str) -> None:
    cur = cx.execute("""update imob.quarentena set estado=%s, decidida_por=%s, decidida_em=now()
                        where automacao=%s and versao=%s and estado='ativa'""",
                     ("liberada" if liberar else "descartada", autor, automacao, versao))
    if cur.rowcount != 1:
        raise AutonomiaErro("quarentena inexistente ou já decidida")
    cx.execute("select imob.auditar(%s,%s,%s,%s,%s::jsonb)",
               (empresa_id, autor, "quarentena.liberar" if liberar else "quarentena.descartar", automacao,
                json.dumps({"versao": versao})))


def executar(cx: psycopg.Connection, empresa_id, automacao: str, acao: dict, versao: str = "atual") -> dict:
    """Ponto único por onde uma automação produz efeito. Devolve {'resultado': ..., ...}."""
    _auto(automacao)
    if versao != "atual":
        q = cx.execute("select estado from imob.quarentena where automacao=%s and versao=%s",
                       (automacao, versao)).fetchone()
        if q is None:
            raise AutonomiaErro(f"versão {versao} desconhecida: abrir quarentena antes")
        if q["estado"] == "ativa":
            return _sombra(cx, empresa_id, automacao, versao, acao, "quarentena")
        if q["estado"] == "descartada":
            raise AutonomiaErro(f"versão {versao} descartada")
    nivel = nivel_efetivo(cx, automacao)
    if nivel == 1:
        return {"resultado": "rascunho"}
    if nivel == 3:
        return _sombra(cx, empresa_id, automacao, versao, acao, "AL3")
    if nivel in (2, 4):
        aid = cx.execute("""insert into imob.aprovacao(empresa_id,automacao,acao,sugestao) values (%s,%s,%s,%s)
                            returning id""", (empresa_id, automacao, json.dumps(acao), nivel == 2)).fetchone()["id"]
        return {"resultado": "sugerida" if nivel == 2 else "aguardando_aprovacao", "aprovacao_id": aid}
    efeito = EFEITOS[automacao](cx, empresa_id, acao)
    cx.execute("select imob.auditar(%s,'automacao',%s,%s,%s::jsonb)",
               (empresa_id, f"al5.{automacao}", automacao, json.dumps(acao, default=str)))
    return {"resultado": "executada", "efeito": efeito}


def _sombra(cx, empresa_id, automacao, versao, acao, motivo) -> dict:
    cx.execute("insert into imob.sombra(empresa_id,automacao,versao,acao,motivo) values (%s,%s,%s,%s,%s)",
               (empresa_id, automacao, versao, json.dumps(acao), motivo))
    return {"resultado": "sombra"}


def decidir(cx: psycopg.Connection, empresa_id, aprovacao_id: int, aprovar: bool, autor: str, motivo: str | None = None) -> dict:
    """Aprova (executa o efeito) ou rejeita. Só pedidos pendentes; autor obrigatório."""
    if not autor:
        raise AutonomiaErro("autor obrigatório")
    a = cx.execute("select * from imob.aprovacao where id=%s for update", (aprovacao_id,)).fetchone()
    if a is None:
        raise AutonomiaErro("aprovação inexistente")
    if a["estado"] != "pendente":
        raise AutonomiaErro(f"aprovação já {a['estado']}")
    cx.execute("update imob.aprovacao set estado=%s, decidido_por=%s, decidido_em=now(), motivo=%s where id=%s",
               ("aprovada" if aprovar else "rejeitada", autor, motivo, aprovacao_id))
    cx.execute("select imob.auditar(%s,%s,%s,%s,%s::jsonb)",
               (empresa_id, autor, "aprovacao.aprovar" if aprovar else "aprovacao.rejeitar", a["automacao"],
                json.dumps({"aprovacao_id": aprovacao_id})))
    if not aprovar:
        return {"resultado": "rejeitada"}
    return {"resultado": "executada", "efeito": EFEITOS[a["automacao"]](cx, empresa_id, a["acao"])}
