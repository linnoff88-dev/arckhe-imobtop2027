"""E2E com navegador (Playwright + Chromium em cache). Roda só com IMOB_E2E=1 e API + painel no ar
(make e2e-painel-base sobe os dois)."""
from __future__ import annotations

import os
import uuid

import pytest

from modulos.nucleo.auth import hash_senha
from tests.conftest import apagar_empresa, super_cx

if os.environ.get("IMOB_E2E") != "1":
    pytest.skip("E2E só com IMOB_E2E=1 (make e2e-painel-base)", allow_module_level=True)

WEB = f"http://127.0.0.1:{os.environ.get('WEB_PORTA', '3740')}"
SENHA = "senha-e2e-12345"


@pytest.fixture(scope="session")
def navegador():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def pagina(navegador):
    ctx = navegador.new_context(locale="pt-BR")
    pg = ctx.new_page()
    pg.on("dialog", lambda d: d.accept())
    yield pg
    ctx.close()


@pytest.fixture
def cenario():
    suf = uuid.uuid4().hex[:8]
    h = hash_senha(SENHA)
    with super_cx() as cx:
        eid = cx.execute("insert into imob.empresa(slug,nome) values (%s,%s) returning id",
                         (f"e2e-{suf}", f"Imobiliária E2E {suf}")).fetchone()["id"]
        cx.execute("insert into imob.empresa_modulo(empresa_id,modulo_id) values (%s,'nucleo')", (eid,))
        emails = {}
        for p in ("dono", "leitura"):
            emails[p] = f"{p}-{suf}@e2e.local"
            cx.execute("insert into imob.usuario(empresa_id,email,nome,senha_hash,papel) values (%s,%s,%s,%s,%s)",
                       (eid, emails[p], f"{p.title()} E2E", h, p))
        op = f"op-{suf}@e2e.local"
        cx.execute("select imob.global_criar_operador(%s,'Operador E2E',%s)", (op, h))
    yield {"id": eid, "nome": f"Imobiliária E2E {suf}", "emails": emails, "operador": op}
    with super_cx() as cx:
        apagar_empresa(cx, eid)
        cx.execute("delete from imob.operador where email=%s", (op,))


def entrar(pg, email, rota="/entrar"):
    pg.goto(WEB + rota)
    pg.get_by_label("E-mail").fill(email)
    pg.get_by_label("Senha").fill(SENHA)
    pg.get_by_role("button", name="Entrar").click()
from tests.atendimento.conftest import imob  # noqa: F401,E402
