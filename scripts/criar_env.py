"""Cria o .env a partir do .env.exemplo trocando cada valor 'troque-…' por um segredo aleatório novo.
Não imprime nenhum valor. Se o .env já existe, não mexe."""
import re
import secrets
from pathlib import Path

raiz = Path(__file__).resolve().parents[1]
destino = raiz / ".env"
if destino.exists():
    print(".env já existe: nada mudou")
    raise SystemExit(0)
linhas = []
for linha in (raiz / ".env.exemplo").read_text(encoding="utf-8").splitlines():
    m = re.match(r"^([A-Z0-9_]+)=troque-", linha)
    linhas.append(f"{m.group(1)}={secrets.token_urlsafe(32)}" if m else linha)
destino.write_text("\n".join(linhas) + "\n", encoding="utf-8")
destino.chmod(0o600)
print(".env criado com segredos aleatórios (nenhum valor de exemplo)")
