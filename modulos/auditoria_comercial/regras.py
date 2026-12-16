"""Auditor comercial por regras (independente do atendente; não usa modelo; não altera dado nem regra).
Roda com o papel imob_auditor (só lê e grava achados). Cada achado tem evidência navegável (C7.02).

Regras (limites em empresa.config.auditoria, com padrão):
- lead_sem_resposta: cliente escreveu e ninguém respondeu há mais de N min (padrão 15)
- primeira_resposta_lenta: primeira resposta da conversa demorou mais de N min (padrão 5)
- visita_sem_confirmacao: visita nas próximas 24 h ainda não confirmada
- oportunidade_parada: lead aberto sem movimento há mais de N dias (padrão 7)
- tarefa_morta: tarefa que morreu nas últimas 24 h
- duvida_sem_resposta: dúvida registrada pela IA aberta há mais de N horas (padrão 24)
- humano_sem_resposta: conversa com humano, cliente esperando há mais de N min (padrão 30)
"""
from __future__ import annotations

import datetime as dt

from modulos.nucleo import db

PADRAO = {"lead_sem_resposta_min": 15, "primeira_resposta_min": 5, "parada_dias": 7, "duvida_horas": 24,
          "humano_sem_resposta_min": 30}

REGRAS = {
    "lead_sem_resposta": ("alta", """
        select 'conversa:' || c.id as ref, format('cliente escreveu às %%s e não teve resposta', to_char(c.ultima_entrada_em at time zone 'America/Sao_Paulo', 'DD/MM HH24:MI')) as ev
        from imob.conversa c where c.estado = 'ia' and c.ultima_entrada_em is not null
          and (c.ultima_saida_em is null or c.ultima_saida_em < c.ultima_entrada_em)
          and c.ultima_entrada_em < now() - make_interval(mins => %(lead_sem_resposta_min)s)"""),
    "primeira_resposta_lenta": ("media", """
        select 'conversa:' || c.id as ref, format('primeira resposta em %%s min', round(extract(epoch from c.primeira_resposta_em - c.iniciada_em) / 60)) as ev
        from imob.conversa c where c.primeira_resposta_em is not null
          and c.primeira_resposta_em - c.iniciada_em > make_interval(mins => %(primeira_resposta_min)s)
          and c.iniciada_em > now() - interval '1 day'"""),
    "visita_sem_confirmacao": ("media", """
        select 'visita:' || v.id as ref, format('visita de %%s ainda não confirmada', to_char(v.inicio at time zone 'America/Sao_Paulo', 'DD/MM HH24:MI')) as ev
        from imob.visita v where v.estado = 'agendada' and v.inicio between now() and now() + interval '24 hours'"""),
    "oportunidade_parada": ("media", """
        select 'lead:' || l.id as ref, format('etapa %%s sem movimento desde %%s', l.etapa, to_char(l.atualizado_em, 'DD/MM')) as ev
        from imob.lead l where l.etapa not in ('ganho','perdido')
          and l.atualizado_em < now() - make_interval(days => %(parada_dias)s)"""),
    "tarefa_morta": ("alta", """
        select 'tarefa:' || m.tarefa_id as ref, format('%%s morreu após %%s tentativas: %%s', m.tipo, m.tentativas, left(coalesce(m.erro,''), 120)) as ev
        from imob.tarefa_morta m where m.morta_em > now() - interval '24 hours'"""),
    "duvida_sem_resposta": ("media", """
        select 'duvida:' || d.id as ref, format('dúvida aberta: %%s', left(d.pergunta, 120)) as ev
        from imob.duvida d where d.estado = 'aberta' and d.em < now() - make_interval(hours => %(duvida_horas)s)"""),
    "humano_sem_resposta": ("alta", """
        select 'conversa:' || c.id as ref, format('com humano (%%s); cliente esperando desde %%s', coalesce(c.motivo_humano,'-'), to_char(c.ultima_entrada_em at time zone 'America/Sao_Paulo', 'DD/MM HH24:MI')) as ev
        from imob.conversa c where c.estado = 'humano' and c.ultima_entrada_em is not null
          and (c.ultima_saida_em is null or c.ultima_saida_em < c.ultima_entrada_em)
          and c.ultima_entrada_em < now() - make_interval(mins => %(humano_sem_resposta_min)s)"""),
}


