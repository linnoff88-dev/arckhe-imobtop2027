"""Configuração lida do .env da raiz (sem dependência externa). Nunca imprime valores."""
from __future__ import annotations

import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]


def _carregar_env() -> dict[str, str]:
    valores: dict[str, str] = {}
    for nome in (".env.exemplo", ".env"):  # .env vence o exemplo
        arq = RAIZ / nome
        if not arq.exists():
            continue
        for linha in arq.read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if not linha or linha.startswith("#") or "=" not in linha:
                continue
            k, v = linha.split("=", 1)
            valores[k.strip()] = v.strip().strip('"').strip("'")
    valores.update({k: v for k, v in os.environ.items() if k in valores or k.startswith("IMOB_")})
    return valores


ENV = _carregar_env()


SEGREDOS = ("SESSAO_SEGREDO", "CHAVE_CREDENCIAIS")


def env(nome: str, padrao: str | None = None) -> str:
    v = ENV.get(nome, padrao)
    if v is None:
        raise RuntimeError(f"variável ausente: {nome}")
    if nome in SEGREDOS and (v.startswith("troque-") or len(v) < 32):
        # O valor do .env.exemplo é público no repositório: com ele, qualquer um forja sessão (revisão T1.13).
        raise RuntimeError(f"{nome} ainda é o valor de exemplo ou tem menos de 32 caracteres: rode `make env`")
    return v


def dsn(papel: str = "app") -> str:
    """DSN do Postgres para um papel: super | dono | app | global | auditor."""
    host = env("PG_HOST", "127.0.0.1")
    porta = env("PG_PORTA")
    banco = env("PG_BANCO")
    if papel == "super":
        usuario, senha = env("PG_SUPER_USUARIO"), env("PG_SUPER_SENHA")
    else:
        usuario = f"imob_{papel}"
        senha = env(f"PG_{papel.upper()}_SENHA")
    return f"host={host} port={porta} dbname={banco} user={usuario} password={senha} options='-c search_path=imob'"
