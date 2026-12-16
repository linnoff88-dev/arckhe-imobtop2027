"""make auditoria-demo: roda a auditoria na empresa de demonstração e imprime o relatório do dia."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import psycopg  # noqa: E402

from modulos.auditoria_comercial import regras  # noqa: E402
from modulos.nucleo.config import dsn  # noqa: E402

with psycopg.connect(dsn("super")) as cx:
    r = cx.execute("select id from imob.empresa where slug='demo'").fetchone()
if not r:
    print("empresa demo inexistente: rode make semear-demo")
    raise SystemExit(1)
cont = regras.auditar(r[0])
print(regras.relatorio(r[0]))
print("\nachados por regra:", cont)
