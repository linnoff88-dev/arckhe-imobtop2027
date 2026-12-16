"""Ferramentas do agente de atendimento. O agente NÃO tem SQL, terminal nem credenciais: só estas funções,
que já recebem a empresa, o lead e a conversa do contexto. Argumentos são validados aqui.
Cada retorno entra no registro de FATOS do turno, que o validador usa para aprovar a resposta."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from decimal import Decimal
from zoneinfo import ZoneInfo

import psycopg

from modulos.agenda import servicos as ag
from modulos.autonomia import autonomia as au
from modulos.crm import servicos as crm
from modulos.imoveis import servicos as im


@dataclass
class Turno:
    cx: psycopg.Connection
    empresa_id: object
    lead_id: object
    conversa_id: object
    fatos: dict = field(default_factory=lambda: {"imoveis": {}, "horarios": set(), "visita": None})
    encaminhar: str | None = None
    duvidas: list[str] = field(default_factory=list)


ESPEC = [
    {"nome": "buscar_imoveis", "descricao": "Busca imóveis DISPONÍVEIS da imobiliária por filtros.",
     "parametros": {"finalidade": "venda|locacao", "cidade": "texto", "bairros": "lista", "tipos": "lista",
                    "preco_max": "número", "quartos_min": "inteiro", "vagas_min": "inteiro"}},
    {"nome": "detalhes_imovel", "descricao": "Detalhes de um imóvel disponível pelo código.", "parametros": {"codigo": "texto"}},
    {"nome": "registrar_necessidade", "descricao": "Guarda o que o cliente procura.",
     "parametros": {"finalidade": "venda|locacao", "cidade": "texto", "bairros": "lista", "tipos": "lista",
                    "preco_max": "número", "quartos_min": "inteiro", "vagas_min": "inteiro", "observacoes": "texto"}},
    {"nome": "horarios_visita", "descricao": "Horários livres para visitar um imóvel num dia (AAAA-MM-DD).",
     "parametros": {"codigo": "texto", "dia": "AAAA-MM-DD"}},
    {"nome": "agendar_visita", "descricao": "Agenda a visita num horário devolvido por horarios_visita.",
     "parametros": {"codigo": "texto", "inicio": "AAAA-MM-DDTHH:MM"}},
    {"nome": "encaminhar_humano", "descricao": "Passa a conversa a um corretor.", "parametros": {"motivo": "texto"}},
    {"nome": "registrar_duvida", "descricao": "Registra pergunta que você não pode responder com dados.",
     "parametros": {"pergunta": "texto"}},
]

TIPOS_OK = set(im.TIPOS)

# Ferramenta de módulo desligado não é oferecida ao agente nem executada (C1.06; revisão T1.13).
MODULO = {"buscar_imoveis": "imoveis", "detalhes_imovel": "imoveis", "registrar_necessidade": "crm",
          "horarios_visita": "agenda", "agendar_visita": "agenda"}


def espec_ligada(ligados: set[str]) -> list[dict]:
    return [f for f in ESPEC if MODULO.get(f["nome"]) in (None, *ligados)]


def _lista(v) -> list[str]:
    if v is None:
        return []
    if isinstance(v, str):
        v = [v]
    return [str(x)[:60] for x in v][:10]


def _fato_imovel(t: Turno, x: dict) -> dict:
    resumo = {k: x.get(k) for k in ("codigo", "titulo", "tipo", "finalidade", "cidade", "bairro", "preco_venda",
                                     "preco_aluguel", "condominio", "iptu", "quartos", "suites", "vagas", "area_m2", "url")}
    resumo["foto"] = x.get("foto") or (x.get("fotos") or [None])[0]
    t.fatos["imoveis"][x["codigo"]] = resumo
    return resumo


def buscar_imoveis(t: Turno, **a) -> list[dict]:
    fin = a.get("finalidade") if a.get("finalidade") in ("venda", "locacao") else None
    tipos = [x for x in _lista(a.get("tipos")) if x in TIPOS_OK] or None
    pm = Decimal(str(a["preco_max"])) if a.get("preco_max") not in (None, "") else None
    linhas = im.buscar(t.cx, finalidade=fin, cidade=a.get("cidade"), bairros=_lista(a.get("bairros")) or None,
                       tipos=tipos, preco_max=pm, quartos_min=_int(a.get("quartos_min")),
                       vagas_min=_int(a.get("vagas_min")), limite=3)
    res = [_fato_imovel(t, x) for x in linhas]
    for x in linhas:
        t.cx.execute("""insert into imob.recomendacao(empresa_id,lead_id,imovel_id,conversa_id) values (%s,%s,%s,%s)
                        on conflict (lead_id, imovel_id) do nothing""", (t.empresa_id, t.lead_id, x["id"], t.conversa_id))
    return res


def detalhes_imovel(t: Turno, codigo: str = "", **_) -> dict | None:
    r = t.cx.execute("select id from imob.imovel where codigo=%s and status='disponivel'", (str(codigo)[:40],)).fetchone()
    if not r:
        return None
    return _fato_imovel(t, im.obter(t.cx, r["id"], so_disponivel=True))


def registrar_necessidade(t: Turno, **a) -> dict:
    dados = {"finalidade": a.get("finalidade") if a.get("finalidade") in ("venda", "locacao") else None,
             "cidade": a.get("cidade"), "bairros": _lista(a.get("bairros")) or None,
             "tipos": [x for x in _lista(a.get("tipos")) if x in TIPOS_OK] or None,
             "preco_max": a.get("preco_max"), "quartos_min": _int(a.get("quartos_min")),
             "vagas_min": _int(a.get("vagas_min")), "observacoes": (a.get("observacoes") or "")[:500] or None}
    n = crm.atualizar_necessidade(t.cx, t.empresa_id, t.lead_id, dados, "ia")
    return {k: (str(v) if isinstance(v, Decimal) else v) for k, v in n.items() if k in crm.CAMPOS_NECESSIDADE}


def horarios_visita(t: Turno, codigo: str = "", dia: str = "", **_) -> dict:
    im_ = t.cx.execute("select id from imob.imovel where codigo=%s and status='disponivel'", (codigo,)).fetchone()
    lead = t.cx.execute("select corretor_id from imob.lead where id=%s", (t.lead_id,)).fetchone()
    if not im_ or not lead["corretor_id"]:
        return {"codigo": codigo, "horarios": []}
    _fato_imovel(t, im.obter(t.cx, im_["id"], so_disponivel=True))  # disponibilidade conferida neste turno
    d = dt.date.fromisoformat(dia)
    livres = ag.horarios_livres(t.cx, lead["corretor_id"], d)[:12]
    fz = ZoneInfo(crm.config(t.cx).get("fuso", "America/Sao_Paulo"))
    saida = [x.astimezone(fz).strftime("%Y-%m-%dT%H:%M") for x in livres]
    t.fatos["horarios"].update(saida)
    return {"codigo": codigo, "horarios": saida}


def agendar_visita(t: Turno, codigo: str = "", inicio: str = "", **_) -> dict:
    if inicio not in t.fatos["horarios"]:
        return {"erro": "horário não oferecido neste atendimento; consulte horarios_visita antes"}
    im_ = t.cx.execute("select id, titulo from imob.imovel where codigo=%s", (codigo,)).fetchone()
    if not im_:
        return {"erro": "imóvel inexistente"}
    acao = {"lead_id": str(t.lead_id), "imovel_id": str(im_["id"]), "inicio": inicio, "codigo": codigo}
    try:
        # Passa pela autonomia: em AL1–AL4 a visita não é criada sozinha (revisão T1.13).
        res = au.executar(t.cx, t.empresa_id, "agendar_visita", acao)
    except ag.ImovelIndisponivel:
        t.fatos["imoveis"].pop(codigo, None)
        return {"erro": "imóvel deixou de estar disponível"}
    except ag.HorarioOcupado:
        t.fatos["horarios"].discard(inicio)
        return {"erro": "horário acabou de ser ocupado"}
    if res["resultado"] in ("rascunho", "sombra"):
        # AL1/AL3: nada fica pendente de aprovação; a conversa passa a um corretor com o pedido (conferência T1.13).
        t.encaminhar = f"pedido de visita ao {codigo} em {inicio[8:10]}/{inicio[5:7]} {inicio[11:16]} (autonomia não agenda sozinha)"
    if res["resultado"] != "executada":
        return {"ok": False, "pendente": True, "codigo": codigo, "inicio": inicio,
                "aviso": "pedido registrado; um corretor confirma a visita"}
    t.fatos["visita"] = {"codigo": codigo, "inicio": inicio}
    return {"ok": True, "codigo": codigo, "inicio": inicio, "visita_id": res["efeito"]["visita_id"]}


def _efeito_agendar(cx, empresa_id, acao: dict) -> dict:
    fz = ZoneInfo(crm.config(cx).get("fuso", "America/Sao_Paulo"))
    quando = dt.datetime.fromisoformat(acao["inicio"]).replace(tzinfo=fz)
    v = ag.agendar(cx, empresa_id, acao["lead_id"], acao["imovel_id"], quando, "ia")
    return {"visita_id": str(v["id"])}


au.registrar(au.Automacao("agendar_visita", "agenda"), _efeito_agendar)


def encaminhar_humano(t: Turno, motivo: str = "", **_) -> dict:
    t.encaminhar = (motivo or "pedido do agente")[:200]
    return {"ok": True}


def registrar_duvida(t: Turno, pergunta: str = "", **_) -> dict:
    t.duvidas.append(pergunta[:500])
    t.cx.execute("insert into imob.duvida(empresa_id,conversa_id,pergunta,motivo) values (%s,%s,%s,'sem dado verificável')",
                 (t.empresa_id, t.conversa_id, pergunta[:500]))
    return {"ok": True}


FUNCOES = {"buscar_imoveis": buscar_imoveis, "detalhes_imovel": detalhes_imovel,
           "registrar_necessidade": registrar_necessidade, "horarios_visita": horarios_visita,
           "agendar_visita": agendar_visita, "encaminhar_humano": encaminhar_humano, "registrar_duvida": registrar_duvida}


def executar(t: Turno, nome: str, args: dict):
    fn = FUNCOES.get(nome)
    if fn is None:
        return {"erro": f"ferramenta inexistente: {nome}"}
    if nome in MODULO:
        from modulos.nucleo.modulos import modulos_ligados
        if MODULO[nome] not in modulos_ligados(t.empresa_id):
            return {"erro": f"módulo {MODULO[nome]} não contratado"}
    if not isinstance(args, dict):
        return {"erro": "argumentos inválidos"}
    try:
        with t.cx.transaction():  # erro de uma ferramenta não derruba o turno
            return fn(t, **args)
    except (ValueError, TypeError, crm.CrmErro, ag.AgendaErro) as e:
        return {"erro": f"{type(e).__name__}: {e}"[:200]}


def _int(v):
    try:
        return int(v) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None
