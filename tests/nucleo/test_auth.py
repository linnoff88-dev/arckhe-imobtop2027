"""T1.03: login, sessão e contexto de empresa por requisição."""
from __future__ import annotations

import time

from modulos.nucleo.auth import emitir_token, ler_token
from tests.nucleo.conftest import SENHA, h, token


def test_login_ok_e_eu(cliente, empresa_papeis):
    tok = token(cliente, empresa_papeis["emails"]["gestor"])
    r = cliente.get("/eu", headers=h(tok))
    assert r.status_code == 200
    assert r.json()["empresa"]["id"] == str(empresa_papeis["id"])
    assert r.json()["usuario"]["papel"] == "gestor"


def test_login_senha_errada(cliente, empresa_papeis):
    r = cliente.post("/auth/entrar", json={"email": empresa_papeis["emails"]["dono"], "senha": "errada-errada"})
    assert r.status_code == 401


def test_login_email_inexistente_mesma_resposta(cliente):
    r = cliente.post("/auth/entrar", json={"email": "ninguem@teste.local", "senha": SENHA})
    assert r.status_code == 401 and r.json()["detail"] == "credenciais_invalidas"


def test_sem_token_401(cliente):
    cliente.cookies.clear()
    assert cliente.get("/eu").status_code == 401


def test_token_adulterado_401(cliente, empresa_papeis):
    tok = token(cliente, empresa_papeis["emails"]["leitura"])
    carga, ass = tok.split(".")
    adulterado = carga[:-2] + ("AA" if carga[-2:] != "AA" else "BB") + "." + ass
    assert cliente.get("/eu", headers=h(adulterado)).status_code == 401


def test_token_vencido(empresa_papeis):
    tok = emitir_token({"t": "u", "u": "x", "e": "y", "p": "dono"}, validade_s=-1)
    assert ler_token(tok) is None
    assert ler_token(emitir_token({"t": "u"}, validade_s=60))["exp"] > time.time()


def test_cookie_funciona(cliente, empresa_papeis):
    cliente.cookies.clear()
    token(cliente, empresa_papeis["emails"]["corretor"])  # define o cookie
    assert cliente.get("/eu").status_code == 200
    cliente.post("/auth/sair")
    cliente.cookies.clear()
    assert cliente.get("/eu").status_code == 401


def test_token_de_operador_nao_entra_em_rota_de_empresa(cliente, empresa_papeis):
    op = token(cliente, empresa_papeis["operador"], "/global/entrar")
    cliente.cookies.clear()
    assert cliente.get("/eu", headers=h(op)).status_code == 401


def test_usuario_nao_entra_no_global(cliente, empresa_papeis):
    tok = token(cliente, empresa_papeis["emails"]["dono"])
    cliente.cookies.clear()
    assert cliente.get("/global/empresas", headers=h(tok)).status_code == 401


def test_usuario_desativado_perde_acesso_na_hora(cliente, empresa_papeis):
    dono = token(cliente, empresa_papeis["emails"]["dono"])
    leit = token(cliente, empresa_papeis["emails"]["leitura"])
    cliente.cookies.clear()
    lista = cliente.get("/empresa/usuarios", headers=h(dono)).json()
    uid = next(u["id"] for u in lista if u["papel"] == "leitura")
    assert cliente.patch(f"/empresa/usuarios/{uid}", json={"ativo": False}, headers=h(dono)).status_code == 200
    assert cliente.get("/eu", headers=h(leit)).status_code == 401
    assert cliente.patch(f"/empresa/usuarios/{uid}", json={"ativo": True}, headers=h(dono)).status_code == 200
    assert cliente.get("/eu", headers=h(leit)).status_code == 200


# ---------------------------------------------------------------- revisão T1.13 (operador e segredos)
def test_operador_forjado_ou_desativado_nao_entra_no_global(cliente, empresa_papeis):
    import uuid
    from tests.conftest import super_cx
    forjado = emitir_token({"t": "o", "o": str(uuid.uuid4())}, validade_s=600)
    assert cliente.get("/global/empresas", headers=h(forjado)).status_code == 401
    op = token(cliente, empresa_papeis["operador"], "/global/entrar")
    cliente.cookies.clear()
    assert cliente.get("/global/empresas", headers=h(op)).status_code == 200
    with super_cx() as cx:
        cx.execute("update imob.operador set ativo=false where email=%s", (empresa_papeis["operador"],))
    try:
        assert cliente.get("/global/empresas", headers=h(op)).status_code == 401
    finally:
        with super_cx() as cx:
            cx.execute("update imob.operador set ativo=true where email=%s", (empresa_papeis["operador"],))


def test_segredo_de_exemplo_e_recusado(monkeypatch):
    import pytest
    from modulos.nucleo import config
    monkeypatch.setitem(config.ENV, "SESSAO_SEGREDO", "troque-este-segredo-longo")
    with pytest.raises(RuntimeError, match="make env"):
        config.env("SESSAO_SEGREDO")
    monkeypatch.setitem(config.ENV, "CHAVE_CREDENCIAIS", "curta")
    with pytest.raises(RuntimeError):
        config.env("CHAVE_CREDENCIAIS")


def test_criar_env_nao_deixa_valor_de_exemplo(tmp_path):
    import shutil
    import subprocess
    from modulos.nucleo.config import RAIZ
    (tmp_path / "scripts").mkdir()
    shutil.copy(RAIZ / "scripts/criar_env.py", tmp_path / "scripts/criar_env.py")
    shutil.copy(RAIZ / ".env.exemplo", tmp_path / ".env.exemplo")
    subprocess.run(["python3", str(tmp_path / "scripts/criar_env.py")], check=True, capture_output=True)
    texto = (tmp_path / ".env").read_text()
    assert "troque-" not in texto and "SESSAO_SEGREDO=" in texto
