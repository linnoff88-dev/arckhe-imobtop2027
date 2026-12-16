"""Rotas das telas do painel da imobiliária. Corretor só vê os próprios leads/conversas/visitas;
gestor e dono veem tudo da empresa. Todo número vem do banco (C8.01)."""
from __future__ import annotations

import datetime as dt
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from modulos.agenda import servicos as ag
from modulos.atendimento import orquestrador as orq
from modulos.auditoria_comercial import regras as auditoria
from modulos.autonomia import autonomia as au
from modulos.crm import servicos as crm
from modulos.nucleo import db
from modulos.nucleo.auth import Contexto
from modulos.nucleo.modulos import acesso

r = APIRouter(tags=["painel"])


def _escopo(ctx: Contexto, alias_lead: str = "l") -> tuple[str, list]:
    """Filtro SQL: corretor só enxerga leads atribuídos a ele."""
    if ctx.papel == "corretor":
        return (f" and {alias_lead}.corretor_id in (select id from imob.corretor where usuario_id = %s)", [ctx.usuario_id])
    return "", []


def _lead_visivel(cx, ctx: Contexto, lead_id) -> None:
    f, a = _escopo(ctx)
    if not cx.execute(f"select 1 from imob.lead l where l.id = %s{f}", [lead_id, *a]).fetchone():
        raise HTTPException(404, "nao_encontrado")


# ------------------------------------------------------------------ resumo
@r.get("/painel/resumo")
def resumo(ctx: Contexto = Depends(acesso("nucleo", "leitura"))):
    with db.empresa(ctx.empresa_id) as cx:
        return cx.execute("""select
          (select count(*) from imob.conversa where iniciada_em >= current_date) as conversas_hoje,
          (select count(*) from imob.conversa where estado = 'humano') as conversas_com_humano,
          (select count(*) from imob.lead where etapa not in ('ganho','perdido')) as leads_abertos,
          (select count(*) from imob.lead where criado_em >= current_date) as leads_hoje,
          (select count(*) from imob.visita where estado in ('agendada','confirmada') and inicio >= now()) as visitas_proximas,
          (select round(avg(extract(epoch from primeira_resposta_em - iniciada_em))) from imob.conversa
             where primeira_resposta_em is not null and iniciada_em >= current_date - 7) as primeira_resposta_s_7d,
          (select coalesce(sum(custo_centavos), 0) from imob.uso_modelo where criado_em >= current_date) as custo_hoje_centavos,
          (select count(*) from imob.aprovacao where estado = 'pendente') as aprovacoes_pendentes,
          (select count(*) from imob.achado_auditoria where dia = current_date) as achados_hoje,
          (select count(*) from imob.imovel where status = 'disponivel') as imoveis_disponiveis,
          (select count(*) from imob.duvida where estado = 'aberta') as duvidas_abertas""").fetchone()


# ------------------------------------------------------------------ conversas
@r.get("/conversas")
def conversas(estado: str | None = None, ctx: Contexto = Depends(acesso("atendimento", "corretor"))):
    f, a = _escopo(ctx)
    cond = " and c.estado = %s" if estado else ""
    with db.empresa(ctx.empresa_id) as cx:
        return cx.execute(f"""select c.id, c.canal, c.estado, c.motivo_humano, c.ultima_entrada_em, c.ultima_saida_em,
                                     c.iniciada_em, c.turnos, c.gasto_centavos, k.nome as cliente, l.etapa, l.id as lead_id,
                                     (select texto from imob.mensagem m where m.conversa_id = c.id order by id desc limit 1) as ultima
                              from imob.conversa c join imob.contato k on k.id = c.contato_id join imob.lead l on l.id = c.lead_id
                              where true{cond}{f} order by greatest(c.ultima_entrada_em, c.ultima_saida_em) desc nulls last limit 200""",
                          ([estado] if estado else []) + a).fetchall()


@r.get("/conversas/{cid}")
def conversa(cid: UUID, ctx: Contexto = Depends(acesso("atendimento", "corretor"))):
    with db.empresa(ctx.empresa_id) as cx:
        c = cx.execute("""select c.*, k.nome as cliente, k.telefone, k.descadastrado from imob.conversa c
                          join imob.contato k on k.id = c.contato_id where c.id = %s""", (cid,)).fetchone()
        if not c:
            raise HTTPException(404, "nao_encontrado")
        _lead_visivel(cx, ctx, c["lead_id"])
        msgs = cx.execute("select id, direcao, autor, texto, validacao, em from imob.mensagem where conversa_id=%s order by id", (cid,)).fetchall()
        nec = cx.execute("select * from imob.necessidade where lead_id=%s", (c["lead_id"],)).fetchone()
        recs = cx.execute("""select i.codigo, i.titulo, i.bairro, i.preco_venda, i.preco_aluguel, i.status from imob.recomendacao r
                             join imob.imovel i on i.id = r.imovel_id where r.lead_id=%s order by r.id""", (c["lead_id"],)).fetchall()
    return {"conversa": c, "mensagens": msgs, "necessidade": nec, "recomendacoes": recs}