def auditar(empresa_id, dia: dt.date | None = None) -> dict[str, int]:
    """Roda todas as regras e grava achados novos do dia. Devolve contagem por regra."""
    dia = dia or dt.date.today()
    cont = {}
    with db.empresa(empresa_id, papel="auditor") as cx:
        cfg = {**PADRAO, **(cx.execute("select config->'auditoria' as a from imob.empresa").fetchone()["a"] or {})}
        for regra, (grav, sql) in REGRAS.items():
            achados = cx.execute(sql, cfg).fetchall()
            for a in achados:
                cx.execute("""insert into imob.achado_auditoria(empresa_id,dia,regra,gravidade,referencia,evidencia)
                              values (%s,%s,%s,%s,%s,%s) on conflict do nothing""",
                           (empresa_id, dia, regra, grav, a["ref"], a["ev"]))
            cont[regra] = len(achados)
    return cont


def relatorio(empresa_id, dia: dt.date | None = None) -> str:
    dia = dia or dt.date.today()
    with db.empresa(empresa_id, papel="auditor") as cx:
        nome = cx.execute("select nome from imob.empresa").fetchone()["nome"]
        linhas = cx.execute("""select regra, gravidade, referencia, evidencia from imob.achado_auditoria where dia=%s
                               order by case gravidade when 'alta' then 0 when 'media' then 1 else 2 end, regra, id""",
                            (dia,)).fetchall()
        ind = cx.execute("""select
              (select count(*) from imob.conversa where iniciada_em::date = %(d)s) as conversas,
              (select count(*) from imob.lead where criado_em::date = %(d)s) as leads,
              (select count(*) from imob.visita where criado_em::date = %(d)s) as visitas,
              (select round(avg(extract(epoch from primeira_resposta_em - iniciada_em))) from imob.conversa
                 where iniciada_em::date = %(d)s and primeira_resposta_em is not null) as resp_s,
              (select coalesce(sum(custo_centavos),0) from imob.uso_modelo where criado_em::date = %(d)s) as custo""",
                         {"d": dia}).fetchone()
    out = [f"# Auditoria comercial — {nome} — {dia:%d/%m/%Y}", "",
           f"Conversas: {ind['conversas']} · Leads: {ind['leads']} · Visitas agendadas: {ind['visitas']} · "
           f"Primeira resposta média: {ind['resp_s'] if ind['resp_s'] is not None else '-'} s · "
           f"Custo de IA: R$ {ind['custo'] / 100:.2f}", ""]
    if not linhas:
        out.append("Nenhum achado.")
    for l in linhas:
        out.append(f"- [{l['gravidade']}] {l['regra']}: {l['evidencia']} ({l['referencia']})")
    return "\n".join(out)


# ------------------------------------------------------------------ execução diária (worker)
from modulos.vigia.fila import Tarefa, enfileirar, manipulador  # noqa: E402


@manipulador("auditoria.diaria")
def _diaria(cx, t: Tarefa) -> None:
    dia = dt.date.fromisoformat(t.payload["dia"])
    cont = auditar(t.empresa_id, dia)
    total = sum(cont.values())
    cx.execute("""insert into imob.alerta(empresa_id,nivel,origem,mensagem,referencia) values (%s,%s,'auditoria',%s,%s)""",
               (t.empresa_id, "aviso" if total else "info", f"auditoria de {dia:%d/%m}: {total} achados",
                f"auditoria:{dia.isoformat()}"))


def agendar_diaria(dia: dt.date | None = None) -> int:
    """Enfileira a auditoria do dia para cada empresa ativa (idempotente pela chave = dia)."""
    dia = dia or dt.date.today()
    with db.sistema() as cx:
        empresas = [r["empresas_ativas"] for r in cx.execute("select imob.empresas_ativas()")]
    for eid in empresas:
        with db.empresa(eid) as cx:
            enfileirar(cx, eid, "auditoria.diaria", dia.isoformat(), {"dia": dia.isoformat()}, max_tentativas=3, tempo_limite_s=300)
    return len(empresas)
