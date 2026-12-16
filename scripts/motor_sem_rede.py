"""C3.01: em teste e desenvolvimento nenhuma conexão sai para provedor de modelo.
1) estático: o módulo motor não importa biblioteca de rede;
2) dinâmico: roda as suítes que usam o motor com a rede externa bloqueada e conta tentativas."""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PROIBIDOS = re.compile(r"^\s*(import|from)\s+(httpx|requests|urllib|socket|http\.client|aiohttp|openai|anthropic)\b", re.M)
SUITES = ["tests/motor", "tests/autonomia"] + [s for s in ("tests/atendimento",) if (RAIZ / s).exists()]


def main() -> int:
    ruins = [str(p.relative_to(RAIZ)) for p in (RAIZ / "modulos" / "motor").rglob("*.py") if PROIBIDOS.search(p.read_text())]
    if ruins:
        print("motor importa rede:", ", ".join(ruins))
        return 1
    # Canário: prova que o guarda bloqueia e registra (senão "nenhuma conexão" não prova nada).
    with tempfile.NamedTemporaryFile("r", suffix=".txt") as can:
        env = {**os.environ, "IMOB_SEM_REDE": "1", "IMOB_SEM_REDE_RELATORIO": can.name, "IMOB_CANARIO": "1"}
        rc = subprocess.run(["uv", "run", "pytest", "-q", "tests/motor/test_canario_rede.py"], cwd=RAIZ, env=env,
                            capture_output=True, text=True).returncode
        if rc != 0 or len([x for x in Path(can.name).read_text().splitlines() if x.strip()]) != 1:
            print("guarda de rede NÃO funciona (canário)")
            return 1
    with tempfile.NamedTemporaryFile("r", suffix=".txt") as rel:
        env = {**os.environ, "IMOB_SEM_REDE": "1", "IMOB_SEM_REDE_RELATORIO": rel.name, "MOTOR_PADRAO": "falso"}
        r = subprocess.run(["uv", "run", "pytest", "-q", *SUITES], cwd=RAIZ, env=env, capture_output=True, text=True)
        tentativas = [x for x in Path(rel.name).read_text().splitlines() if x.strip()]
    print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-500:])
    if r.returncode != 0:
        print("suítes falharam")
        return 1
    if tentativas:
        print(f"{len(tentativas)} conexões externas tentadas: {tentativas[:5]}")
        return 1
    print("nenhuma conexão externa")
    return 0


if __name__ == "__main__":
    sys.exit(main())