class Texto(BaseModel):
    texto: str = Field(min_length=1, max_length=4000)


@r.post("/conversas/{cid}/assumir")
def assumir(cid: UUID, ctx: Contexto = Depends(acesso("atendimento", "corretor"))):
    with db.empresa(ctx.empresa_id) as cx:
        c = cx.execute("select lead_id from imob.conversa where id=%s", (cid,)).fetchone() or {}
        _lead_visivel(cx, ctx, c.get("lead_id"))
        orq.assumir(cx, ctx.empresa_id, cid, ctx.usuario_id)
        cx.execute("select imob.auditar(%s,%s,'conversa.assumir',%s)", (ctx.empresa_id, ctx.ator, str(cid)))
    return {"ok": True}


@r.post("/conversas/{cid}/devolver")
def devolver(cid: UUID, ctx: Contexto = Depends(acesso("atendimento", "corretor"))):
    with db.empresa(ctx.empresa_id) as cx:
        c = cx.execute("select lead_id from imob.conversa where id=%s", (cid,)).fetchone() or {}
        _lead_visivel(cx, ctx, c.get("lead_id"))
        orq.devolver_ia(cx, ctx.empresa_id, cid)
        cx.execute("select imob.auditar(%s,%s,'conversa.devolver',%s)", (ctx.empresa_id, ctx.ator, str(cid)))
    return {"ok": True}


@r.post("/conversas/{cid}/mensagens", status_code=201)
def enviar(cid: UUID, t: Texto, ctx: Contexto = Depends(acesso("atendimento", "corretor"))):
    with db.empresa(ctx.empresa_id) as cx:
        c = cx.execute("select lead_id, estado, contato_id from imob.conversa where id=%s", (cid,)).fetchone() or {}
        _lead_visivel(cx, ctx, c.get("lead_id"))
        if c["estado"] != "humano":
            raise HTTPException(409, "assuma_a_conversa_antes")
        if not crm.pode_contatar(cx, c["contato_id"]):
            raise HTTPException(409, "contato_descadastrado")
        mid = orq.enviar_humano(cx, ctx.empresa_id, cid, t.texto, ctx.ator)
    return {"id": mid}


# ------------------------------------------------------------------ envios com resultado incerto
@r.get("/saidas/incertas")
def saidas_incertas(ctx: Contexto = Depends(acesso("atendimento", "gestor"))):
    """Envios em que o canal não confirmou se a mensagem saiu (ex.: o servidor demorou e não respondeu).
    A equipe confere com o cliente ou no aparelho e decide reenviar ou descartar."""
    with db.empresa(ctx.empresa_id) as cx:
        return cx.execute("""select id, canal, destino, conteudo->>'texto' as texto, criado_em from imob.saida
                             where estado='falhou' and recibo='resultado_incerto' order by id desc limit 100""").fetchall()


@r.post("/saidas/{sid}/reenviar")
def reenviar(sid: int, ctx: Contexto = Depends(acesso("atendimento", "gestor"))):
    from modulos.vigia.fila import enfileirar
    with db.empresa(ctx.empresa_id) as cx:
        s = cx.execute("""update imob.saida set estado='pendente', recibo=null
                          where id=%s and estado='falhou' and recibo='resultado_incerto' returning chave""", (sid,)).fetchone()
        if s is None:
            raise HTTPException(404, "saida_nao_incerta")
        n = cx.execute("select count(*) as n from imob.auditoria where acao='saida.reenviar' and alvo=%s", (str(sid),)).fetchone()["n"]
        enfileirar(cx, ctx.empresa_id, "saida.enviar", f"{s['chave']}:reenvio:{n + 1}", {"saida_id": sid},
                   max_tentativas=6, tempo_limite_s=30)
        cx.execute("select imob.auditar(%s,%s,'saida.reenviar',%s)", (ctx.empresa_id, ctx.ator, str(sid)))
    return {"ok": True}


