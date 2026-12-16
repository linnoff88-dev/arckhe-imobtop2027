"""Agenda de visitas: horários livres, agendamento sem conflito (garantido no banco), confirmação,
cancelamento e lembrete único que respeita descadastro."""
from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

import psycopg

from modulos.crm import servicos as crm
from modulos.vigia import saida
from modulos.vigia.fila import Tarefa, enfileirar, manipulador


class AgendaErro(Exception):
    pass


class HorarioOcupado(AgendaErro):
    pass


class ImovelIndisponivel(AgendaErro):
    pass


def _fuso(cx) -> ZoneInfo:
    return ZoneInfo(crm.config(cx).get("fuso", "America/Sao_Paulo"))


def horarios_livres(cx: psycopg.Connection, corretor_id, dia: dt.date, duracao_min: int | None = None) -> list[dt.datetime]:
    fz = _fuso(cx)
    dur = dt.timedelta(minutes=duracao_min or crm.config(cx).get("visita_min", 60))
    dow = (dia.weekday() + 1) % 7  # Python: segunda=0; banco: domingo=0
    janelas = cx.execute("select inicio, fim from imob.disponibilidade where corretor_id=%s and dia_semana=%s order by inicio",
                         (corretor_id, dow)).fetchall()
    ocupadas = cx.execute("""select inicio, fim from imob.visita where corretor_id=%s and estado in ('agendada','confirmada')
                             and inicio < %s and fim > %s""",
                          (corretor_id, dt.datetime.combine(dia + dt.timedelta(days=1), dt.time(), fz),
                           dt.datetime.combine(dia, dt.time(), fz))).fetchall()
    agora = dt.datetime.now(fz)
    livres = []
    for j in janelas:
        t = dt.datetime.combine(dia, j["inicio"], fz)
        fim = dt.datetime.combine(dia, j["fim"], fz)
        while t + dur <= fim:
            if t > agora and not any(o["inicio"] < t + dur and o["fim"] > t for o in ocupadas):
                livres.append(t)
            t += dur
    return livres


def agendar(cx: psycopg.Connection, empresa_id, lead_id, imovel_id, inicio: dt.datetime, autor: str,
            corretor_id=None, duracao_min: int | None = None) -> dict:
    if inicio.tzinfo is None:
        raise AgendaErro("horário sem fuso")
    im = cx.execute("select status from imob.imovel where id=%s for share", (imovel_id,)).fetchone()
    if im is None or im["status"] != "disponivel":
        raise ImovelIndisponivel("imóvel não está disponível para visita")
    lead = cx.execute("select * from imob.lead where id=%s", (lead_id,)).fetchone()
    if lead is None:
        raise AgendaErro("lead inexistente")
    corretor_id = corretor_id or lead["corretor_id"]
    if corretor_id is None:
        raise AgendaErro("lead sem corretor")
    dur = dt.timedelta(minutes=duracao_min or crm.config(cx).get("visita_min", 60))
    fz = _fuso(cx)
    local = inicio.astimezone(fz)
    dow = (local.weekday() + 1) % 7
    dentro = cx.execute("""select 1 from imob.disponibilidade where corretor_id=%s and dia_semana=%s
                           and inicio <= %s and fim >= %s""",
                        (corretor_id, dow, local.time(), (local + dur).time())).fetchone()
    if not dentro:
        raise HorarioOcupado("fora do horário do corretor")
    try:
        with cx.transaction():  # savepoint: a violação de exclusão não derruba a transação externa
            v = cx.execute("""insert into imob.visita(empresa_id,lead_id,imovel_id,corretor_id,inicio,fim)
                              values (%s,%s,%s,%s,%s,%s) returning *""",
                           (empresa_id, lead_id, imovel_id, corretor_id, inicio, inicio + dur)).fetchone()
    except psycopg.errors.ExclusionViolation:
        raise HorarioOcupado("corretor já tem visita nesse horário")
    crm.mudar_etapa(cx, empresa_id, lead_id, "visita_agendada", autor)
    crm.evento(cx, empresa_id, lead_id, "visita_agendada", autor, {"visita": str(v["id"]), "inicio": inicio.isoformat()})
    horas = crm.config(cx).get("lembrete_horas", 24)
    atraso = max(0, int((inicio - dt.timedelta(hours=horas) - dt.datetime.now(dt.timezone.utc)).total_seconds()))
    enfileirar(cx, empresa_id, "agenda.lembrete", str(v["id"]), {"visita_id": str(v["id"])}, atraso_s=atraso)
    return v


def mudar_estado(cx: psycopg.Connection, empresa_id, visita_id, estado: str, autor: str) -> None:
    if estado not in ("confirmada", "realizada", "cancelada", "nao_compareceu"):
        raise AgendaErro(f"estado inválido: {estado}")
    v = cx.execute("update imob.visita set estado=%s where id=%s returning lead_id", (estado, visita_id)).fetchone()
    if v is None:
        raise AgendaErro("visita inexistente")
    crm.evento(cx, empresa_id, v["lead_id"], f"visita_{estado}", autor, {"visita": str(visita_id)})
    if estado == "realizada":
        crm.mudar_etapa(cx, empresa_id, v["lead_id"], "visitou", autor)


@manipulador("agenda.lembrete")
def lembrete(cx: psycopg.Connection, t: Tarefa) -> None:
    v = cx.execute("""select v.*, c.id as contato_id, c.telefone, i.titulo, conv.canal
                      from imob.visita v join imob.lead l on l.id=v.lead_id join imob.contato c on c.id=l.contato_id
                      join imob.imovel i on i.id=v.imovel_id
                      left join lateral (select canal from imob.conversa where contato_id=c.id order by iniciada_em desc limit 1) conv on true
                      where v.id=%s""", (t.payload["visita_id"],)).fetchone()
    if v is None or v["estado"] not in ("agendada", "confirmada") or v["lembrete_enviado_em"]:
        return
    if not crm.pode_contatar(cx, v["contato_id"]) or not v["telefone"]:
        return  # descadastro vence: não envia
    quando = v["inicio"].astimezone(_fuso(cx)).strftime("%d/%m às %H:%M")
    saida.agendar_envio(cx, t.empresa_id, f"lembrete:{v['id']}", v["canal"] or "whatsapp_cloud", v["telefone"],
                        {"texto": f"Lembrete: sua visita ao imóvel \"{v['titulo']}\" é {quando}. "
                                  "Para remarcar, responda esta mensagem."})
    cx.execute("update imob.visita set lembrete_enviado_em=now() where id=%s", (v["id"],))
