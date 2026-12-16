"""C2.04: reinício do servidor de banco não perde tarefa pendente.
Cria empresa temporária, enfileira 25 tarefas, reinicia o contêiner do Postgres, conta de novo."""
from __future__ import annotations

import subprocess
import sys
import time
import uuid
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modulos.nucleo.config import RAIZ, dsn  # noqa: E402


def contar(eid) -> int:
    with psycopg.connect(dsn("super")) as cx:
        return cx.execute("select count(*) from imob.tarefa where empresa_id=%s and estado='pendente'", (eid,)).fetchone()[0]


def main() -> int:
    with psycopg.connect(dsn("super"), autocommit=True) as cx:
        eid = cx.execute("insert into imob.empresa(slug,nome) values (%s,'Reinício') returning id",
                         (f"re-{uuid.uuid4().hex[:8]}",)).fetchone()[0]
        for i in range(25):
            cx.execute("insert into imob.tarefa(empresa_id,tipo,chave,proxima_em) values (%s,'e2e.reinicio',%s, now() + interval '1 day')",
                       (eid, f"k{i}"))
    antes = contar(eid)
    subprocess.run(["docker", "compose", "--env-file", ".env", "-f", "infra/compose.yml", "restart", "postgres"],
                   cwd=RAIZ, check=True, capture_output=True)
    for _ in range(60):
        try:
            depois = contar(eid)
            break
        except psycopg.OperationalError:
            time.sleep(0.5)
    else:
        print("banco não voltou")
        return 1
    with psycopg.connect(dsn("super"), autocommit=True) as cx:
        cx.execute("delete from imob.tarefa where empresa_id=%s", (eid,))
        cx.execute("delete from imob.empresa where id=%s", (eid,))
    print(f"pendentes antes = {antes}, pendentes depois = {depois}")
    if antes == depois == 25:
        print("pendentes antes = pendentes depois")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
