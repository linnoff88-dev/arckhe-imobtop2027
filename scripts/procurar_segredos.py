"""C1.07: credencial de integração não aparece em log, resposta de API nem backup em texto claro.

Planta um segredo conhecido numa empresa temporária (canal_config cifrado), usa a API de verdade
(listagens do painel e do global), gera um backup e procura o segredo em: respostas da API, var/*.log,
backup (convertido para SQL legível com pg_restore). Saída vazia = aprovado.
"""
from __future__ import annotations

import subprocess
import sys
import uuid
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
import psycopg  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from apps.api.main import app  # noqa: E402
from modulos.canais import credenciais  # noqa: E402
from modulos.nucleo import db  # noqa: E402
from modulos.nucleo.auth import hash_senha  # noqa: E402
from modulos.nucleo.config import dsn, env  # noqa: E402


def main() -> int:
    segredo = "SEGREDO-PLANTADO-" + uuid.uuid4().hex
    suf = uuid.uuid4().hex[:8]
    achados = []
    with psycopg.connect(dsn("super"), autocommit=True) as cx:
        eid = cx.execute("insert into imob.empresa(slug,nome) values (%s,'Segredos') returning id", (f"sg-{suf}",)).fetchone()[0]
        cx.execute("insert into imob.empresa_modulo(empresa_id,modulo_id) select %s, id from imob.modulo", (eid,))
        cx.execute("insert into imob.usuario(empresa_id,email,nome,senha_hash,papel) values (%s,%s,'Dono',%s,'dono')",
                   (eid, f"dono-{suf}@s.local", hash_senha("senha-segredos-1")))
        cx.execute("select imob.global_criar_operador(%s,'Op',%s)", (f"op-{suf}@s.local", hash_senha("senha-segredos-1")))
    try:
        with db.empresa(eid) as cx:
            credenciais.salvar(cx, eid, "whatsapp_cloud", f"sg-{suf}", segredo, {"verify": "x"})
            credenciais.salvar(cx, eid, "telegram", f"bot_sg_{suf}", segredo, {})
        c = TestClient(app)
        h = {"Authorization": "Bearer " + c.post("/auth/entrar", json={"email": f"dono-{suf}@s.local", "senha": "senha-segredos-1"}).json()["token"]}
        ho = {"Authorization": "Bearer " + c.post("/global/entrar", json={"email": f"op-{suf}@s.local", "senha": "senha-segredos-1"}).json()["token"]}
        respostas = [c.get(u, headers=h).text for u in ("/eu", "/empresa/modulos", "/empresa/auditoria", "/painel/resumo",
                                                        "/consumo", "/alertas", "/conversas", "/leads")]
        respostas += [c.get("/global/empresas", headers=ho).text, c.get(f"/global/empresas/{eid}/usuarios", headers=ho).text]
        if any(segredo in r for r in respostas):
            achados.append("segredo em resposta da API")
        for log in (RAIZ / "var").glob("*.log"):
            if segredo in log.read_text(errors="ignore"):
                achados.append(f"segredo em {log.relative_to(RAIZ)}")
        b = subprocess.run([str(RAIZ / "infra" / "backup.sh")], cwd=RAIZ, capture_output=True, text=True)
        if b.returncode != 0:
            achados.append("backup falhou: " + b.stderr[-200:])
        else:
            dump = sorted((RAIZ / "backups").glob("imobtop-*.dump"))[-1]
            sql = subprocess.run(["docker", "compose", "--env-file", ".env", "-f", "infra/compose.yml", "exec", "-T", "postgres",
                                  "pg_restore", "-f", "-"], input=dump.read_bytes(), cwd=RAIZ, capture_output=True)
            if segredo.encode() in sql.stdout or segredo.encode() in dump.read_bytes():
                achados.append(f"segredo em texto claro no backup {dump.name}")
            if not sql.stdout:
                achados.append("não consegui ler o backup para conferir")
            if env("CHAVE_CREDENCIAIS").encode() in sql.stdout:
                achados.append("chave de cifra dentro do backup")
    finally:
        with psycopg.connect(dsn("super"), autocommit=True) as cx:
            for t in ("canal_config", "auditoria", "empresa_modulo", "usuario"):
                cx.execute(f"delete from imob.{t} where empresa_id=%s", (eid,))
            cx.execute("delete from imob.empresa where id=%s", (eid,))
            cx.execute("delete from imob.operador where email=%s", (f"op-{suf}@s.local",))
        db.fechar_pools()
    print("\n".join(achados))
    return 1 if achados else 0


if __name__ == "__main__":
    raise SystemExit(main())
