"""Rotas do módulo imóveis."""
from __future__ import annotations

from decimal import Decimal
from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query, Request

from modulos.imoveis import servicos as im
from modulos.nucleo import db
from modulos.nucleo.auth import Contexto
from modulos.nucleo.modulos import acesso

r = APIRouter(prefix="/imoveis", tags=["imóveis"])


@r.get("")
def listar(finalidade: str | None = Query(None, pattern="^(venda|locacao)$"), cidade: str | None = None,
           bairro: list[str] | None = Query(None), tipo: list[str] | None = Query(None),
           preco_max: Decimal | None = None, quartos_min: int | None = None, texto: str | None = None,
           incluir_indisponiveis: bool = False, limite: int = 50,
           ctx: Contexto = Depends(acesso("imoveis", "leitura"))):
    with db.empresa(ctx.empresa_id) as cx:
        return im.buscar(cx, finalidade=finalidade, cidade=cidade, bairros=bairro, tipos=tipo, preco_max=preco_max,
                         quartos_min=quartos_min, texto=texto, limite=limite, incluir_indisponiveis=incluir_indisponiveis)


@r.post("", status_code=201)
def criar(dados: im.Imovel, ctx: Contexto = Depends(acesso("imoveis", "gestor"))):
    try:
        with db.empresa(ctx.empresa_id) as cx:
            iid = im.criar(cx, ctx.empresa_id, dados)
            cx.execute("select imob.auditar(%s,%s,'imovel.criar',%s)", (ctx.empresa_id, ctx.ator, dados.codigo))
    except psycopg.errors.UniqueViolation:
        raise HTTPException(409, "codigo_em_uso")
    return {"id": iid}


@r.get("/{iid}")
def obter(iid: UUID, ctx: Contexto = Depends(acesso("imoveis", "leitura"))):
    with db.empresa(ctx.empresa_id) as cx:
        x = im.obter(cx, iid)
    if not x:
        raise HTTPException(404, "imovel_inexistente")
    return x


@r.patch("/{iid}")
def alterar(iid: UUID, alt: im.Alteracao, ctx: Contexto = Depends(acesso("imoveis", "gestor"))):
    with db.empresa(ctx.empresa_id) as cx:
        if not im.alterar(cx, iid, alt.model_dump(exclude_none=True), ctx.ator):
            raise HTTPException(404, "imovel_inexistente_ou_sem_mudanca")
    return {"ok": True}


@r.get("/{iid}/historico")
def historico(iid: UUID, ctx: Contexto = Depends(acesso("imoveis", "leitura"))):
    with db.empresa(ctx.empresa_id) as cx:
        return im.historico(cx, iid)


@r.post("/importar")
async def importar(req: Request, arquivo: str = Query(..., pattern=r"^[\w\-. ]{1,120}\.(csv|xml)$"),
                   ctx: Contexto = Depends(acesso("imoveis", "gestor"))):
    """Corpo = bytes do arquivo (CSV ou XML VRSync). Limite 20 MB."""
    from modulos.imoveis import importacao
    conteudo = await req.body()
    try:
        with db.empresa(ctx.empresa_id) as cx:
            return importacao.importar(cx, ctx.empresa_id, arquivo, conteudo, ctx.ator)
    except ValueError as e:
        raise HTTPException(422, f"arquivo_invalido: {e}")
