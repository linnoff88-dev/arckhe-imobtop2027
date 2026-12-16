"""Imobiliária de teste para o atendimento: 2 corretores com Telegram, imóveis, orçamento, canais,
modelo simulado (sem rede) e resposta da IA em AL5."""
from __future__ import annotations

import uuid
from decimal import Decimal

import pytest

from modulos.atendimento import orquestrador as orq
from modulos.atendimento import simulado
from modulos.nucleo import db
from modulos.vigia import saida
from modulos.vigia.fila import processar_uma
from tests.conftest import apagar_empresa, super_cx
from tests.vigia.canal_arquivo import CanalArquivo

IMOVEIS = [
    ("BT-101", "venda", "apartamento", "Apartamento com sacada", "Batel", Decimal("650000"), None, 2, 1),
    ("BT-102", "venda", "apartamento", "Apartamento reformado", "Batel", Decimal("690000"), None, 3, 2),
    ("BT-103", "venda", "apartamento", "Cobertura", "Batel", Decimal("1500000"), None, 3, 3),
    ("AV-201", "venda", "casa", "Casa térrea", "Água Verde", Decimal("820000"), None, 3, 2),
    ("BG-301", "locacao", "apartamento", "Apartamento mobiliado", "Bigorrilho", None, Decimal("3200"), 2, 1),
]


@pytest.fixture
def imob(tmp_path):
    simulado.instalar()
    canais = {n: CanalArquivo(tmp_path / f"{n}.jsonl", nome=n) for n in ("whatsapp_cloud", "telegram")}
    for c in canais.values():
        saida.registrar_canal(c)
    suf = uuid.uuid4().hex[:8]
    with super_cx() as cx:
        eid = cx.execute("""insert into imob.empresa(slug,nome,config) values (%s,'Imob Teste',
                            '{"roleta":"vez","fuso":"America/Sao_Paulo","visita_min":60,"lembrete_horas":24,
                              "juntar_s":0,"motor_perfil":"simulado"}') returning id""", (f"ta-{suf}",)).fetchone()["id"]
        cx.execute("insert into imob.empresa_modulo(empresa_id,modulo_id) select %s, id from imob.modulo", (eid,))
        cx.execute("insert into imob.orcamento(empresa_id,agente,limite_dia_centavos,limite_mes_centavos) values (%s,'*',100000,1000000)", (eid,))
        cx.execute("insert into imob.autonomia(empresa_id,automacao,nivel,alterado_por) values (%s,'responder_cliente',5,'teste'), (%s,'agendar_visita',5,'teste')", (eid, eid))
        cx.execute("insert into imob.canal_config(empresa_id,canal,identificador) values (%s,'whatsapp_cloud',%s),(%s,'site',%s)",
                   (eid, f"pn-{suf}", eid, f"w-{suf}"))
    with db.empresa(eid) as cx:
        cor = []
        for i, nome in enumerate(("Ana", "Bruno")):
            c = cx.execute("""insert into imob.corretor(empresa_id,nome,telegram_chat_id,criado_em)
                              values (%s,%s,%s, now() + make_interval(secs => %s)) returning id""",
                           (eid, nome, f"tg-{nome}", i)).fetchone()["id"]
            for d in range(7):
                cx.execute("insert into imob.disponibilidade(empresa_id,corretor_id,dia_semana,inicio,fim) values (%s,%s,%s,'08:00','19:00')",
                           (eid, c, d))
            cor.append(c)
        for cod, fin, tipo, tit, bairro, pv, pa, q, v in IMOVEIS:
            cx.execute("""insert into imob.imovel(empresa_id,codigo,finalidade,tipo,titulo,cidade,bairro,preco_venda,preco_aluguel,quartos,vagas,url)
                          values (%s,%s,%s,%s,%s,'Curitiba',%s,%s,%s,%s,%s,%s)""",
                       (eid, cod, fin, tipo, tit, bairro, pv, pa, q, v, f"https://imob.teste/{cod}"))
    ctx = {"id": eid, "pn": f"pn-{suf}", "widget": f"w-{suf}", "canais": canais, "corretores": cor}
    yield ctx
    with super_cx() as cx:
        apagar_empresa(cx, eid)


def processar():
    with super_cx() as cx:
        cx.execute("update imob.tarefa set proxima_em = now() where estado='pendente' and tipo in ('atendimento.turno','saida.enviar')")
    while processar_uma(["atendimento.turno", "saida.enviar"]) is not None:
        pass


_n = [0]


def falar(imob, texto, tel="5541988887777", canal="whatsapp_cloud", processar_ja=True, nome="Cliente"):
    _n[0] += 1
    ident = imob["pn"] if canal == "whatsapp_cloud" else imob["widget"]
    r = orq.receber(orq.Entrada(canal, ident, tel, f"wamid-{uuid.uuid4().hex}", texto, nome))
    if processar_ja:
        processar()
    return r


def saidas(imob, conversa_id=None):
    with super_cx() as cx:
        q = "select autor, texto, validacao from imob.mensagem where empresa_id=%s and direcao='saida'"
        a = [imob["id"]]
        if conversa_id:
            q += " and conversa_id=%s"
            a.append(conversa_id)
        return cx.execute(q + " order by id", a).fetchall()
