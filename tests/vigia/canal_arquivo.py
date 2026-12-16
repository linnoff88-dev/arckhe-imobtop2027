"""Canal de teste: o "mundo externo" é um arquivo; cada linha é um envio. Permite contar efeitos
mesmo quando o processo que enviou foi morto."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path


class CanalArquivo:
    def __init__(self, arquivo: Path, nome: str = "arquivo", sabe_conferir: bool = True,
                 dormir_apos_envio_s: float = 0.0):
        self.arquivo, self.nome, self.sabe_conferir = Path(arquivo), nome, sabe_conferir
        self.dormir = dormir_apos_envio_s

    def enviar(self, destino: str, conteudo: dict, chave: str, empresa_id=None) -> str:
        with self.arquivo.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"chave": chave, "destino": destino, "pid": os.getpid()}) + "\n")
            f.flush()
            os.fsync(f.fileno())
        if self.dormir:
            time.sleep(self.dormir)  # janela para o teste matar o worker DEPOIS do efeito externo
        return f"recibo-{chave}"

    def ja_enviado(self, chave: str) -> bool | None:
        if not self.sabe_conferir:
            return None
        return chave in self.envios()

    def envios(self) -> list[str]:
        if not self.arquivo.exists():
            return []
        return [json.loads(x)["chave"] for x in self.arquivo.read_text().splitlines() if x.strip()]
