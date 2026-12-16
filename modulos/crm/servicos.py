"""CRM: contato, lead, necessidade, funil, roleta de corretores, eventos e descadastro.
Todas as funções recebem conexão no contexto da empresa."""
from __future__ import annotations

import json
import re

import psycopg

ETAPAS = ("novo", "qualificado", "visita_agendada", "visitou", "proposta", "negociacao", "ganho", "perdido")
PALAVRAS_SAIR = re.compile(r"^\s*(sair|parar|pare|stop|cancelar|descadastrar|n[aã]o quero mais)\s*[.!]*\s*$", re.I)


class CrmErro(Exception):
    pass


def normalizar_telefone(t: str) -> str:
    d = re.sub(r"\D", "", t or "")
    if len(d) in (10, 11):  # DDD + número, sem país
        d = "55" + d
    if not 12 <= len(d) <= 15:
        raise CrmErro(f"telefone inválido: {t!r}")
    return d


def config(cx: psycopg.Connection) -> dict:
    return cx.execute("select config from imob.empresa limit 1").fetchone()["config"]


def evento(cx: psycopg.Connection, empresa_id, lead_id, tipo: str, autor: str, detalhe: dict | None = None) -> None:
    cx.execute("insert into imob.lead_evento(empresa_id,lead_id,tipo,detalhe,autor) values (%s,%s,%s,%s,%s)",
               (empresa_id, lead_id, tipo, json.dumps(detalhe or {}, default=str, ensure_ascii=False), autor))


def contato(cx: psycopg.Connection, empresa_id, *, telefone: str | None = None, nome: str | None = None,
            email: str | None = None, origem: str) -> tuple[dict, bool]:
    """Acha pelo telefone ou cria. Devolve (contato, criado?)."""
    tel = normalizar_telefone(telefone) if telefone else None
    if tel:
        c = cx.execute("select * from imob.contato where telefone=%s", (tel,)).fetchone()
        if c:
            if nome and not c["nome"]:
                cx.execute("update imob.contato set nome=%s where id=%s", (nome, c["id"]))
            return c, False
    c = cx.execute("""insert into imob.contato(empresa_id,nome,telefone,email,origem) values (%s,%s,%s,%s,%s)
                      on conflict (empresa_id,telefone) do update set nome = coalesce(imob.contato.nome, excluded.nome)
                      returning *, (xmax = 0) as criado""", (empresa_id, nome, tel, email, origem)).fetchone()
    return c, bool(c["criado"])


def roleta(cx: psycopg.Connection, regra: str | None = None) -> tuple[dict | None, str]:
    """Escolhe o corretor do próximo lead. Trava as linhas para dois leads simultâneos não pegarem o mesmo."""
    regra = regra or config(cx).get("roleta", "vez")
    if regra == "vez":
        c = cx.execute("""select * from imob.corretor where ativo and recebe_leads
                          order by ultimo_lead_em nulls first, criado_em, id for update skip locked limit 1""").fetchone()
        motivo = f"vez: último lead em {c['ultimo_lead_em'] or 'nunca'}" if c else "nenhum corretor disponível"
    elif regra == "menos_abertos":
        c = cx.execute("""select c.*, (select count(*) from imob.lead l where l.corretor_id=c.id
                                       and l.etapa not in ('ganho','perdido')) as abertos
                          from imob.corretor c where c.ativo and c.recebe_leads
                          order by abertos, c.ultimo_lead_em nulls first, c.id for update of c skip locked limit 1""").fetchone()
        motivo = f"menos abertos: {c['abertos']}" if c else "nenhum corretor disponível"
    else:
        raise CrmErro(f"regra de roleta desconhecida: {regra}")
    if c:
        cx.execute("update imob.corretor set ultimo_lead_em = clock_timestamp() where id=%s", (c["id"],))
    return c, motivo


