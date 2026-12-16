"""C1.05: papel sem permissão recebe 403 em cada rota protegida.

A matriz cobre TODAS as rotas de empresa da API: rota nova sem linha aqui quebra `test_matriz_completa`.
"""
from __future__ import annotations

import pytest

from apps.api.main import app
from tests.nucleo.conftest import PAPEIS, h, token

# rota (método, caminho) → papel mínimo. Caminhos com {x} usam um id inexistente (o 403 vem antes do 404).
MATRIZ = {
    ("GET", "/eu"): "leitura",
    ("GET", "/empresa/usuarios"): "gestor",
    ("POST", "/empresa/usuarios"): "dono",
    ("PATCH", "/empresa/usuarios/{uid}"): "dono",
    ("GET", "/empresa/modulos"): "leitura",
    ("GET", "/empresa/auditoria"): "gestor",
    ("GET", "/imoveis"): "leitura",
    ("POST", "/imoveis"): "gestor",
    ("GET", "/imoveis/{iid}"): "leitura",
    ("PATCH", "/imoveis/{iid}"): "gestor",
    ("GET", "/imoveis/{iid}/historico"): "leitura",
    ("POST", "/imoveis/importar"): "gestor",
    ("GET", "/painel/resumo"): "leitura",
    ("GET", "/conversas"): "corretor", ("GET", "/conversas/{cid}"): "corretor",
    ("POST", "/conversas/{cid}/assumir"): "corretor", ("POST", "/conversas/{cid}/devolver"): "corretor",
    ("POST", "/conversas/{cid}/mensagens"): "corretor",
    ("GET", "/leads"): "corretor", ("GET", "/leads/{lid}"): "corretor", ("PATCH", "/leads/{lid}"): "corretor",
    ("POST", "/leads/{lid}/eventos"): "corretor",
    ("GET", "/agenda"): "corretor", ("POST", "/visitas/{vid}/estado"): "corretor",
    ("GET", "/aprovacoes"): "gestor", ("POST", "/aprovacoes/{aid}"): "gestor",
    ("GET", "/autonomia"): "gestor", ("PUT", "/autonomia/{automacao}"): "gestor",
    ("GET", "/consumo"): "gestor", ("GET", "/achados"): "gestor", ("POST", "/achados/rodar"): "gestor",
    ("GET", "/alertas"): "gestor",
}
PUBLICAS = {("GET", "/saude"), ("POST", "/auth/entrar"), ("POST", "/auth/sair"), ("POST", "/global/entrar")}
# Entradas de canal: autenticadas por assinatura/segredo do canal, não por sessão (tests/canais).
CANAIS = "/canal/"
NIVEL = {p: i for i, p in enumerate(reversed(PAPEIS), start=1)}  # leitura=1 … dono=4
CORPO = {"POST": {"email": "x@y.z", "nome": "Xx", "senha": "0123456789", "papel": "leitura", "texto": "x",
                  "tipo": "nota", "estado": "confirmada", "aprovar": False},
         "PATCH": {"ativo": True, "etapa": "qualificado"}, "PUT": {"nivel": 4}}
ID_FALSO = "00000000-0000-0000-0000-000000000000"


def rotas_api() -> set[tuple[str, str]]:
    saida = set()
    for rt in app.routes:
        for m in getattr(rt, "methods", set()) - {"HEAD", "OPTIONS"}:
            caminho = getattr(rt, "path", "")
            if caminho.startswith(("/docs", "/openapi", "/redoc")):
                continue
            saida.add((m, caminho))
    return saida


def test_matriz_completa():
    rotas = {r for r in rotas_api() if not r[1].startswith(("/global", CANAIS)) and r not in PUBLICAS}
    faltam = rotas - set(MATRIZ)
    assert not faltam, f"rotas sem papel declarado na matriz RBAC: {sorted(faltam)}"


@pytest.fixture(scope="module")
def tokens(cliente, empresa_papeis):
    from tests.conftest import super_cx
    with super_cx() as cx:  # outros testes desligam módulos; a matriz mede papel com tudo contratado
        cx.execute("update imob.empresa_modulo set ligado=true where empresa_id=%s", (empresa_papeis["id"],))
    t = {p: token(cliente, empresa_papeis["emails"][p]) for p in PAPEIS}
    cliente.cookies.clear()
    return t


@pytest.mark.parametrize("rota", sorted(MATRIZ))
@pytest.mark.parametrize("papel", PAPEIS)
def test_papel_por_rota(rota, papel, cliente, tokens):
    metodo, caminho = rota
    url = caminho.replace("{uid}", ID_FALSO).replace("{iid}", ID_FALSO).replace("{cid}", ID_FALSO)
    url = url.replace("{lid}", ID_FALSO).replace("{vid}", ID_FALSO).replace("{aid}", "0").replace("{automacao}", "responder_cliente")
    if caminho == "/imoveis/importar":
        url += "?arquivo=vazio.csv"
    r = cliente.request(metodo, url, headers=h(tokens[papel]), json=CORPO.get(metodo))
    permitido = NIVEL[papel] >= NIVEL[MATRIZ[rota]]
    if permitido:
        assert r.status_code != 403, f"{papel} barrado em {rota}: {r.text}"
    else:
        assert r.status_code == 403 and r.json()["detail"] == "papel_insuficiente", f"{papel} entrou em {rota}"


def test_rotas_globais_exigem_operador(cliente, tokens):
    for metodo, caminho in sorted(r for r in rotas_api() if r[1].startswith("/global") and r not in PUBLICAS):
        url = caminho.replace("{eid}", ID_FALSO).replace("{mid}", "nucleo")
        r = cliente.request(metodo, url, headers=h(tokens["dono"]), json={"ligado": True})
        assert r.status_code == 401, f"dono de empresa entrou em {metodo} {caminho}"
