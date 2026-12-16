"""Rotas do núcleo: autenticação, usuários da empresa, módulos, trilha; e painel global (operador)."""
from __future__ import annotations

from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field

from modulos.nucleo import db
from modulos.nucleo.auth import (Contexto, Operador, contexto, entrar, entrar_operador, exige, hash_senha,
                                 operador)
from modulos.nucleo.modulos import manifestos

r = APIRouter()
EMAIL = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class Credenciais(BaseModel):
    email: str
    senha: str


def _cookie(resp: Response, token: str) -> None:
    resp.set_cookie("sessao", token, httponly=True, samesite="lax", max_age=12 * 3600)


@r.post("/auth/entrar")
def auth_entrar(c: Credenciais, resp: Response):
    tok = entrar(c.email, c.senha)
    if not tok:
        raise HTTPException(401, "credenciais_invalidas")
    _cookie(resp, tok)
    return {"token": tok}


@r.post("/auth/sair")
def auth_sair(resp: Response):
    resp.delete_cookie("sessao")
    return {"ok": True}


@r.get("/eu")
def eu(ctx: Contexto = Depends(contexto)):
    with db.empresa(ctx.empresa_id) as cx:
        u = cx.execute("select id, email, nome, papel from imob.usuario where id=%s", (ctx.usuario_id,)).fetchone()
        e = cx.execute("select id, slug, nome, demo from imob.empresa where id=%s", (ctx.empresa_id,)).fetchone()
    return {"usuario": u, "empresa": e}


# ------------------------------------------------------------------ usuários da empresa
class NovoUsuario(BaseModel):
    email: str = Field(pattern=EMAIL)
    nome: str = Field(min_length=2, max_length=120)
    senha: str = Field(min_length=10)
    papel: str = Field(pattern="^(dono|gestor|corretor|leitura)$")


class AlteraUsuario(BaseModel):
    papel: str | None = Field(default=None, pattern="^(dono|gestor|corretor|leitura)$")
    ativo: bool | None = None


@r.get("/empresa/usuarios")
def listar_usuarios(ctx: Contexto = Depends(exige("gestor"))):
    with db.empresa(ctx.empresa_id) as cx:
        return cx.execute("select id, email, nome, papel, ativo from imob.usuario order by email").fetchall()


@r.post("/empresa/usuarios", status_code=201)
def criar_usuario(n: NovoUsuario, ctx: Contexto = Depends(exige("dono"))):
    try:
        with db.empresa(ctx.empresa_id) as cx:
            uid = cx.execute("""insert into imob.usuario(empresa_id,email,nome,senha_hash,papel)
                                values (%s,%s,%s,%s,%s) returning id""",
                             (ctx.empresa_id, n.email.lower(), n.nome, hash_senha(n.senha), n.papel)).fetchone()["id"]
            cx.execute("select imob.auditar(%s,%s,'usuario.criar',%s)", (ctx.empresa_id, ctx.ator, str(uid)))
    except psycopg.errors.UniqueViolation:
        raise HTTPException(409, "email_em_uso")
    return {"id": uid}


@r.patch("/empresa/usuarios/{uid}")
def alterar_usuario(uid: UUID, a: AlteraUsuario, ctx: Contexto = Depends(exige("dono"))):
    if uid == ctx.usuario_id and (a.ativo is False or (a.papel and a.papel != "dono")):
        raise HTTPException(409, "nao_pode_rebaixar_a_si")
    with db.empresa(ctx.empresa_id) as cx:
        cur = cx.execute("""update imob.usuario set papel = coalesce(%s, papel), ativo = coalesce(%s, ativo)
                            where id = %s""", (a.papel, a.ativo, uid))
        if cur.rowcount == 0:
            raise HTTPException(404, "usuario_inexistente")
        cx.execute("select imob.auditar(%s,%s,'usuario.alterar',%s,%s::jsonb)",
                   (ctx.empresa_id, ctx.ator, str(uid), a.model_dump_json(exclude_none=True)))
    return {"ok": True}


@r.get("/empresa/modulos")
def modulos_empresa(ctx: Contexto = Depends(exige("leitura"))):
    cat = manifestos()
    with db.empresa(ctx.empresa_id) as cx:
        ligados = {x["modulo_id"]: x["ligado"] for x in cx.execute("select modulo_id, ligado from imob.empresa_modulo")}
    return [{"id": k, "nome": v["nome"], "versao": v["versao"], "ligado": ligados.get(k, False)} for k, v in cat.items()]


@r.get("/empresa/auditoria")
def trilha(limite: int = 100, ctx: Contexto = Depends(exige("gestor"))):
    with db.empresa(ctx.empresa_id) as cx:
        return cx.execute("select seq, ator, acao, alvo, detalhe, em from imob.auditoria order by seq desc limit %s",
                          (min(limite, 500),)).fetchall()


# ------------------------------------------------------------------ painel global (operador)
@r.post("/global/entrar")
def global_entrar(c: Credenciais, resp: Response):
    tok = entrar_operador(c.email, c.senha)
    if not tok:
        raise HTTPException(401, "credenciais_invalidas")
    _cookie(resp, tok)
    return {"token": tok}


class NovaEmpresa(BaseModel):
    slug: str = Field(pattern="^[a-z0-9-]{2,40}$")
    nome: str = Field(min_length=2, max_length=120)
    email_dono: str = Field(pattern=EMAIL)
    nome_dono: str = Field(min_length=2)
    senha_dono: str = Field(min_length=10)
    demo: bool = False


@r.get("/global/empresas")
def global_empresas(op: Operador = Depends(operador)):
    with db.sistema("global") as cx:
        return cx.execute("select * from imob.global_empresas()").fetchall()


@r.post("/global/empresas", status_code=201)
def global_criar_empresa(n: NovaEmpresa, op: Operador = Depends(operador)):
    try:
        with db.sistema("global") as cx:
            eid = cx.execute("select imob.global_criar_empresa(%s,%s,%s,%s,%s,%s,%s) as id",
                             (op.ator, n.slug, n.nome, n.email_dono, n.nome_dono, hash_senha(n.senha_dono),
                              n.demo)).fetchone()["id"]
    except psycopg.errors.UniqueViolation:
        raise HTTPException(409, "slug_ou_email_em_uso")
    return {"id": eid}


class Liga(BaseModel):
    ligado: bool


@r.post("/global/empresas/{eid}/ativa")
def global_ativar(eid: UUID, l: Liga, op: Operador = Depends(operador)):
    try:
        with db.sistema("global") as cx:
            cx.execute("select imob.global_ativar_empresa(%s,%s,%s)", (op.ator, eid, l.ligado))
    except psycopg.errors.NoDataFound:
        raise HTTPException(404, "empresa_inexistente")
    return {"ok": True}


@r.post("/global/empresas/{eid}/modulos/{mid}")
def global_modulo(eid: UUID, mid: str, l: Liga, op: Operador = Depends(operador)):
    if mid not in manifestos():
        raise HTTPException(404, "modulo_inexistente")
    with db.sistema("global") as cx:
        cx.execute("select imob.global_ligar_modulo(%s,%s,%s,%s)", (op.ator, eid, mid, l.ligado))
    return {"ok": True}


@r.get("/global/empresas/{eid}/usuarios")
def global_usuarios(eid: UUID, op: Operador = Depends(operador)):
    with db.sistema("global") as cx:
        return cx.execute("select * from imob.global_usuarios(%s,%s)", (op.ator, eid)).fetchall()
