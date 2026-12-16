"""C1.06 / T1.06: módulo desligado responde 403 `modulo_nao_contratado`; ligar tem efeito imediato."""
from __future__ import annotations

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from modulos.nucleo.auth import Contexto
from modulos.nucleo.modulos import manifestos, requer_modulo
from tests.nucleo.conftest import h, token

sonda = FastAPI()


@sonda.get("/sonda/crm")
def sonda_crm(ctx: Contexto = Depends(requer_modulo("crm"))):
    return {"ok": True}


def test_manifestos_validos():
    ms = manifestos()
    assert {"nucleo", "motor", "imoveis", "crm", "agenda", "atendimento", "auditoria_comercial"} <= set(ms)


def test_modulo_desligado_403_e_ligado_200(cliente, empresa_papeis):
    eid = empresa_papeis["id"]
    op = token(cliente, empresa_papeis["operador"], "/global/entrar")
    dono = token(cliente, empresa_papeis["emails"]["dono"])
    cliente.cookies.clear()
    s = TestClient(sonda)
    cliente.post(f"/global/empresas/{eid}/modulos/crm", json={"ligado": False}, headers=h(op))
    r = s.get("/sonda/crm", headers=h(dono))
    assert r.status_code == 403 and r.json()["detail"] == "modulo_nao_contratado"
    cliente.post(f"/global/empresas/{eid}/modulos/crm", json={"ligado": True}, headers=h(op))
    assert s.get("/sonda/crm", headers=h(dono)).status_code == 200
    cliente.post(f"/global/empresas/{eid}/modulos/crm", json={"ligado": False}, headers=h(op))
    assert s.get("/sonda/crm", headers=h(dono)).status_code == 403


def test_lista_de_modulos_da_empresa(cliente, empresa_papeis):
    leit = token(cliente, empresa_papeis["emails"]["leitura"])
    cliente.cookies.clear()
    r = cliente.get("/empresa/modulos", headers=h(leit))
    assert r.status_code == 200
    por_id = {m["id"]: m["ligado"] for m in r.json()}
    assert por_id["nucleo"] is True
