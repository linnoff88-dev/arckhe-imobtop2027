"""API da plataforma (núcleo). Rodar: make api"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from apps.api.rotas_canais import demo as rotas_demo
from apps.api.rotas_canais import r as rotas_canais
from apps.api.rotas_imoveis import r as rotas_imoveis
from apps.api.rotas_nucleo import r as rotas_nucleo
from apps.api.rotas_painel import r as rotas_painel
from modulos.nucleo import db

VERSAO = "0.1.0"


@asynccontextmanager
async def ciclo(app: FastAPI):
    from modulos.canais import registro
    registro.instalar()
    yield
    db.fechar_pools()


app = FastAPI(title="Plataforma Imobiliária ARCKHÉ AI", version=VERSAO, lifespan=ciclo)
app.include_router(rotas_nucleo)
app.include_router(rotas_imoveis)
app.include_router(rotas_canais)
app.include_router(rotas_demo)
app.include_router(rotas_painel)


@app.get("/saude")
def saude() -> dict:
    try:
        with db.sistema() as cx:
            cx.execute("select 1")
        banco = "ok"
    except Exception as e:  # noqa: BLE001 — /saude nunca derruba
        banco = f"erro: {type(e).__name__}"
    return {"ok": banco == "ok", "db": banco, "versao": VERSAO}
