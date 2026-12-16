"""Credenciais de integração cifradas no banco (pgcrypto, pgp_sym_encrypt) com a chave CHAVE_CREDENCIAIS,
que fica fora do banco e do backup. Nunca devolvidas pela API nem escritas em log (C1.07)."""
from __future__ import annotations

import psycopg

from modulos.nucleo.config import env


def salvar(cx: psycopg.Connection, empresa_id, canal: str, identificador: str, segredo: str | None,
           config: dict | None = None) -> int:
    import json
    r = cx.execute("""insert into imob.canal_config(empresa_id,canal,identificador,credencial_cifrada,config)
                      values (%s,%s,%s, case when %s::text is null then null else imob.pgp_sym_encrypt(%s::text, %s::text) end, %s)
                      on conflict (canal, identificador) do update set credencial_cifrada = excluded.credencial_cifrada,
                        config = excluded.config
                      returning id, empresa_id""",
                   (empresa_id, canal, identificador, segredo, segredo, env("CHAVE_CREDENCIAIS"),
                    json.dumps(config or {}))).fetchone()
    if r["empresa_id"] != empresa_id:  # identificador de canal já pertence a outra empresa (RLS esconderia)
        raise PermissionError("identificador de canal em uso")
    return r["id"]


def ler(cx: psycopg.Connection, canal: str) -> tuple[str | None, dict, str] | None:
    """(segredo, config, identificador) do canal ativo da empresa do contexto."""
    r = cx.execute("""select identificador, config,
                             case when credencial_cifrada is null then null
                                  else imob.pgp_sym_decrypt(credencial_cifrada, %s::text) end as segredo
                      from imob.canal_config where canal=%s and ativo order by id limit 1""",
                   (env("CHAVE_CREDENCIAIS"), canal)).fetchone()
    if not r:
        return None
    return r["segredo"], r["config"] or {}, r["identificador"]
