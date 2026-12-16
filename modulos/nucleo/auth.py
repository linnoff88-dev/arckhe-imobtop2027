"""Login, sessão assinada, RBAC e contexto de empresa por requisição.

- Senha: argon2id.
- Sessão: token `<carga base64url>.<hmac-sha256>` em cookie `sessao` ou `Authorization: Bearer`.
  A carga leva usuário, empresa, papel e validade. Nada de segredo dentro.
- A empresa da requisição vem SEMPRE da sessão, nunca de parâmetro da URL ou do corpo.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from typing import Callable
from uuid import UUID

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Depends, HTTPException, Request

from . import db
from .config import env

_ph = PasswordHasher()
VALIDADE_S = 12 * 3600
HIERARQUIA = {"leitura": 1, "corretor": 2, "gestor": 3, "dono": 4}


def hash_senha(senha: str) -> str:
    if len(senha) < 10:
        raise ValueError("senha curta (mínimo 10)")
    return _ph.hash(senha)


def confere_senha(h: str, senha: str) -> bool:
    try:
        return _ph.verify(h, senha)
    except (VerificationError, InvalidHashError):
        return False


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _unb64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _assinar(carga: bytes) -> str:
    return _b64(hmac.new(env("SESSAO_SEGREDO").encode(), carga, hashlib.sha256).digest())


def emitir_token(dados: dict, validade_s: int = VALIDADE_S) -> str:
    carga = json.dumps({**dados, "exp": int(time.time()) + validade_s}, separators=(",", ":")).encode()
    return f"{_b64(carga)}.{_assinar(carga)}"


def ler_token(token: str) -> dict | None:
    try:
        c64, assinatura = token.split(".", 1)
        carga = _unb64(c64)
    except (ValueError, TypeError):
        return None
    if not hmac.compare_digest(assinatura, _assinar(carga)):
        return None
    dados = json.loads(carga)
    if dados.get("exp", 0) < time.time():
        return None
    return dados


@dataclass(frozen=True)
class Contexto:
    usuario_id: UUID
    empresa_id: UUID
    papel: str

    @property
    def ator(self) -> str:
        return f"usuario:{self.usuario_id}"


@dataclass(frozen=True)
class Operador:
    operador_id: UUID

    @property
    def ator(self) -> str:
        return f"operador:{self.operador_id}"


def _token_da_requisicao(req: Request) -> str | None:
    h = req.headers.get("authorization", "")
    if h.lower().startswith("bearer "):
        return h[7:].strip()
    return req.cookies.get("sessao")


def entrar(email: str, senha: str) -> str | None:
    """Devolve token ou None. Mesmo tempo de resposta para e-mail inexistente (hash fictício)."""
    with db.sistema() as cx:
        r = cx.execute("select * from imob.login_buscar(%s)", (email,)).fetchone()
    if not r:
        confere_senha(_HASH_FICTICIO, senha)
        return None
    if not confere_senha(r["senha_hash"], senha) or not r["ativo"] or not r["empresa_ativa"]:
        return None
    return emitir_token({"t": "u", "u": str(r["id"]), "e": str(r["empresa_id"]), "p": r["papel"]})


def entrar_operador(email: str, senha: str) -> str | None:
    with db.sistema() as cx:
        r = cx.execute("select * from imob.operador_buscar(%s)", (email,)).fetchone()
    if not r:
        confere_senha(_HASH_FICTICIO, senha)
        return None
    if not r["ativo"] or not confere_senha(r["senha_hash"], senha):
        return None
    return emitir_token({"t": "o", "o": str(r["id"])}, validade_s=4 * 3600)


_HASH_FICTICIO = _ph.hash("senha-ficticia-para-tempo-constante")


def contexto(req: Request) -> Contexto:
    tok = _token_da_requisicao(req)
    dados = ler_token(tok) if tok else None
    if not dados or dados.get("t") != "u":
        raise HTTPException(401, "nao_autenticado")
    ctx = Contexto(UUID(dados["u"]), UUID(dados["e"]), dados["p"])
    # Empresa desativada no painel global derruba a sessão na hora (efeito imediato, C8.04).
    with db.empresa(ctx.empresa_id) as cx:
        e = cx.execute("select ativa from imob.empresa where id = %s", (ctx.empresa_id,)).fetchone()
        u = cx.execute("select ativo, papel from imob.usuario where id = %s", (ctx.usuario_id,)).fetchone()
    if not e or not e["ativa"]:
        raise HTTPException(403, "empresa_desativada")
    if not u or not u["ativo"]:
        raise HTTPException(401, "usuario_inativo")
    return Contexto(ctx.usuario_id, ctx.empresa_id, u["papel"])  # papel atual do banco, não o do token


def exige(papel_minimo: str) -> Callable[..., Contexto]:
    nivel = HIERARQUIA[papel_minimo]

    def dep(ctx: Contexto = Depends(contexto)) -> Contexto:
        if HIERARQUIA.get(ctx.papel, 0) < nivel:
            raise HTTPException(403, "papel_insuficiente")
        return ctx

    return dep


def operador(req: Request) -> Operador:
    tok = _token_da_requisicao(req)
    dados = ler_token(tok) if tok else None
    if not dados or dados.get("t") != "o":
        raise HTTPException(401, "nao_autenticado")
    oid = UUID(dados["o"])
    with db.sistema() as cx:  # operador removido/desativado, ou id forjado, não entra (revisão T1.13)
        if not cx.execute("select imob.operador_ativo(%s) as ok", (oid,)).fetchone()["ok"]:
            raise HTTPException(401, "operador_inativo")
    return Operador(oid)
