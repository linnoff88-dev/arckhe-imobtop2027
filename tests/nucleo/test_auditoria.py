"""C1.08: todo acesso do painel global a dado de empresa fica na trilha; ações da empresa também."""
from __future__ import annotations

from tests.conftest import super_cx
from tests.nucleo.conftest import h, token


def _trilha(eid):
    with super_cx() as cx:
        return cx.execute("select ator, acao, alvo from imob.auditoria where empresa_id=%s order by seq", (eid,)).fetchall()


def test_leitura_global_de_usuarios_e_auditada(cliente, empresa_papeis):
    eid = empresa_papeis["id"]
    op = token(cliente, empresa_papeis["operador"], "/global/entrar")
    cliente.cookies.clear()
    antes = len(_trilha(eid))
    r = cliente.get(f"/global/empresas/{eid}/usuarios", headers=h(op))
    assert r.status_code == 200 and len(r.json()) == 4
    novas = _trilha(eid)[antes:]
    assert [(x["acao"], x["alvo"]) for x in novas] == [("global.ler", "usuarios")]
    assert novas[0]["ator"].startswith("operador:")


def test_desligar_modulo_e_desativar_empresa_auditados(cliente, empresa_papeis):
    eid = empresa_papeis["id"]
    op = token(cliente, empresa_papeis["operador"], "/global/entrar")
    cliente.cookies.clear()
    antes = len(_trilha(eid))
    assert cliente.post(f"/global/empresas/{eid}/modulos/crm", json={"ligado": True}, headers=h(op)).status_code == 200
    assert cliente.post(f"/global/empresas/{eid}/modulos/crm", json={"ligado": False}, headers=h(op)).status_code == 200
    acoes = [x["acao"] for x in _trilha(eid)[antes:]]
    assert acoes == ["global.ligar_modulo", "global.desligar_modulo"]


def test_empresa_desativada_bloqueia_na_hora(cliente, empresa_papeis):
    eid = empresa_papeis["id"]
    op = token(cliente, empresa_papeis["operador"], "/global/entrar")
    dono = token(cliente, empresa_papeis["emails"]["dono"])
    cliente.cookies.clear()
    assert cliente.get("/eu", headers=h(dono)).status_code == 200
    assert cliente.post(f"/global/empresas/{eid}/ativa", json={"ligado": False}, headers=h(op)).status_code == 200
    r = cliente.get("/eu", headers=h(dono))
    assert r.status_code == 403 and r.json()["detail"] == "empresa_desativada"
    assert cliente.post("/auth/entrar", json={"email": empresa_papeis["emails"]["dono"], "senha": "senha-de-teste-123"}).status_code == 401
    assert cliente.post(f"/global/empresas/{eid}/ativa", json={"ligado": True}, headers=h(op)).status_code == 200
    assert cliente.get("/eu", headers=h(dono)).status_code == 200


def test_criar_usuario_auditado_e_trilha_encadeada(cliente, empresa_papeis):
    eid = empresa_papeis["id"]
    dono = token(cliente, empresa_papeis["emails"]["dono"])
    cliente.cookies.clear()
    r = cliente.post("/empresa/usuarios", headers=h(dono),
                     json={"email": f"novo-{eid.hex[:6]}@teste.local", "nome": "Novo", "senha": "0123456789", "papel": "corretor"})
    assert r.status_code == 201, r.text
    with super_cx() as cx:
        linhas = cx.execute("select seq, hash, hash_anterior, acao from imob.auditoria where empresa_id=%s order by seq",
                            (eid,)).fetchall()
    assert linhas[-1]["acao"] == "usuario.criar"
    for ant, atual in zip(linhas, linhas[1:]):
        assert atual["hash_anterior"] == ant["hash"] and atual["seq"] == ant["seq"] + 1
