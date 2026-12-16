"""Orquestrador do atendimento. Fluxo de uma mensagem (cada passo persistido):

1. receber(): resolve a empresa pelo CANAL (nunca pelo conteúdo), grava o evento cru com chave de
   idempotência, contato, conversa, lead (roleta + aviso ao corretor) e a mensagem; agenda o turno com
   espera curta para juntar mensagens picadas (C5.07).
2. turno (tarefa 'atendimento.turno'): portões determinísticos → agente → validador → autonomia → saída.
   Portões: descadastro (C5.03), conversa com humano (C5.04), módulo desligado, teto de passos e de gasto
   por conversa (C2.06), orçamento e queda do motor (→ humano).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from decimal import Decimal

import psycopg

from modulos.autonomia import autonomia as au
from modulos.crm import servicos as crm
from modulos.motor import motor
from modulos.nucleo import db
from modulos.vigia import saida
from modulos.vigia.fila import Tarefa, enfileirar, manipulador

from . import agente, validador

MAX_TURNOS_CONVERSA = 40
MAX_GASTO_CONVERSA_CENTAVOS = Decimal("300")  # R$ 3,00 por conversa
MSG_CONFIRMAR = "Vou confirmar essa informação com um corretor e já te retorno por aqui."
MSG_HUMANO = "Um corretor vai continuar seu atendimento por aqui."
MSG_SAIU = "Pronto, você não vai mais receber mensagens automáticas nossas. Se precisar, é só chamar."
CANAIS_TELEFONE = ("whatsapp_cloud", "evolution")


class CanalDesconhecido(Exception):
    pass


@dataclass
class Entrada:
    canal: str
    identificador: str       # phone_number_id / instância / chave do widget
    ref: str                 # telefone do cliente ou sessão do widget
    canal_msg_id: str        # id da mensagem no canal (idempotência)
    texto: str
    nome: str | None = None


class CanalSite:
    """Site: a resposta fica na tabela mensagem e o widget busca. Enviar = já entregue."""
    nome = "site"

    def enviar(self, destino, conteudo, chave, empresa_id=None):
        return "site:entregue"

    def ja_enviado(self, chave):
        return True


saida.registrar_canal(CanalSite())


# ------------------------------------------------------------------ 1. recepção
def receber(e: Entrada) -> dict:
    with db.sistema() as cx:
        r = cx.execute("select * from imob.canal_resolver(%s,%s)", (e.canal, e.identificador)).fetchone()
    if not r:
        raise CanalDesconhecido(f"{e.canal}:{e.identificador}")
    eid = r["empresa_id"]
    with db.empresa(eid) as cx:
        ev = cx.execute("""insert into imob.evento_entrada(empresa_id,canal,chave,corpo) values (%s,%s,%s,%s)
                           on conflict (empresa_id,canal,chave) do nothing returning id""",
                        (eid, e.canal, e.canal_msg_id, json.dumps({"ref": e.ref, "texto": e.texto[:4000], "nome": e.nome}))).fetchone()
        if ev is None:
            return {"empresa_id": eid, "duplicado": True}
        if e.canal in CANAIS_TELEFONE:
            contato, _ = crm.contato(cx, eid, telefone=e.ref, nome=e.nome, origem=e.canal)
        else:
            contato = cx.execute("select * from imob.contato where ref_externa=%s", (e.ref,)).fetchone()
            if contato is None:
                contato = cx.execute("""insert into imob.contato(empresa_id,nome,origem,ref_externa) values (%s,%s,%s,%s)
                                        returning *""", (eid, e.nome, e.canal, e.ref)).fetchone()
        lead, lead_novo = crm.lead_aberto(cx, eid, contato["id"], e.canal)
        conv = cx.execute("select * from imob.conversa where contato_id=%s and canal=%s and estado <> 'encerrada'",
                          (contato["id"], e.canal)).fetchone()
        if conv is None:
            conv = cx.execute("""insert into imob.conversa(empresa_id,contato_id,lead_id,canal) values (%s,%s,%s,%s)
                                 returning *""", (eid, contato["id"], lead["id"], e.canal)).fetchone()
        elif conv["lead_id"] != lead["id"]:
            cx.execute("update imob.conversa set lead_id=%s where id=%s", (lead["id"], conv["id"]))
        mid = cx.execute("""insert into imob.mensagem(empresa_id,conversa_id,direcao,autor,texto,canal_msg_id,turno)
                            values (%s,%s,'entrada','cliente',%s,%s,%s) returning id""",
                         (eid, conv["id"], e.texto[:4000], e.canal_msg_id, conv["turnos"])).fetchone()["id"]
        cx.execute("update imob.conversa set ultima_entrada_em=now() where id=%s", (conv["id"],))
        if lead_novo:
            avisar_corretor(cx, eid, lead["id"], conv["id"], "Lead novo")
        espera = int(crm.config(cx).get("juntar_s", 6))
        # Mensagem picada: se já há turno pendente desta conversa, só empurra a espera (debounce).
        pend = cx.execute("""update imob.tarefa set proxima_em = now() + make_interval(secs => %s)
                             where tipo='atendimento.turno' and estado='pendente' and payload->>'conversa_id' = %s
                             returning id""", (espera, str(conv["id"]))).fetchone()
        if pend is None:
            enfileirar(cx, eid, "atendimento.turno", f"{conv['id']}:{mid}", {"conversa_id": str(conv["id"])},
                       max_tentativas=3, tempo_limite_s=120, atraso_s=espera)
    return {"empresa_id": eid, "conversa_id": conv["id"], "lead_id": lead["id"], "lead_novo": lead_novo, "duplicado": False}


# ------------------------------------------------------------------ envio
def _destino(cx, conv) -> str | None:
    c = cx.execute("select telefone, ref_externa from imob.contato where id=%s", (conv["contato_id"],)).fetchone()
    return c["telefone"] if conv["canal"] in CANAIS_TELEFONE else c["ref_externa"]


def _gravar_saida(cx, eid, conv, texto: str, autor: str, fatos=None, validacao: str = "ok") -> int:
    mid = cx.execute("""insert into imob.mensagem(empresa_id,conversa_id,direcao,autor,texto,fatos,validacao,turno)
                        values (%s,%s,'saida',%s,%s,%s,%s,%s) returning id""",
                     (eid, conv["id"], autor, texto, json.dumps(fatos, default=_json) if fatos else None, validacao,
                      conv["turnos"])).fetchone()["id"]
    destino = _destino(cx, conv)
    if destino:
        saida.agendar_envio(cx, eid, f"msg:{mid}", conv["canal"], destino, {"texto": texto})
    cx.execute("""update imob.conversa set ultima_saida_em=now(), primeira_resposta_em=coalesce(primeira_resposta_em, now())
                  where id=%s""", (conv["id"],))
    cx.execute("update imob.lead set primeira_resposta_em=coalesce(primeira_resposta_em, now()) where id=%s", (conv["lead_id"],))
    return mid


def _efeito_responder(cx, eid, acao: dict):
    conv = cx.execute("select * from imob.conversa where id=%s", (acao["conversa_id"],)).fetchone()
    if conv["estado"] != "ia":
        return {"descartada": "conversa não está com a IA"}
    if not crm.pode_contatar(cx, conv["contato_id"]):
        return {"descartada": "descadastrado"}
    return {"mensagem_id": _gravar_saida(cx, eid, conv, acao["texto"], "ia", acao.get("fatos"))}


au.registrar(au.Automacao("responder_cliente", "comunicacao"), _efeito_responder)


def enviar_humano(cx, eid, conversa_id, texto: str, usuario: str) -> int:
    """Mensagem digitada por pessoa da equipe no painel."""
    conv = cx.execute("select * from imob.conversa where id=%s", (conversa_id,)).fetchone()
    return _gravar_saida(cx, eid, conv, texto[:4000], "humano", validacao="humano")


def avisar_corretor(cx, eid, lead_id, conversa_id, titulo: str, motivo: str | None = None) -> None:
    l = cx.execute("""select l.*, c.nome as cliente, c.telefone, co.telegram_chat_id, co.nome as corretor
                      from imob.lead l join imob.contato c on c.id=l.contato_id
                      left join imob.corretor co on co.id=l.corretor_id where l.id=%s""", (lead_id,)).fetchone()
    if not l["telegram_chat_id"]:
        cx.execute("""insert into imob.alerta(empresa_id,nivel,origem,mensagem,referencia) values (%s,'aviso','crm',%s,%s)""",
                   (eid, f"{titulo} sem corretor com Telegram: {l['corretor'] or 'sem corretor'}", f"lead:{lead_id}"))
        return
    texto = (f"{titulo}: {l['cliente'] or 'cliente sem nome'} ({l['telefone'] or 'site'})\n"
             f"Origem: {l['origem']}" + (f"\nMotivo: {motivo}" if motivo else "") +
             f"\nConversa: /conversas/{conversa_id}")
    saida.agendar_envio(cx, eid, f"tg:{titulo}:{lead_id}:{conversa_id}:{motivo or ''}"[:200], "telegram",
                        l["telegram_chat_id"], {"texto": texto, "lead_id": str(lead_id), "conversa_id": str(conversa_id)})


def passar_humano(cx, eid, conv, motivo: str, avisar_cliente: bool = True) -> None:
    cx.execute("update imob.conversa set estado='humano', motivo_humano=%s where id=%s", (motivo, conv["id"]))
    if avisar_cliente and crm.pode_contatar(cx, conv["contato_id"]):
        _gravar_saida(cx, eid, conv, MSG_HUMANO, "sistema", validacao="fixa")
    avisar_corretor(cx, eid, conv["lead_id"], conv["id"], "Conversa passada a humano", motivo)


def assumir(cx, eid, conversa_id, usuario_id) -> None:
    cx.execute("update imob.conversa set estado='humano', humano_usuario_id=%s, motivo_humano='assumida' where id=%s",
               (usuario_id, conversa_id))


def devolver_ia(cx, eid, conversa_id) -> None:
    cx.execute("update imob.conversa set estado='ia', humano_usuario_id=null, motivo_humano=null where id=%s", (conversa_id,))


# ------------------------------------------------------------------ 2. turno
@manipulador("atendimento.turno")
def turno(cx: psycopg.Connection, t: Tarefa) -> None:
    conv = cx.execute("select * from imob.conversa where id=%s for update", (t.payload["conversa_id"],)).fetchone()
    if conv is None:
        return
    # Lê as entradas depois do marcador (não "depois da última saída"): mensagem que chega durante o turno
    # fica para o próximo turno, que o receber() já enfileirou (revisão T1.13).
    novas = cx.execute("""select id, texto from imob.mensagem where conversa_id=%s and direcao='entrada' and id > %s
                          order by id""", (conv["id"], conv["entrada_lida"])).fetchall()
    if not novas:
        return
    cx.execute("update imob.conversa set entrada_lida=%s where id=%s", (novas[-1]["id"], conv["id"]))
    contato = cx.execute("select * from imob.contato where id=%s", (conv["contato_id"],)).fetchone()
    if contato["descadastrado"]:
        return
    if any(crm.PALAVRAS_SAIR.match(n["texto"]) for n in novas):  # "sair" seguido de "ok" também descadastra
        crm.descadastrar(cx, t.empresa_id, contato["id"], f"cliente:{conv['canal']}")
        _gravar_saida(cx, t.empresa_id, conv, MSG_SAIU, "sistema", validacao="fixa")  # única mensagem após o "sair"
        return
    if conv["estado"] != "ia":
        return  # humano no controle: a IA não responde (C5.04)
    from modulos.nucleo.modulos import modulos_ligados
    if "atendimento" not in modulos_ligados(t.empresa_id):
        passar_humano(cx, t.empresa_id, conv, "módulo de atendimento desligado", avisar_cliente=False)
        return
    if conv["turnos"] >= MAX_TURNOS_CONVERSA or conv["gasto_centavos"] >= MAX_GASTO_CONVERSA_CENTAVOS:
        passar_humano(cx, t.empresa_id, conv, "teto de passos ou de gasto da conversa")
        return
    try:
        with cx.transaction():
            res = agente.responder(cx, t.empresa_id, conv["lead_id"], conv["id"], perfil=_perfil(cx))
    except motor.OrcamentoEstourado:
        passar_humano(cx, t.empresa_id, conv, "orçamento de IA da empresa atingido")
        return
    except motor.Indisponivel:
        passar_humano(cx, t.empresa_id, conv, "motor de IA indisponível")
        return
    gasto = cx.execute("""select coalesce(sum(custo_centavos),0) as g from imob.uso_modelo where conversa_ref=%s""",
                       (str(conv["id"]),)).fetchone()["g"]
    cx.execute("update imob.conversa set turnos=turnos+1, passos=passos+%s, gasto_centavos=%s where id=%s",
               (res.passos, gasto, conv["id"]))
    codigos = {r["codigo"] for r in cx.execute("select codigo from imob.imovel")}
    trechos = [l.strip(" 0123456789.") for l in agente.INSTRUCOES.splitlines() if len(l.strip()) >= 25]
    probs = validador.validar(res.texto, res.turno.fatos, codigos, trechos) if res.texto else ["resposta vazia"]
    if probs:
        cx.execute("""insert into imob.duvida(empresa_id,conversa_id,pergunta,motivo) values (%s,%s,%s,%s)""",
                   (t.empresa_id, conv["id"], " ".join(n["texto"] for n in novas)[:500],
                    ("validador: " + "; ".join(probs) + " | resposta descartada: " + res.texto)[:1000]))
        _gravar_saida(cx, t.empresa_id, conv, MSG_CONFIRMAR, "sistema", validacao="reprovada: " + "; ".join(probs)[:300])
        passar_humano(cx, t.empresa_id, conv, "resposta reprovada pelo validador", avisar_cliente=False)
        return
    fatos = json.loads(json.dumps(res.turno.fatos, default=_json))
    au.executar(cx, t.empresa_id, "responder_cliente", {"conversa_id": str(conv["id"]), "texto": res.texto, "fatos": fatos})
    if res.turno.encaminhar:
        conv = cx.execute("select * from imob.conversa where id=%s", (conv["id"],)).fetchone()
        passar_humano(cx, t.empresa_id, conv, res.turno.encaminhar, avisar_cliente=False)


def _perfil(cx):
    cfg = crm.config(cx)
    nome = cfg.get("motor_perfil")
    return motor.PERFIS.get(nome) if nome else None


def _json(o):
    if isinstance(o, (set, frozenset)):
        return sorted(o)
    return str(o)
