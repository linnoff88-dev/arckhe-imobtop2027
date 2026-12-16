"""T2.12 (telas): corretor atende pela tela de conversas, move o lead, confirma a visita;
gestor aprova resposta em AL4, vê consumo igual ao banco e roda a auditoria. Dados reais (banco de testes)."""
from __future__ import annotations

import re
import uuid

import pytest
from playwright.sync_api import expect

from modulos.nucleo import db
from modulos.nucleo.auth import hash_senha
from tests.atendimento.conftest import falar
from tests.conftest import super_cx
from tests.e2e.conftest import SENHA, entrar


@pytest.fixture
def equipe(imob):
    suf = uuid.uuid4().hex[:6]
    h = hash_senha(SENHA)
    em = {}
    with db.empresa(imob["id"]) as cx:
        for papel, nome in (("gestor", "Gil"), ("corretor", "Ana")):
            e = f"{nome.lower()}-{suf}@e2e.local"
            uid = cx.execute("insert into imob.usuario(empresa_id,email,nome,senha_hash,papel) values (%s,%s,%s,%s,%s) returning id",
                             (imob["id"], e, nome, h, papel)).fetchone()["id"]
            cx.execute("update imob.corretor set usuario_id=%s where nome=%s", (uid, nome))
            em[nome] = e
    return em


def test_corretor_atende_move_lead_e_confirma_visita(pagina, imob, equipe):
    falar(imob, "Oi, quero comprar apartamento de 2 quartos no Batel até 700 mil", tel="5541922220001", nome="Marta")
    falar(imob, "Quero visitar o primeiro amanhã às 10h", tel="5541922220001")
    entrar(pagina, equipe["Ana"])
    pagina.get_by_role("link", name="Conversas").click()
    pagina.get_by_role("button", name=re.compile("Marta")).click()
    expect(pagina.get_by_text(re.compile("Visita agendada: imóvel cód. BT-101"))).to_be_visible()
    pagina.get_by_role("button", name="Assumir conversa").click()
    pagina.get_by_placeholder("Escreva a resposta ao cliente").fill("Oi Marta, aqui é a Ana. Te espero amanhã!")
    pagina.get_by_role("button", name="Enviar").click()
    expect(pagina.locator(".mensagens").get_by_text("Oi Marta, aqui é a Ana. Te espero amanhã!")).to_be_visible()
    pagina.get_by_role("link", name="Leads", exact=True).click()
    pagina.get_by_label("Etapa de Marta").select_option("proposta")
    expect(pagina.get_by_role("status")).to_have_text("Etapa alterada.")
    pagina.get_by_role("link", name="Agenda").click()
    pagina.get_by_role("button", name="Confirmar").click()
    expect(pagina.get_by_text("✓ Confirmada")).to_be_visible()
    with super_cx() as cx:
        assert cx.execute("select etapa from imob.lead where empresa_id=%s", (imob["id"],)).fetchone()["etapa"] == "proposta"
        assert cx.execute("select estado from imob.visita where empresa_id=%s", (imob["id"],)).fetchone()["estado"] == "confirmada"
    menu = pagina.get_by_role("navigation", name="Menu principal")
    expect(menu.get_by_role("link", name="Consumo de IA")).to_have_count(0)


def test_gestor_aprovacao_consumo_e_auditoria(pagina, imob, equipe):
    with super_cx() as cx:
        cx.execute("update imob.autonomia set nivel=4 where empresa_id=%s and automacao='responder_cliente'", (imob["id"],))
    falar(imob, "quero comprar apartamento no Batel", tel="5541922220002", nome="Rui")
    entrar(pagina, equipe["Gil"])
    pagina.get_by_role("link", name="Aprovações").click()
    expect(pagina.get_by_text(re.compile("cód. BT-101"))).to_be_visible()
    pagina.get_by_role("button", name="Aprovar").click()
    expect(pagina.get_by_role("status")).to_have_text("Aprovado e enviado.")
    with super_cx() as cx:
        custo = cx.execute("select sum(custo_centavos) as s from imob.uso_modelo where empresa_id=%s", (imob["id"],)).fetchone()["s"]
    pagina.get_by_role("link", name="Consumo de IA").click()
    esperado = f"{float(custo) / 100:.2f}".replace(".", ",")
    expect(pagina.locator(".card").filter(has_text="Hoje").locator(".numero")).to_contain_text(esperado)
    pagina.get_by_role("link", name="Auditoria comercial").click()
    pagina.get_by_role("button", name="Rodar auditoria agora").click()
    expect(pagina.get_by_role("status")).to_have_text(re.compile(r"Auditoria rodada: \d+ casos\."))
