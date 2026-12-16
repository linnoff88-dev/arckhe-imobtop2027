"""C8.01 / C8.02 — verificação estática das telas do painel (apps/web/app/**/page.js e componentes).
  numeros-ficticios: número escrito direto no texto da tela (ex.: >1.234< ou "42 leads") → lista.
  botoes-mortos: <button> sem onClick e que não é type="submit" de um <form onSubmit> → lista.
Saída vazia = aprovado. Complementa o E2E (que clica nos botões principais de cada tela)."""
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1] / "apps" / "web"
ARQS = sorted(list((RAIZ / "app").rglob("*.js")) + list((RAIZ / "componentes").rglob("*.js")))
modo = sys.argv[1] if len(sys.argv) > 1 else "tudo"
achados = []
for a in ARQS:
    t = a.read_text(encoding="utf-8")
    rel = a.relative_to(RAIZ)
    if modo in ("numeros", "tudo"):
        for m in re.finditer(r">\s*([\d][\d.,]*\d|\d)\s*(?:<|[a-zA-ZÀ-ú%])", t):
            linha = t[: m.start()].count("\n") + 1
            achados.append(f"{rel}:{linha}: número fixo na tela: {m.group(0).strip()}")
    if modo in ("botoes", "tudo"):
        for m in re.finditer(r"<button\b([^>]*)>", t):
            attrs = m.group(1)
            if "onClick" in attrs:
                continue
            if 'type="submit"' in attrs and "onSubmit" in t[: m.start()][-3000:]:
                continue
            linha = t[: m.start()].count("\n") + 1
            achados.append(f"{rel}:{linha}: botão sem ação: <button{attrs}>")
print("\n".join(achados))
sys.exit(1 if achados else 0)
