"""T1.09: painel base — login, menu conforme papel, usuários, painel global com parada imediata."""
from __future__ import annotations

import re

from playwright.sync_api import expect

from tests.e2e.conftest import SENHA, WEB, entrar


def test_leitura_ve_visao_geral_sem_itens_proibidos(pagina, cenario):
    entrar(pagina, cenario["emails"]["leitura"])
    expect(pagina.get_by_role("heading", name="Visão geral")).to_be_visible()
    expect(pagina.get_by_text("nucleo", exact=True)).to_be_visible()  # módulos contratados vêm da API
    menu = pagina.get_by_role("navigation", name="Menu principal")
    expect(menu.get_by_role("link", name="Usuários")).to_have_count(0)
    expect(menu.get_by_role("link", name="Trilha de auditoria")).to_have_count(0)


def test_senha_errada_mostra_erro(pagina, cenario):
    pagina.goto(WEB + "/entrar")
    pagina.get_by_label("E-mail").fill(cenario["emails"]["dono"])
    pagina.get_by_label("Senha").fill("errada-errada")
    pagina.get_by_role("button", name="Entrar").click()
    expect(pagina.locator("p[role=alert]")).to_have_text("E-mail ou senha não conferem.")


def test_sem_sessao_vai_para_entrar(pagina):
    pagina.goto(WEB + "/usuarios")
    expect(pagina).to_have_url(re.compile(r"/entrar$"))


def test_dono_cria_usuario_e_ve_trilha(pagina, cenario):
    entrar(pagina, cenario["emails"]["dono"])
    pagina.get_by_role("link", name="Usuários").click()
    novo = "novo-" + cenario["emails"]["dono"]
    pagina.get_by_label("Nome").fill("Corretora Nova")
    pagina.get_by_label("E-mail").fill(novo)
    pagina.get_by_label("Senha inicial (mínimo 10)").fill(SENHA)
    pagina.get_by_role("button", name="Criar usuário").click()
    expect(pagina.get_by_role("status")).to_have_text("Usuário criado.")
    expect(pagina.get_by_role("cell", name=novo)).to_be_visible()
    pagina.get_by_role("link", name="Trilha de auditoria").click()
    expect(pagina.get_by_role("cell", name="usuario.criar")).to_be_visible()


def test_global_desativa_empresa_e_efeito_e_imediato(navegador, cenario):
    ctx_dono, ctx_op = navegador.new_context(), navegador.new_context()
    dono, op = ctx_dono.new_page(), ctx_op.new_page()
    op.on("dialog", lambda d: d.accept())
    entrar(dono, cenario["emails"]["dono"])
    expect(dono.get_by_role("heading", name="Visão geral")).to_be_visible()
    entrar(op, cenario["operador"], "/global/entrar")
    linha = op.get_by_role("row").filter(has_text=cenario["nome"])
    linha.get_by_role("button", name="Desativar empresa").click()
    expect(linha.get_by_text("✗ desativada")).to_be_visible()
    dono.reload()
    expect(dono).to_have_url(re.compile(r"/entrar$"))
    linha.get_by_role("button", name="Reativar").click()
    expect(linha.get_by_text("✓ ativa")).to_be_visible()
    ctx_dono.close()
    ctx_op.close()


def test_celular_390(navegador, cenario):
    ctx = navegador.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page()
    entrar(pg, cenario["emails"]["dono"])
    expect(pg.get_by_role("heading", name="Visão geral")).to_be_visible()
    largura = pg.evaluate("document.documentElement.scrollWidth")
    assert largura <= 390, f"rolagem horizontal no celular: {largura}px"
    ctx.close()