def lead_aberto(cx: psycopg.Connection, empresa_id, contato_id, origem: str, autor: str = "sistema") -> tuple[dict, bool]:
    """Lead aberto do contato, ou cria um (com roleta). Devolve (lead, criado?)."""
    l = cx.execute("select * from imob.lead where contato_id=%s and etapa not in ('ganho','perdido')", (contato_id,)).fetchone()
    if l:
        return l, False
    corretor, motivo = roleta(cx)
    l = cx.execute("""insert into imob.lead(empresa_id,contato_id,corretor_id,origem,roleta_motivo)
                      values (%s,%s,%s,%s,%s) returning *""",
                   (empresa_id, contato_id, corretor["id"] if corretor else None, origem, motivo)).fetchone()
    cx.execute("insert into imob.necessidade(lead_id,empresa_id) values (%s,%s)", (l["id"], empresa_id))
    evento(cx, empresa_id, l["id"], "criado", autor, {"origem": origem, "roleta": motivo,
                                                      "corretor": corretor["nome"] if corretor else None})
    return l, True


CAMPOS_NECESSIDADE = ("finalidade", "tipos", "cidade", "bairros", "preco_max", "quartos_min", "vagas_min", "observacoes")


def atualizar_necessidade(cx: psycopg.Connection, empresa_id, lead_id, dados: dict, autor: str) -> dict:
    dados = {k: v for k, v in dados.items() if k in CAMPOS_NECESSIDADE and v not in (None, "", [])}
    if dados:
        sets = ", ".join(f"{k} = %s" for k in dados)
        cx.execute(f"update imob.necessidade set {sets}, atualizado_em = now() where lead_id = %s", (*dados.values(), lead_id))
        evento(cx, empresa_id, lead_id, "necessidade", autor, dados)
        l = cx.execute("select etapa from imob.lead where id=%s", (lead_id,)).fetchone()
        if l["etapa"] == "novo":
            mudar_etapa(cx, empresa_id, lead_id, "qualificado", autor)
    return cx.execute("select * from imob.necessidade where lead_id=%s", (lead_id,)).fetchone()


def mudar_etapa(cx: psycopg.Connection, empresa_id, lead_id, etapa: str, autor: str, motivo_perda: str | None = None) -> None:
    if etapa not in ETAPAS:
        raise CrmErro(f"etapa inválida: {etapa}")
    if etapa == "perdido" and not motivo_perda:
        raise CrmErro("lead perdido exige motivo")
    atual = cx.execute("select etapa from imob.lead where id=%s for update", (lead_id,)).fetchone()
    if atual is None:
        raise CrmErro("lead inexistente")
    if atual["etapa"] == etapa:
        return
    cx.execute("update imob.lead set etapa=%s, motivo_perda=%s, atualizado_em=now() where id=%s",
               (etapa, motivo_perda, lead_id))
    evento(cx, empresa_id, lead_id, "etapa", autor, {"de": atual["etapa"], "para": etapa, "motivo": motivo_perda})


def descadastrar(cx: psycopg.Connection, empresa_id, contato_id, origem: str) -> int:
    """Descadastro tem prioridade sobre qualquer automação: marca, registra e bloqueia saídas pendentes."""
    c = cx.execute("select telefone from imob.contato where id=%s", (contato_id,)).fetchone()
    cx.execute("update imob.contato set descadastrado=true, descadastrado_em=now() where id=%s", (contato_id,))
    for fin in ("atendimento", "marketing", "lembretes"):
        cx.execute("""insert into imob.consentimento(empresa_id,contato_id,finalidade,concedido,origem)
                      values (%s,%s,%s,false,%s)""", (empresa_id, contato_id, fin, origem))
    n = 0
    if c and c["telefone"]:
        n = cx.execute("""update imob.saida set estado='bloqueada' where destino=%s and estado in ('pendente','falhou')""",
                       (c["telefone"],)).rowcount
    for l in cx.execute("select id from imob.lead where contato_id=%s", (contato_id,)).fetchall():
        evento(cx, empresa_id, l["id"], "descadastro", origem, {"saidas_bloqueadas": n})
    return n


def pode_contatar(cx: psycopg.Connection, contato_id) -> bool:
    c = cx.execute("select descadastrado from imob.contato where id=%s", (contato_id,)).fetchone()
    return bool(c) and not c["descadastrado"]