# ------------------------------------------------------------------ leads
@r.get("/leads")
def leads(etapa: str | None = None, ctx: Contexto = Depends(acesso("crm", "corretor"))):
    f, a = _escopo(ctx)
    cond = " and l.etapa = %s" if etapa else ""
    with db.empresa(ctx.empresa_id) as cx:
        return cx.execute(f"""select l.id, l.etapa, l.origem, l.criado_em, l.atualizado_em, l.primeira_resposta_em,
                                     k.nome as cliente, k.telefone, co.nome as corretor, n.finalidade, n.bairros, n.preco_max, n.quartos_min
                              from imob.lead l join imob.contato k on k.id = l.contato_id
                              left join imob.corretor co on co.id = l.corretor_id left join imob.necessidade n on n.lead_id = l.id
                              where true{cond}{f} order by l.atualizado_em desc limit 300""",
                          ([etapa] if etapa else []) + a).fetchall()


@r.get("/leads/{lid}")
def lead(lid: UUID, ctx: Contexto = Depends(acesso("crm", "corretor"))):
    with db.empresa(ctx.empresa_id) as cx:
        _lead_visivel(cx, ctx, lid)
        l = cx.execute("""select l.*, k.nome as cliente, k.telefone, co.nome as corretor from imob.lead l
                          join imob.contato k on k.id=l.contato_id left join imob.corretor co on co.id=l.corretor_id where l.id=%s""", (lid,)).fetchone()
        ev = cx.execute("select tipo, detalhe, autor, em from imob.lead_evento where lead_id=%s order by id", (lid,)).fetchall()
        vis = cx.execute("""select v.id, v.inicio, v.estado, i.codigo, i.titulo from imob.visita v join imob.imovel i on i.id=v.imovel_id
                            where v.lead_id=%s order by v.inicio""", (lid,)).fetchall()
        conv = cx.execute("select id from imob.conversa where lead_id=%s order by iniciada_em desc limit 1", (lid,)).fetchone()
    return {"lead": l, "eventos": ev, "visitas": vis, "conversa_id": conv["id"] if conv else None}


class Etapa(BaseModel):
    etapa: str = Field(pattern="^(" + "|".join(crm.ETAPAS) + ")$")
    motivo_perda: str | None = None


class Nota(BaseModel):
    tipo: str = Field(pattern="^(nota|proposta|negociacao)$")
    texto: str = Field(min_length=1, max_length=2000)
    valor: float | None = Field(default=None, gt=0)


@r.patch("/leads/{lid}")
def mudar_etapa(lid: UUID, e: Etapa, ctx: Contexto = Depends(acesso("crm", "corretor"))):
    with db.empresa(ctx.empresa_id) as cx:
        _lead_visivel(cx, ctx, lid)
        try:
            crm.mudar_etapa(cx, ctx.empresa_id, lid, e.etapa, ctx.ator, e.motivo_perda)
        except crm.CrmErro as x:
            raise HTTPException(422, str(x))
    return {"ok": True}


@r.post("/leads/{lid}/eventos", status_code=201)
def nota(lid: UUID, n: Nota, ctx: Contexto = Depends(acesso("crm", "corretor"))):
    with db.empresa(ctx.empresa_id) as cx:
        _lead_visivel(cx, ctx, lid)
        crm.evento(cx, ctx.empresa_id, lid, n.tipo, ctx.ator, {"texto": n.texto, "valor": n.valor})
    return {"ok": True}


# ------------------------------------------------------------------ agenda
@r.get("/agenda")
def agenda(dias: int = 14, ctx: Contexto = Depends(acesso("agenda", "corretor"))):
    f, a = _escopo(ctx)
    with db.empresa(ctx.empresa_id) as cx:
        return cx.execute(f"""select v.id, v.inicio, v.fim, v.estado, v.lembrete_enviado_em, i.codigo, i.titulo, i.bairro,
                                     k.nome as cliente, co.nome as corretor, l.id as lead_id
                              from imob.visita v join imob.lead l on l.id=v.lead_id join imob.contato k on k.id=l.contato_id
                              join imob.imovel i on i.id=v.imovel_id join imob.corretor co on co.id=v.corretor_id
                              where v.inicio >= current_date and v.inicio < current_date + %s{f} order by v.inicio""",
                          [min(dias, 90), *a]).fetchall()


class EstadoVisita(BaseModel):
    estado: str = Field(pattern="^(confirmada|realizada|cancelada|nao_compareceu)$")


