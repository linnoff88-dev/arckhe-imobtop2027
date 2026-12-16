"""Módulos contratáveis: manifesto por pasta (modulos/<id>/manifesto.yaml) + liga/desliga por empresa.

Rota de módulo desligado responde 403 `modulo_nao_contratado`; ferramenta de agente de módulo desligado
não é oferecida (ver `modulos_ligados`).
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable

import yaml
from fastapi import Depends, HTTPException

from . import db
from .auth import Contexto, contexto
from .config import RAIZ


def manifestos() -> dict[str, dict]:
    saida = {}
    for arq in sorted((RAIZ / "modulos").glob("*/manifesto.yaml")):
        m = yaml.safe_load(arq.read_text(encoding="utf-8"))
        if m.get("id") != arq.parent.name:
            raise ValueError(f"manifesto {arq}: id difere da pasta")
        saida[m["id"]] = m
    for m in saida.values():
        for d in m.get("depende") or []:
            if d not in saida:
                raise ValueError(f"módulo {m['id']} depende de {d}, que não existe")
    return saida


def modulos_ligados(empresa_id) -> set[str]:
    with db.empresa(empresa_id) as cx:
        return {r["modulo_id"] for r in cx.execute(
            "select modulo_id from imob.empresa_modulo where ligado")}


def requer_modulo(modulo_id: str) -> Callable[..., Contexto]:
    def dep(ctx: Contexto = Depends(contexto)) -> Contexto:
        if modulo_id not in modulos_ligados(ctx.empresa_id):
            raise HTTPException(403, "modulo_nao_contratado")
        return ctx

    return dep


def sincronizar_catalogo(cx) -> int:
    """Grava os manifestos em imob.modulo (chamado por scripts/migrar.py como superusuário)."""
    ms = manifestos()
    for m in ms.values():
        cx.execute("""insert into imob.modulo(id, nome, versao) values (%s,%s,%s)
                      on conflict (id) do update set nome = excluded.nome, versao = excluded.versao""",
                   (m["id"], m["nome"], str(m["versao"])))
    return len(ms)


if __name__ == "__main__":
    for mid, m in manifestos().items():
        print(f"{mid}: {m['nome']} {m['versao']} depende={m.get('depende') or []}")
    _ = Path  # noqa


def acesso(modulo_id: str, papel_minimo: str) -> Callable[..., Contexto]:
    """Módulo contratado E papel suficiente (nessa ordem: 403 modulo_nao_contratado antes do papel)."""
    from .auth import HIERARQUIA

    def dep(ctx: Contexto = Depends(requer_modulo(modulo_id))) -> Contexto:
        if HIERARQUIA.get(ctx.papel, 0) < HIERARQUIA[papel_minimo]:
            raise HTTPException(403, "papel_insuficiente")
        return ctx

    return dep
