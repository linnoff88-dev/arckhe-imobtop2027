"""Worker de teste em processo separado (para ser morto com SIGKILL).
Uso: python -m tests.vigia.worker_teste <arquivo-do-canal> <dormir_s>"""
from __future__ import annotations

import sys

from modulos.vigia import saida
from modulos.vigia.fila import processar_uma
from tests.vigia.canal_arquivo import CanalArquivo

if __name__ == "__main__":
    saida.registrar_canal(CanalArquivo(sys.argv[1], dormir_apos_envio_s=float(sys.argv[2])))
    print("pronto", flush=True)
    while processar_uma(["saida.enviar"]) is not None:
        pass
    from modulos.nucleo import db
    db.fechar_pools()