@r.post("/visitas/{vid}/estado")
def visita_estado(vid: UUID, e: EstadoVisita, ctx: Contexto = Depends(acesso("agenda", "corretor"))):
    with db.empresa(ctx.empresa_id) as cx:
        v = cx.execute("select lead_id from imob.visita where id=%s", (vid,)).fetchone() or {}
        _lead_visivel(cx, ctx, v.get("lead_id"))
        ag.mudar_estado(cx, ctx.empresa_id, vid, e.estado, ctx.ator)
    return {"ok": True}


# ------------------------------------------------------------------ aprovações e autonomia
@r.get("/aprovacoes")
def aprovacoes(ctx: Contexto = Depends(acesso("nucleo", "gestor"))):
    with db.empresa(ctx.empresa_id) as cx:
        return cx.execute("""select id, automacao, acao, sugestao, pedido_em from imob.aprovacao where estado='pendente'
                             order by pedido_em limit 200""").fetchall()


class Decisao(BaseModel):
    aprovar: bool
    motivo: str | None = None


@r.post("/aprovacoes/{aid}")
def decidir(aid: int, d: Decisao, ctx: Contexto = Depends(acesso("nucleo", "gestor"))):
    with db.empresa(ctx.empresa_id) as cx:
        try:
            return au.decidir(cx, ctx.empresa_id, aid, d.aprovar, ctx.ator, d.motivo)
        except au.AutonomiaErro as e:
            raise HTTPException(409, str(e))


@r.get("/autonomia")
def autonomia(ctx: Contexto = Depends(acesso("nucleo", "gestor"))):
    with db.empresa(ctx.empresa_id) as cx:
        return [{"automacao": a.id, "tipo": a.tipo, "teto": a.teto, "nivel": au.nivel_efetivo(cx, a.id)}
                for a in au.AUTOMACOES.values() if not a.id.startswith("t_")]


class Nivel(BaseModel):
    nivel: int = Field(ge=1, le=5)


@r.put("/autonomia/{automacao}")
def definir(automacao: str, n: Nivel, ctx: Contexto = Depends(acesso("nucleo", "gestor"))):
    with db.empresa(ctx.empresa_id) as cx:
        try:
            au.definir_nivel(cx, ctx.empresa_id, automacao, n.nivel, ctx.ator)
        except au.AutonomiaErro as e:
            raise HTTPException(422, str(e))
    return {"ok": True}


# ------------------------------------------------------------------ consumo
@r.get("/consumo")
def consumo(ctx: Contexto = Depends(acesso("nucleo", "gestor"))):
    with db.empresa(ctx.empresa_id) as cx:
        tot = cx.execute("""select
            coalesce(sum(custo_centavos) filter (where criado_em >= current_date), 0) as hoje_centavos,
            coalesce(sum(custo_centavos) filter (where criado_em >= date_trunc('month', now())), 0) as mes_centavos,
            coalesce(sum(tokens_entrada + tokens_saida) filter (where criado_em >= date_trunc('month', now())), 0) as tokens_mes,
            count(*) filter (where criado_em >= date_trunc('month', now())) as chamadas_mes from imob.uso_modelo""").fetchone()
        por_agente = cx.execute("""select agente, perfil, count(*) as chamadas, sum(custo_centavos) as centavos from imob.uso_modelo
                                   where criado_em >= date_trunc('month', now()) group by 1, 2 order by 4 desc""").fetchall()
        orc = cx.execute("select agente, limite_dia_centavos, limite_mes_centavos from imob.orcamento order by agente").fetchall()
    return {"totais": tot, "por_agente": por_agente, "orcamento": orc}


# ------------------------------------------------------------------ auditoria comercial
@r.get("/achados")
def achados(dia: dt.date | None = None, ctx: Contexto = Depends(acesso("auditoria_comercial", "gestor"))):
    with db.empresa(ctx.empresa_id) as cx:
        return cx.execute("""select regra, gravidade, referencia, evidencia, dia from imob.achado_auditoria where dia = %s
                             order by case gravidade when 'alta' then 0 when 'media' then 1 else 2 end, id""",
                          (dia or dt.date.today(),)).fetchall()


@r.post("/achados/rodar")
def rodar_auditoria(ctx: Contexto = Depends(acesso("auditoria_comercial", "gestor"))):
    return {"por_regra": auditoria.auditar(ctx.empresa_id), "relatorio": auditoria.relatorio(ctx.empresa_id)}


@r.get("/alertas")
def alertas(ctx: Contexto = Depends(acesso("nucleo", "gestor"))):
    with db.empresa(ctx.empresa_id) as cx:
        return cx.execute("select id, nivel, origem, mensagem, referencia, criado_em, visto from imob.alerta order by id desc limit 100").fetchall()
